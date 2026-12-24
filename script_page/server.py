"""台本ページの画面と API。Voice Studio (Gradio) と同じポートの /script/ に載せる。

保存先は script_data/ (台本 1 本の state.json と takes/) と、書き出しの output/<台本の名前>/。
"""
import csv
import io
import json
import re
import shutil
import threading
import urllib.parse
from pathlib import Path

from starlette.applications import Starlette
from starlette.concurrency import run_in_threadpool
from starlette.requests import Request
from starlette.responses import FileResponse, JSONResponse, RedirectResponse, Response
from starlette.routing import Mount, Route

from config import BASE_DIR, open_folder
from engine.engine_control import cfg, get_engine
from engine.say_error import UserError, say_error
from ui import mascot
from . import synth as sy

WEB = Path(__file__).resolve().parent / "web"
ASSETS = BASE_DIR / "assets"
STATE = Path(cfg.script_dir) / "state.json"
CTYPE = {".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".png": "image/png"}
NO_STORE = {"Cache-Control": "no-store"}
FOREVER = {"Cache-Control": "max-age=31536000, immutable"}
_state_lock = threading.Lock()

COLS = [("char", ("キャラ", "性格", "属性", "役", "話者", "名前")), ("file", ("ファイル", "file")), ("kana", ("仮名", "読み", "ひらがな")),
        ("emo", ("感情",)), ("style", ("システムプロンプト", "指示", "プロンプト", "話し方", "演技", "ト書き")),
        ("text", ("セリフ", "台詞", "本文", "テキスト")), ("star", ("おすすめ", "推奨", "採用"))]


class Conflict(Exception):
    pass


def look(req) -> dict:
    p = STATE.with_name("look.txt")
    return {"look": p.read_text(encoding="utf-8").strip() if p.is_file() else (load_state() or {}).get("look") or "a"}


def save_look(o: dict) -> dict:
    """見た目 (a = 暗い / c = 明るい)。Voice Studio の画面と同じものを使うので、台本とは別に残す"""
    v = "c" if o.get("look") == "c" else "a"
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.with_name("look.txt").write_text(v, encoding="utf-8")
    return {"look": v}


def load_state() -> dict | None:
    return json.loads(STATE.read_text(encoding="utf-8")) if STATE.is_file() else None


def save_state(o: dict) -> dict:
    """台本を保存する。rev は保存のたびに 1 増える番号で、古い画面からの上書きを断るのに使う"""
    with _state_lock:
        rev = int((load_state() or {}).get("rev", 0))
        if int(o.get("rev", 0)) != rev:
            raise Conflict("別の窓で台本が変わったので、保存していません。F5 で読み直してください")
        o["rev"] = rev + 1
        STATE.parent.mkdir(parents=True, exist_ok=True)
        tmp = STATE.with_suffix(".tmp")
        tmp.write_text(json.dumps(o, ensure_ascii=False), encoding="utf-8")
        tmp.replace(STATE)
    return {"rev": rev + 1}


def parse_table(name: str, raw: bytes) -> list[dict]:
    """CSV / Excel の台本を行のリストにする。列名は COLS の言葉で拾う"""
    import pandas as pd
    if name.lower().endswith((".xlsx", ".xls")):
        df = pd.concat(pd.read_excel(io.BytesIO(raw), sheet_name=None, dtype=str).values(), ignore_index=True)
    else:
        for enc in ("utf-8-sig", "cp932"):
            try:
                df = pd.read_csv(io.BytesIO(raw), encoding=enc, dtype=str)
                break
            except UnicodeDecodeError:
                continue
        else:
            raise ValueError("文字コードを読めませんでした (UTF-8 か Shift_JIS で保存してください)")
    cols = {}
    for c in df.columns:
        for key, words in COLS:
            if key not in cols and any(w in str(c) for w in words):
                cols[key] = c
                break
    if "text" not in cols:
        raise ValueError("「セリフ」の列が見つかりません")
    rows, last = [], ""
    for _, r in df.fillna("").iterrows():
        if str(r.iloc[0]).strip().startswith("■"):  # テンプレートの区切り行
            continue
        g = {k: str(r[c]).strip() for k, c in cols.items()}
        last = g.get("char") or last
        if g["text"]:
            rows.append({**g, "char": last})
    return rows


def _export_dir(title) -> Path:
    """書き出し先。台本の名前だけから決める (画面からは、場所そのものを受け取らない)"""
    name = re.sub(r'[\\/:*?"<>|.\x00-\x1f]+', "_", str(title or "")).strip() or "台本"
    return Path(cfg.output_dir) / name


def export(o: dict) -> dict:
    d = _export_dir(o.get("title"))
    d.mkdir(parents=True, exist_ok=True)
    n = 0
    for f in o.get("files", []):
        fn = "".join(c for c in str(f["file"]) if c.isalnum() or c in "_-") or f"{n + 1:03d}"
        shutil.copyfile(sy.take_path(str(f["take"])), d / f"{fn}.wav")
        n += 1
    with open(d / "台本.csv", "w", encoding="utf-8-sig", newline="") as fp:
        csv.writer(fp).writerows(o.get("table", []))
    return {"ok": True, "n": n, "dir": str(d)}


def open_export(o: dict) -> dict:
    """書き出したフォルダを開く。この台本をまだ書き出していない時は、親の output/ を開く (exported=False)"""
    d = _export_dir(o.get("title"))
    exported = d.is_dir()
    if not exported:
        d = Path(cfg.output_dir)
        d.mkdir(parents=True, exist_ok=True)
    open_folder(d)
    return {"ok": True, "dir": str(d), "exported": exported}


def boot(req: Request) -> dict:
    return dict(voices=sy.list_voices(), palette=json.loads((WEB / "palette.json").read_text(encoding="utf-8")), state=load_state(), look=look(req)["look"])


def daemon(req: Request) -> dict:
    h = get_engine()._health(timeout=2)
    return dict(ok=bool(h.get("ok")) and h.get("engine") == "v5")


def sample(req: Request) -> Response:
    return FileResponse(sy.reference(sy.load_card(req.query_params.get("voice", ""))), headers=NO_STORE)


def take(req: Request) -> Response:
    return _file(sy.take_path(req.path_params["key"]), FOREVER)


def noa(req: Request) -> Response:
    """ノアの案内。中身は Voice Studio と同じ ui/mascot.py"""
    if req.url.path.endswith(".css"):
        return Response(re.sub(r"</?style>", "", mascot._mascot_head_html()), media_type="text/css", headers=NO_STORE)
    return Response("export default " + mascot._mascot_js("script").strip() + ";", media_type="text/javascript", headers=NO_STORE)


def web(req: Request) -> Response:
    rel = req.path_params["path"] or "index.html"
    base, headers = (ASSETS, FOREVER) if rel.startswith("assets/") else (WEB, NO_STORE)
    p = (base / rel.removeprefix("assets/")).resolve()
    if base.resolve() not in p.parents or p.suffix not in CTYPE:
        raise FileNotFoundError(rel)
    return _file(p, headers)


def _file(p: Path, headers: dict) -> Response:
    if not p.is_file():
        raise FileNotFoundError(p.name)
    return FileResponse(p, media_type=CTYPE.get(p.suffix, "audio/wav"), headers=headers)


def _local(req: Request) -> bool:
    """他の Web ページから叩かせない (DNS リバインディングも Host で防ぐ)"""
    host, org = req.headers.get("host", ""), req.headers.get("origin")
    if host.split(":")[0] not in ("127.0.0.1", "localhost"):
        return False
    # Origin はブラウザの拡張機能に書き換えられることがある。自分のページからかは Sec-Fetch-Site で先に見る
    return req.headers.get("sec-fetch-site") == "same-origin" or not org or org.split("//")[-1] == host


def _api(fn, body: str = ""):
    """同期の関数を API にする。body = "json" / "raw" の時は本文を渡す"""
    async def handler(req: Request) -> Response:
        if not _local(req):
            return JSONResponse({"error": "forbidden"}, 403)
        try:
            if body == "json":
                arg = (json.loads(await req.body() or b"{}"),)
            elif body == "raw":
                arg = (urllib.parse.unquote(req.headers.get("x-name", "")), await req.body())
            else:
                arg = (req,)
            r = await run_in_threadpool(fn, *arg)
            return r if isinstance(r, Response) else JSONResponse(r, headers=NO_STORE)
        except UserError as e:
            return JSONResponse({"error": str(e)}, 400)
        except FileNotFoundError:
            return JSONResponse({"error": "見つかりません"}, 404)
        except Conflict as e:
            return JSONResponse({"error": str(e)}, 409)
        except Exception as e:
            return JSONResponse({"error": say_error(e)}, 400)
    return handler


page = Starlette(routes=[
    Route("/api/boot", _api(boot)),
    Route("/api/look", _api(look)),
    Route("/api/look", _api(save_look, "json"), methods=["POST"]),
    Route("/api/daemon", _api(daemon)),
    Route("/api/sample", _api(sample)),
    Route("/api/synth", _api(sy.synth, "json"), methods=["POST"]),
    Route("/api/check", _api(sy.check, "json"), methods=["POST"]),
    Route("/api/state", _api(save_state, "json"), methods=["POST"]),
    Route("/api/parse", _api(lambda name, raw: {"rows": parse_table(name, raw)}, "raw"), methods=["POST"]),
    Route("/api/export", _api(export, "json"), methods=["POST"]),
    Route("/api/open", _api(open_export, "json"), methods=["POST"]),
    Route("/take/{key}.wav", _api(take)),
    Route("/noa.js", _api(noa)),
    Route("/noa.css", _api(noa)),
    Route("/{path:path}", _api(web)),
])


def attach(app):
    """Gradio のサーバー (launch() が返す FastAPI) に台本ページを足す。
    Gradio は /{page} を何でも受けるので、必ずその前に置く"""
    app.router.routes[:0] = [
        Route("/script", lambda req: RedirectResponse("/script/")),
        Mount("/script", app=page),
    ]
