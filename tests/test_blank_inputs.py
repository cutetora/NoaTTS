"""空欄・変な入力・消えたファイルで、英語のエラーや例外が画面に出ないかのテスト。

Voice Studio の画面を組み立て、ボタンの処理を直接呼ぶ。読み上げ係は同じ返事をする代役を立てるので、GPU も本物の daemon も使わない。
実行: python tests/test_blank_inputs.py
"""
import io
import json
import os
import re
import shutil
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parent.parent
TMP = Path(tempfile.mkdtemp(prefix="noa_blank_"))
SAID = []


class Fake(BaseHTTPRequestHandler):
    """daemon/servers.py の /synth と同じ入力チェックをする代役"""
    def log_message(self, *a):
        pass

    def _send(self, code, data, ctype="application/json"):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        self._send(200, json.dumps({"ok": True, "engine": "v5", "model": "x", "voice": "noa", "busy_voices": []}).encode())

    def do_POST(self):
        o = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        if self.path != "/synth":
            return self._send(500, json.dumps({"ok": False, "error": "model switch failed"}).encode())
        o = json.loads(o)
        err = None
        if not str(o.get("text") or "").strip():
            err = "empty text"
        elif o.get("design") and not str(o.get("voice_description") or "").strip():
            err = "design needs voice_description"
        for k in ("ref_audio", "sample_audio"):
            p = o.get(k) or ""
            if p and (Path(p).suffix.lower() not in (".wav", ".mp3", ".flac", ".ogg", ".m4a") or not Path(p).is_file()):
                err = f"{k} is not an audio file: {p}"
        if err:
            return self._send(400, json.dumps({"ok": False, "error": err}).encode())
        SAID.append(o)
        buf = io.BytesIO()
        t = np.arange(48000) / 48000
        sf.write(buf, (0.2 * np.sin(2 * np.pi * 220 * t)).astype(np.float32), 48000, format="WAV", subtype="FLOAT")
        self._send(200, buf.getvalue(), "audio/wav")


srv = ThreadingHTTPServer(("127.0.0.1", 0), Fake)
threading.Thread(target=srv.serve_forever, daemon=True).start()
VOICES = TMP / "voices"
VOICES.mkdir()
for v in ("noa", "man"):
    shutil.copytree(ROOT / "voices" / v, VOICES / v)
os.environ.update(NOATTS_HTTP_PORT=str(srv.server_port), NOATTS_VOICES_DIR=str(VOICES), PYTHONUTF8="1")
os.chdir(ROOT)
sys.path.insert(0, str(ROOT))
import gradio as gr  # noqa: E402
import pandas as pd  # noqa: E402
import app as studio  # noqa: E402
from config import AppConfig  # noqa: E402
from engine.engine_control import cfg  # noqa: E402

OUT = TMP / "out"
cfg.output_dir = str(OUT)
cfg.save = lambda *a, **k: SAVED.append(cfg.irodori_v5_checkpoint)
SAVED = []
assert Path(cfg.voices_dir) == VOICES
ui = studio.build_ui()
F = {f.api_name: f.fn for f in ui.fns.values() if f.fn}
BAD = re.compile(r"Errno|WinError|Traceback|NoneType|None\b|\bnan\b|int\(\)|\(\d{3}\)|HTTP|not found|failed|"
                 r"(?:エラー|失敗)[^\n]{0,12}[:：-] *[\[('\"]*[A-Za-z]{3}|positional|codec|daemon")
ng = 0


def texts(x):
    if isinstance(x, str):
        yield x
    elif isinstance(x, dict):
        yield from (v for k, v in x.items() if k in ("value", "label") and isinstance(v, str) and not os.path.isabs(v))
    elif isinstance(x, (list, tuple)) and len(x) < 80:
        for y in x:
            yield from texts(y)


def go(name, fn, *a, want=None, **k):
    """呼んで、例外と英語のエラーが無いかを見る。want は画面の文に入っているはずの言葉"""
    global ng
    try:
        r = F[fn](*a, **k)
        said = " / ".join(t for t in texts(r) if t)
        bad = BAD.search(said) or (want and want not in said and f"「{want}」が無い")
    except Exception as e:
        r, said, bad = None, "", f"例外 {type(e).__name__}: {e}"
    ng += bool(bad)
    print("FAIL" if bad else "PASS", name, "|", said[:230].replace("\n", " ⏎ "), "|" if bad else "", bad or "")
    return r


def ok(name, cond, info=""):
    global ng
    ng += not cond
    print("PASS" if cond else "FAIL", name, "" if cond else info)


REF = str(VOICES / "noa" / "ref_audio.wav")
TEXT = "こんにちは、テスト音声です。"
wav1 = (48000, (0.2 * np.sin(np.arange(96000) / 20)).astype(np.float32))

print("== ボイスデザイン ==")
r = go("説明が空でも、記入例の声で作る", "_gen_design", "Japanese", "", TEXT, 1, want="記入例")
ok("  記入例の文を欄に入れて返す", r and "高めの声" in str(r), r and r[2:5])
r = go("テスト文が空なら、いつもの文で作る", "_gen_design", "Japanese", "低い声の男性", "  ", 1, want="生成完了")
ok("  実際に読んだ文を覚えておく", r and r[3].get("text") == TEXT, r and r[3])
meta = {"text": TEXT, "lang": "Japanese", "desc": "低い声の男性"}
go("数の欄が空", "_gen_design", "Japanese", "低い声の男性", TEXT, None, want="生成完了")
SAVE = lambda name, audios=(wav1,), pick=0, over=False, ref="サンプルのまま", takes=None, take=-1: (
    pick, name, "", over, list(audios), [5], meta, ref, {}, takes, take)
go("サンプルを作る前に保存", "_save_design", *SAVE("花子", ()), want="先に")
go("名前が空のまま保存", "_save_design", *SAVE(""), want="名前を入れて")
go("使えない文字の名前で保存", "_save_design", *SAVE("花/子?"), want="使えない文字")
go("空白だけの名前で保存", "_save_design", *SAVE("   "), want="名前を入れて")
go("選んだ番号が空のまま保存", "_save_design", *SAVE("花子", pick=None), want="保存しました")
card = json.loads((VOICES / "花子/config.json").read_text(encoding="utf-8")) if (VOICES / "花子/config.json").exists() else {}
ok("  音声をお手本にするカードになり、作った時の説明が入る",
   card.get("voice_type") == "clone" and card.get("voice_description") == "低い声の男性" and (VOICES / "花子/ref_audio.wav").is_file(), card)
r = go("同じ名前は、チェックするまで保存しない", "_save_design", *SAVE("花子"), want="もうあります")
ok("  上書きのチェックを出す", r and r[1].get("visible") is True and r[1].get("value") is False, r and r[1])
go("大文字と小文字だけが違う名前も止める", "_save_design", *SAVE("NOA"), want="もうあります")
r = go("チェックすると上書きする", "_save_design", *SAVE("花子", over=True), want="上書きしました")
ok("  チェックは隠して外し、保存した名前を覚える", r and r[1].get("visible") is False and r[1].get("value") is False and r[2] == "花子", r and r[1:3])
go("お手本を作る前に、お手本を選んだ", "_save_design", *SAVE("x", ref="お手本 1"), want="お手本がまだ")
go("お手本を作る: サンプルなし", "_make_refs", 0, "", [], {}, [], want="サンプル生成")
go("言い方を読ませる: サンプルなし", "_make_takes", 0, "サンプルのまま", "", [], [], {}, {}, want="サンプル生成")
ok("サンプルを選ぶ: 作る前", F["pick_sample"]([], [], 0, {}, "サンプルのまま", {}, -1)[-1].startswith("*"))
seed_of = lambda n: json.loads((VOICES / n / "config.json").read_text(encoding="utf-8")).get("seed")
r = go("言い方を読ませる", "_make_takes", 0, "サンプルのまま", "", [wav1], [5], meta, {}, want="通り読みました")
takes = r[0] if r and isinstance(r[0], dict) else {}
ok("  5 本できて、1 本めが選ばれる", len(takes.get("seeds") or []) == 5 and r[1] == 0 and "言い方 1" in r[-1], r and r[-1])
go("選んだ言い方で保存", "_save_design", *SAVE("言い方", takes=takes, take=2), want="保存しました")
ok("  カードの seed は、選んだ言い方のもの", takes and seed_of("言い方") == takes["seeds"][2], takes.get("seeds"))
go("お手本を変えた後の、前の言い方で保存", "_save_design", *SAVE("言い方2", takes={**takes, "of": [0, "お手本 1"]}, take=2), want="保存しました")
ok("  前の言い方は使わず、サンプルの seed になる", seed_of("言い方2") == 5, seed_of("言い方2"))
r = F["pick_sample_1"]([wav1, wav1], [5, 6], 0, {"audios": [wav1], "seeds": [7]}, "お手本 1", takes, 2)
ok("別のサンプルを選ぶと、お手本と言い方を空にする", r[:5] == [1, {}, "サンプルのまま", {}, -1] and "サンプル 2" in r[-1], r[:5])
r = F["pick_ref"]([wav1], [5], 0, {}, "サンプルのまま", takes, 2)
ok("同じお手本を選び直しても、言い方は残る", r[0] == gr.skip() and "言い方 3" in r[-1], r[-1])

print("== ボイスクローン ==")
go("参照音声なし", "_gen_clone", None, "", "Japanese", TEXT, 1.0, 0.0, want="参照音声")
r = go("テスト文が空なら、いつもの文で作る", "_gen_clone", REF, "", "Japanese", "", 1.0, 0.0, want="生成完了")
go("話速とポーズの欄が空", "_gen_clone", REF, "", "Japanese", TEXT, None, None, want="生成完了")
broken = TMP / "壊れた.wav"
broken.write_bytes(b"not audio")
go("壊れた音声", "_gen_clone", str(broken), "", "Japanese", TEXT, 1.0, 0.0, want="読めません")
go("消えた音声", "_gen_clone", str(TMP / "無い.wav"), "", "Japanese", TEXT, 1.0, 0.0, want="読めません")
go("作る前に保存", "_save_clone", "太郎", [], REF, "", "Japanese", 1.0, 0.0, want="先に")
go("名前が空のまま保存", "_save_clone", "", [wav1], REF, "", "Japanese", 1.0, 0.0, want="名")
go("使えない名前で保存", "_save_clone", "..", [wav1], REF, "", "Japanese", 1.0, 0.0, want="使えない")
go("お手本を消してから保存", "_save_clone", "太郎", [wav1], None, "", "Japanese", 1.0, 0.0, want="参照音声")
ok("  お手本の無いカードを作らない", not (VOICES / "太郎").exists())
go("話速の欄が空のまま保存", "_save_clone", "太郎", [wav1], REF, "", "Japanese", None, None, want="保存しました")
r = go("同じ名前は、チェックするまで保存しない", "_save_clone", "太郎", [wav1], REF, "", "Japanese", 1.0, 0.0, want="もうあります")
ok("  上書きのチェックを出す", r and r[1].get("visible") is True, r and r[1])
r = go("チェックすると上書きする", "_save_clone", "太郎", [wav1], REF, "", "Japanese", 1.0, 0.0, True, want="保存しました")
ok("  保存した名前を覚える", r and r[2] == "太郎", r and r[2])
go("BGM除去: 音声なし", "_remove_bgm", None, want="音声")
go("BGM除去: 壊れた音声", "_remove_bgm", str(broken), want="読めません")

print("== 保存済みボイス調整 ==")
TUNE = {"_tune_test": lambda n, s, t=TEXT, sp=1.0: (n, 0.3, s, sp, 0.0, t, ""),
        "_tune_random_test": lambda n, s, sp=1.0: (n, 0.3, s, sp, 0.0, ""),
        "_tune_random5_seeds": lambda n, s, sp=1.0: (n, 0.3, TEXT, sp, 0.0, ""),
        "_tune_seed_random3": lambda n, s, sp=1.0: (n, 0.3, s, sp, 0.0, ""),
        "_tune_emotion4_test": lambda n, s, sp=1.0: (n, 0.3, s, sp, 0.0, ""),
        "_tune_emotion4b_test": lambda n, s, sp=1.0: (n, 0.3, s, sp, 0.0, ""),
        "_tune_save": lambda n, s, sp=1.0: (n, 0.3, s, sp, 0.0, "")}
for fn, args in TUNE.items():
    go(f"{fn}: ボイス未選択", fn, *args(None, 42), want="ボイスを選択")
    go(f"{fn}: 消えたボイス", fn, *args("消えた声", 42), want="見つかりません")
    go(f"{fn}: Seed と話速の欄が空", fn, *args("noa", None, sp=None))
    SAID.clear()
    if fn != "_tune_save":
        go(f"{fn}: デザインの声", fn, *args("man", 42))
        ok("  デザインの声は sample.wav で読む", SAID and all(x.get("sample_audio") for x in SAID), SAID[:1])
go("_tune_test: テスト文が空", "_tune_test", "noa", 0.3, 42, 1.0, 0.0, "", "", want="生成完了")
go("_tune_load: 未選択", "_tune_load", None)
go("_tune_load: 消えたボイス", "_tune_load", "消えた声")
go("preview_voice: 未選択", "preview_voice", None)
go("5シード探索: テスト文が空", "_tune_random5_seeds", "noa", 0.3, "", 1.0, 0.0, "", want="生成完了")
shutil.copytree(VOICES / "noa", VOICES / "お手本なし")
for f in ("ref_audio.wav", "config.json"):
    (VOICES / "お手本なし" / f).unlink(missing_ok=True)
go("お手本の無いクローンカード", "_tune_test", "お手本なし", 0.3, 42, 1.0, 0.0, TEXT, "", want="参照音声")
go("削除: 未選択", "_delete_to_trash", None, True, want="ボイスを選択")
go("削除: 消えたボイス", "_delete_to_trash", "消えた声", True)

print("== 設定 ==")
go("ダウンロード: 未選択", "download_selected_model", None, want="選択")


def locked(*a, **k):
    raise PermissionError(13, "Permission denied", "x")


studio.mcat.download_model = locked
go("ダウンロード: 失敗", "download_selected_model", "a/b", want="できませんでした")
go("使用: 未選択", "use_selected_model", None, want="選択")
go("使用: 切り替えに失敗", "use_selected_model", "a/b", want="切り替えられませんでした")
ok("  失敗したモデルを設定に残さない", not SAVED, SAVED)

print("== 台本ページ ==")
from script_page import server as sp, synth as sy  # noqa: E402
sy.TAKES = sp.sy.TAKES = TMP / "takes"


def api(name, fn, want):
    try:
        fn()
        said = "(通った)"
    except Exception as e:
        said = sp.say_error(e) if hasattr(sp, "say_error") else str(e)
    ok(f"{name} | {said[:120]}", want in said and not BAD.search(said))


api("声が未設定", lambda: sy.synth({"voice": "", "text": "あ"}), "ボイス")
api("セリフが空", lambda: sy.synth({"voice": "noa", "text": ""}), "読む文")
api("お手本の無い声", lambda: sy.synth({"voice": "お手本なし", "text": "あ"}), "参照音声")
api("空の CSV", lambda: sp.parse_table("a.csv", b""), "中身")
api("壊れた Excel", lambda: sp.parse_table("a.xlsx", b"x"), "開けません")
api("セリフの列が無い CSV", lambda: sp.parse_table("a.csv", "名前\n太郎\n".encode()), "「セリフ」")
book = io.BytesIO()
pd.DataFrame([["1", "太郎", "001", "やあ", None, None], [None, None, "a2", "おーい", None, "小声で"], ["3", "花子", "a3", None, None, None]],
             columns=["ID", "キャラ(性格)", "ファイル名", "セリフ", "感情", "指示"]).to_excel(book, index=False)
rows = sp.parse_table("大文字.XLSX", book.getvalue())
ok("Excel の空欄を nan / None と読まない。空欄の役は上と同じ、セリフの無い行は飛ばす",
   [(x["char"], x["file"], x["text"], x["emo"], x["style"]) for x in rows] == [("太郎", "001", "やあ", "", ""), ("太郎", "a2", "おーい", "", "小声で")], rows)
rows = sp.parse_table("g.csv", "キャラ,性格,ファイル名,セリフ,セリフ(英語)\n1,元気,a,こんにちは,hi\n".encode())
ok("似た列が 2 つある時は左の列を使う", [(x["char"], x["text"]) for x in rows] == [("1", "こんにちは")], rows)

print("== 読み上げ係が止まっている時 ==")
srv.shutdown()
srv.server_close()
for n, fn, a in (("デザイン", "_gen_design", ("Japanese", "低い声", TEXT, 1)), ("クローン", "_gen_clone", (REF, "", "Japanese", TEXT, 1.0, 0.0)),
                 ("試聴", "_tune_test", ("noa", 0.3, 42, 1.0, 0.0, TEXT, ""))):
    r = go(n, fn, *a, want="トレイの NoaTTS を起動")
    if n == "デザイン":
        ok("  作れなかった時は、前のサンプルを消さない", r and r[0] == gr.skip() and r[1] == gr.skip(), r and r[:2])

shutil.rmtree(TMP, ignore_errors=True)
print("ALL PASS" if not ng else f"{ng} FAILED")
sys.exit(bool(ng))
