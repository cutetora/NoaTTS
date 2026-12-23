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
import pandas as pd  # noqa: E402
import app as studio  # noqa: E402
from batch import state  # noqa: E402
from config import AppConfig  # noqa: E402
from engine.engine_control import cfg  # noqa: E402
import batch.script_io  # noqa: E402,F401
import voice.preset_manager as pm  # noqa: E402

OUT = TMP / "out"
cfg.output_dir = str(OUT)
cfg.save = lambda *a, **k: SAVED.append(cfg.irodori_v5_checkpoint)
SAVED = []
pm._presets_dir = lambda: TMP / "presets"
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
    elif isinstance(x, (list, tuple)) and len(x) < 40:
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
C = studio.SCRIPT_COLUMNS
R = studio.RESULT_COLUMNS

print("== ボイスデザイン ==")
r = go("説明が空でも、記入例の声で作る", "_gen_design", "Japanese", "", TEXT, 1, want="記入例")
ok("  記入例の文を欄に入れて返す", r and "高めの声" in str(r), r and r[2:5])
r = go("テスト文が空なら、いつもの文で作る", "_gen_design", "Japanese", "低い声の男性", "  ", 1, want="生成完了")
ok("  実際に読んだ文を覚えておく", r and r[4].get("text") == TEXT, r and r[4])
meta = {"text": TEXT, "lang": "Japanese", "desc": "低い声の男性"}
go("数の欄が空", "_gen_design", "Japanese", "低い声の男性", TEXT, None, want="生成完了")
go("サンプルを作る前に保存", "_save_design", 1, "花子", [], [], "Japanese", {}, "", want="先に")
go("名前が空のまま保存", "_save_design", 1, "", [wav1], [5], "Japanese", meta, "", want="名")
go("使えない文字の名前で保存", "_save_design", 1, "花/子?", [wav1], [5], "Japanese", meta, "", want="使えない文字")
go("空白だけの名前で保存", "_save_design", 1, "   ", [wav1], [5], "Japanese", meta, "", want="名")
go("番号の欄が空のまま保存", "_save_design", None, "花子", [wav1], [5], "Japanese", meta, "", want="保存しました")
ok("  作った時の説明がカードに入る", json.loads((VOICES / "花子/config.json").read_text(encoding="utf-8"))["voice_description"] == "低い声の男性"
   if (VOICES / "花子/config.json").exists() else False)
go("クローンカード: 名前なし", "_save_design_clone", 1, "", False, [wav1], [5], meta, "", "")
go("番号の表示: 空欄", "_show_save_seed", None, [5])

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

print("== セリフ一括生成 ==")
go("ファイル未選択", "load_script_file", None, want="ファイルを選択")


def f(name, data):
    p = TMP / name
    p.write_bytes(data if isinstance(data, bytes) else data.encode("utf-8"))
    return str(p)


HEAD = "ID,キャラ(性格),ファイル名,セリフ,セリフ仮名,感情,Qwen3TTSシステムプロンプト,おすすめ\n"
go("空の CSV", "load_script_file", f("a.csv", ""), want="中身")
go("Shift_JIS の CSV", "load_script_file", f("sjis.csv", (HEAD + "1,太郎,a1,こんにちは,,,,\n").encode("cp932")), want="1 行読み込み完了")
go("セリフの列が無い CSV", "load_script_file", f("b.csv", "名前,値\n太郎,1\n"), want="「セリフ」")
go("ファイル名の列が無い CSV", "load_script_file", f("c.csv", "キャラ,セリフ\n太郎,こんにちは\n花子,やあ\n"), want="2 行読み込み完了")
go("壊れた Excel", "load_script_file", f("d.xlsx", "x"), want="開けません")
go("古い .xls", "load_script_file", f("d.xls", "x"), want="開けません")
pd.DataFrame([["1", "太郎", "x1", "やあ", "", "", "", ""]], columns=C).to_excel(TMP / "大文字.XLSX", index=False)
go("大文字の .XLSX", "load_script_file", str(TMP / "大文字.XLSX"), want="1 行読み込み完了")
go("キャラが数字と文字", "load_script_file", f("e.csv", HEAD + "1,1,a,こんにちは,,,,\n2,太郎,b,やあ,,,,\n"), want="2 行読み込み完了")
go("似た列が 2 つある CSV", "load_script_file", f("g.csv", "キャラ,性格,ファイル名,セリフ,セリフ(英語)\n太郎,元気,a,こんにちは,hi\n"), want="1 行読み込み完了")
state._loaded_file_path = ""
go("読めなかったファイルを上書き保存しない", "load_script_file", f("h.xlsx", "x"))
ok("  上書き先を覚えない", not state._loaded_file_path, state._loaded_file_path)
go("上書き保存: 台本なし", "save_script_table", None, want="データがありません")
go("割り当て: どちらも空", "assign_voice_to_char", None, None, {}, want="選")
go("割り当て: ボイスだけ空", "assign_voice_to_char", "太郎", None, {"花子": "noa"}, want="選")
go("プリセット: 名前が空", "save_preset", "", {"a": "noa"}, want="プリセット名")
go("プリセット: 使えない名前", "save_preset", "../a:b", {"a": "noa"}, want="使えない文字")
go("プリセット: 割り当てが空", "save_preset", "あ", {}, want="割り当て")
go("プリセット: 未選択で読込", "load_preset", None, want="選択")
go("プリセット: 消えた名前", "load_preset", "無い", want="見つかりません")
go("安定化の確認: 割り当てなし", "_check_stable_settings", {}, want="割り当て")
go("安定化の確認: 消えたボイス", "_check_stable_settings", {"太郎": "消えた声"}, want="見つかりません")
df = pd.DataFrame([["1", "太郎", "a1", "こんにちは", "", "", "", ""], [None, None, "a2", "やあ", None, None, None, None],
                   ["3", "花子", "a3", None, None, None, None, None], ["4", "次郎", "a4", "おーい", "", "", "", ""]], columns=C)
go("一括生成: 台本なし", "run_batch_generation", None, {}, want="データがありません")
go("一括生成: 割り当てなし", "run_batch_generation", df, {}, want="割り当て")
SAID.clear()
r = go("一括生成: 空欄の混ざった台本", "run_batch_generation", df, {"太郎": "noa", "花子": "noa", "次郎": "消えた声"}, False, True, False, False, None,
       want="2/4 行")
ok("  空欄を nan / None と読まない", [x["text"] for x in SAID] == ["こんにちは", "やあ"] and not any(x["style_caption"] for x in SAID),
   [(x["text"], x["style_caption"]) for x in SAID])
res = r[1] if r else pd.DataFrame(columns=R)
ok("  結果の表にも nan / None が出ない", not res.astype(str).isin(["nan", "None"]).any().any(), res.to_dict("records"))
go("再生成: 行を選んでいない", "regenerate_row", -1, df, {}, res, want="行を選択")
SAID.clear()
go("再生成: 空欄のある行", "regenerate_row", 1, df, {"太郎": "noa"}, res, want="再生成完了")
ok("  空欄を nan / None と読まない", SAID and SAID[0]["text"] == "やあ" and not SAID[0]["style_caption"], SAID[:1])
go("再生成: セリフが空の行", "regenerate_row", 2, df, {"花子": "noa"}, res, want="セリフ")
go("再生成: 割り当てなし", "regenerate_row", 0, df, None, res, want="割り当て")
go("再生成: 消えたボイス", "regenerate_row", 3, df, {"次郎": "消えた声"}, res, want="見つかりません")
go("チェック: 音声の無い行", "check_row", 3, df, res)
go("書き出し: 出力先が空", "export_all", df, "", want=str(OUT))
go("書き出し: 使えない出力先", "export_all", df, "Z:/無い?*/x", want="出力先")
go("書き出し: 台本が消えている", "export_all", None, str(OUT))
go("書き出し: 短い台本に替えた後", "export_all", df.iloc[:1], str(OUT))
go("結果の保存: 出力先が空", "save_result_table", res, "", want=str(OUT))
keep = pd.DataFrame.to_excel


def locked(*a, **k):
    raise PermissionError(13, "Permission denied", "x.xlsx")


pd.DataFrame.to_excel = locked
go("結果の保存: Excel で開いている", "save_result_table", res, str(OUT), want="Excel")
from batch.state import speech_check_cache  # noqa: E402
speech_check_cache[0] = ("❌ 違う", "x", "")
go("NG行: Excel で開いている", "_export_ng", df, str(OUT), want="Excel")
pd.DataFrame.to_excel = keep
go("NG行: 出力先が空", "_export_ng", df, "", want="エクスポート")
go("NG行: 台本が消えている", "_export_ng", None, str(OUT))
speech_check_cache.clear()
go("NG行: チェックなし", "_export_ng", df, str(OUT))
go("NGレポート: チェックなし", "_show_ng_report")
ok("作業フォルダの直下に書かない", not (ROOT / "generation_result.xlsx").exists() and not (ROOT / "a1.wav").exists())

print("== 設定 ==")
go("ダウンロード: 未選択", "download_selected_model", None, want="選択")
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

print("== 読み上げ係が止まっている時 ==")
srv.shutdown()
srv.server_close()
for n, fn, a in (("デザイン", "_gen_design", ("Japanese", "低い声", TEXT, 1)), ("クローン", "_gen_clone", (REF, "", "Japanese", TEXT, 1.0, 0.0)),
                 ("試聴", "_tune_test", ("noa", 0.3, 42, 1.0, 0.0, TEXT, "")), ("一括", "run_batch_generation", (df, {"太郎": "noa"}, False)),
                 ("再生成", "regenerate_row", (0, df, {"太郎": "noa"}, res))):
    go(n, fn, *a, want="トレイの NoaTTS を起動")

shutil.rmtree(TMP, ignore_errors=True)
print("ALL PASS" if not ng else f"{ng} FAILED")
sys.exit(bool(ng))
