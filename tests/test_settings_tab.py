"""「設定」タブの、メモリ・読み上げの調整・フォルダのテスト。

読み上げ係は、同じ返事をする代役を立てる。GPU も本物の daemon も使わない。
実行: python tests/test_settings_tab.py
"""
import json
import os
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TMP = Path(tempfile.mkdtemp(prefix="noa_set_"))
D = {"loaded": ["read", "design"], "free": 10240, "busy": False, "old": False, "posts": [],
     "tuning": {"gap": 0.3, "tailpad": 0.6, "pause": 0.0, "nosplit": 60, "firstcut": 0}, "cache": True, "files": 7}


class Fake(BaseHTTPRequestHandler):
    """daemon/servers.py の /health /vram /cache /unload と調整値の入口の代役"""
    def log_message(self, *a):
        pass

    def out(self, code, obj):
        b = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        if self.path == "/health":
            self.out(200, {"ok": True, **D["tuning"], **({} if D["old"] else {"loaded": D["loaded"]})})
        elif self.path == "/vram":
            self.out(200, {"ok": True, "total": 32768, "used": 32768 - D["free"], "free": D["free"], "noa": 3072})
        elif self.path == "/cache":
            self.out(200, {"ok": True, "enabled": D["cache"], "files": D["files"]})
        else:
            self.out(404, {"ok": False, "error": "not found"})

    def do_POST(self):
        raw = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        o = json.loads(raw or b"{}")
        D["posts"].append((self.path, o))
        key = self.path[1:]
        if self.path == "/unload":
            if D["old"]:
                return self.out(404, {"ok": False, "error": "not found"})
            if D["busy"]:
                return self.out(409, {"ok": False, "error": "busy"})
            done = [k for k in D["loaded"] if o.get("all") or k == "design"]
            D["loaded"] = [k for k in D["loaded"] if k not in done]
            D["free"] += 2048 * len(done)
            self.out(200, {"ok": True, "unloaded": done, "loaded": D["loaded"]})
        elif key in D["tuning"]:
            try:
                D["tuning"][key] = max(0.0, min(2.0, float(o[key]))) if key in ("gap", "tailpad", "pause") else max(0, int(float(o[key])))
            except (KeyError, TypeError, ValueError):
                return self.out(400, {"ok": False, "error": f"invalid {key}"})
            self.out(200, {"ok": True, key: D["tuning"][key]})
        elif self.path == "/cache":
            r = {"ok": True}
            if o.get("action") == "clear":
                r["cleared"], D["files"] = D["files"], 0
            if "enabled" in o:
                D["cache"] = bool(o["enabled"])
            self.out(200, {**r, "enabled": D["cache"]})
        else:
            self.out(404, {"ok": False, "error": "not found"})


srv = ThreadingHTTPServer(("127.0.0.1", 0), Fake)
threading.Thread(target=srv.serve_forever, daemon=True).start()
os.environ.update(NOATTS_HTTP_PORT=str(srv.server_port), PYTHONUTF8="1")
os.chdir(ROOT)
sys.path.insert(0, str(ROOT))
import gradio as gr  # noqa: E402
import config  # noqa: E402
from script_page import listen  # noqa: E402
from ui import settings_tab as st  # noqa: E402

ng = 0


def ok(name, cond, info=""):
    global ng
    ng += not cond
    print("PASS" if cond else "FAIL", name, "" if cond else info)


def skipped(v):
    return type(v).__name__ == "skip" or v == gr.skip()


print("== メモリ ==")
s = st.memory_state()
ok("載っているモデルと、メモリの使われ方を出す", "読み上げ用モデル: **載っている**" in s and "ボイスデザイン用モデル: **載っている**" in s
   and "聞き取り用（Whisper）: 載っていない" in s and "全体 32.0 GB" in s and "空き 10.0 GB" in s and "3.0 GB" in s, s)
listen._model = object()
msg, s = st.free_memory(False)
ok("ボイス作成・台本の分だけ外す (読み上げ用は残す)", D["posts"][-1] == ("/unload", {"all": False}) and D["loaded"] == ["read"]
   and "ボイスデザイン用モデル・聞き取り用（Whisper）" in msg and "10.0 → 12.0 GB" in msg and "読み込み直し" not in msg, msg)
ok("Whisper も外れ、状態の文が変わる", not listen.loaded() and "読み上げ用モデル: **載っている**" in s and "ボイスデザイン用モデル: 載っていない" in s, s)
msg, s = st.free_memory(False)
ok("外すものが無い時は、そう言う", msg == "外すものがありませんでした（もう載っていません）", msg)
msg, s = st.free_memory(True)
ok("全部外すと、読み込み直しの説明が付く", D["posts"][-1] == ("/unload", {"all": True}) and "外しました: 読み上げ用モデル" in msg and "自動で読み込み直します" in msg
   and "読み上げ用モデル: 載っていない" in s, msg + s)
D["loaded"], D["busy"] = ["read", "design"], True
msg, s = st.free_memory(True)
ok("読み上げ・生成の最中は、終わってからと言う", msg == st.BUSY and D["loaded"] == ["read", "design"], msg)
listen._model = object()
msg, s = st.free_memory(True)
ok("読み上げ係が外せない時も、Whisper は外して両方を伝える", msg.startswith("外しました: 聞き取り用（Whisper）") and msg.endswith(st.BUSY), msg)
st.ec.is_generating, n = True, len(D["posts"])
listen._model = object()
msg, s = st.free_memory(True)
ok("台本をまとめて作っている間は、何も外さない", msg == st.BUSY and len(D["posts"]) == n and listen.loaded(), msg)
st.ec.is_generating, st.monitor.is_active = False, True
ok("声を作っている間も同じ", st.free_memory(False)[0] == st.BUSY and len(D["posts"]) == n and listen.loaded())
st.monitor.is_active, listen._model = False, None
D["busy"], D["old"] = False, True
msg, s = st.free_memory(False)
ok("前の版の読み上げ係には、起動し直しを案内する", msg == st.OLD and "読み上げ用モデル: **載っている**" in s, msg + s)
D["old"] = False

print("== 自動で外すまでの秒数 ==")
config.CONFIG_PATH = TMP / "settings.json"
config.CONFIG_PATH.write_text(json.dumps({"irodori_v5_checkpoint": "later/model-v5", "ui_idle_unload_sec": 180}), encoding="utf-8")
before = st.cfg.irodori_v5_checkpoint
msg = st.set_idle(600)
saved = json.loads(config.CONFIG_PATH.read_text(encoding="utf-8"))
ok("秒数を保存し、いまの画面にも効かせる", saved["ui_idle_unload_sec"] == 600 and st.cfg.ui_idle_unload_sec == 600 and "600 秒" in msg, msg)
ok("起動後に読み上げ係が書いた使用モデルを、古い値で上書きしない", saved["irodori_v5_checkpoint"] == "later/model-v5" and st.cfg.irodori_v5_checkpoint == before, str(saved))
ok("範囲の外は丸める", "30 秒" in st.set_idle(1) and "3600 秒" in st.set_idle(99999))
ok("数字でない時は、日本語で断る", st.set_idle("abc").startswith("秒数は") and st.set_idle(None).startswith("秒数は"))

print("== 読み上げの調整 ==")
msg = st.set_tuning("gap", 0.45)
ok("文と文の間を変える", D["posts"][-1] == ("/gap", {"gap": 0.45}) and D["tuning"]["gap"] == 0.45 and msg == "文と文の間を 0.45 秒にしました。次の読み上げから効きます", msg)
msg = st.set_tuning("nosplit", 80)
ok("字数の設定は整数で出す", D["tuning"]["nosplit"] == 80 and "を 80 字にしました" in msg, msg)
for key in st.TUNING:
    ok(f"{key}: 画面の上限まで動かしても通る", "にしました" in st.set_tuning(key, st.TUNING[key][2]))
ok("変な値は、日本語で断る", st.set_tuning("gap", "abc") == "文と文の間を変えられませんでした。数字を確かめてください")
ok("使い回しを切り替える", st.set_cache(False) == "毎回、新しく作ります" and D["cache"] is False and "使い回します" in st.set_cache(True) and D["cache"] is True)
msg, label = st.clear_cache()
ok("ためた音声を消すと、件数を言ってボタンの数字を 0 にする", msg == "ためた音声を 7 件消しました" and label == "ためた音声を消す（0 件）" and D["files"] == 0, f"{msg} {label}")

print("== 読み方 ==")
from daemon import tuning as real_tuning  # noqa: E402
ok("先頭の選択肢は、読み上げ係の既定値と同じ", next(iter(st.MODES.values())) == {"nosplit": real_tuning._nosplit, "firstcut": real_tuning._first_cut}, str(st.MODES))
CALM, LEAN = "読み間違いを減らす", "メモリを節約"
n = len(D["posts"])
r = st.set_mode(CALM)
ok("読み間違いを減らす: 2 つの値がまとめて変わり、つまみも動く", D["posts"][n:] == [("/nosplit", {"nosplit": 60}), ("/firstcut", {"firstcut": 0})]
   and r == (f"「{CALM}」にしました。次の読み上げから効きます", CALM, 60, 0), str(r))
r = st.set_mode(LEAN)
ok("メモリを節約に変えられる", r == (f"「{LEAN}」にしました。次の読み上げから効きます", LEAN, 0, 30) and D["tuning"]["gap"] == 2, str(r))
r = st.set_split("nosplit", 60)
ok("つまみでどちらでもない値にすると、選択が外れる", r[0].endswith("を 60 字にしました。次の読み上げから効きます") and r[1] is None, str(r))
ok("つまみで同じ値にそろえると、選ばれた表示になる", st.set_split("firstcut", 0)[1] == CALM)
st.set_mode(LEAN)
real_post = st._daemon
st._daemon = lambda path, body=None, timeout=8.0: (500, {}) if path == "/firstcut" else real_post(path, body, timeout)
r = st.set_mode(CALM)
ok("片方しか変わらなかった時は、できたと言わず、本当の値を出す", r == ("読み方を変えられませんでした。もう一度押してください", None, 60, 30), str(r))
st._daemon = real_post
st.set_mode(CALM)

print("== タブを開いた時 ==")
D["files"] = 3
r = st.read_all()
ok("いまの値を、画面の順に返す", len(r) == 10 and r[9] == CALM and "いま載っているモデル" in r[0] and list(r[1:6]) == [D["tuning"][k] for k in st.TUNING]
   and r[6] is True and r[7] == "ためた音声を消す（3 件）" and r[8] == 3600, str(r))

print("== フォルダ ==")
opened = []
st._open = opened.append
real = st.cfg.script_dir
st.cfg.script_dir = str(TMP / "なか" / "script_data")
msg = st.open_folder("script")
ok("無ければ作ってから開く", opened == [st.cfg.script_dir] and Path(st.cfg.script_dir).is_dir() and msg == f"開きました: {Path(st.cfg.script_dir)}", msg)


def boom(p):
    raise OSError("no shell")


st._open = boom
ok("開けない時は、日本語で場所を伝える", st.open_folder("script").startswith("フォルダを開けませんでした: "))
st.cfg.script_dir = real

print("== 読み上げ係が止まっている時 ==")
srv.shutdown()
srv.server_close()
ok("状態は、起動の案内になる", st.memory_state() == st.DOWN)
msg, s = st.free_memory(True)
ok("外すボタンも、起動の案内になる", msg == st.DOWN and s == st.DOWN, msg)
ok("調整値・使い回し・消すボタンも同じ", st.set_tuning("gap", 0.1) == st.DOWN and st.set_cache(True) == st.DOWN and st.clear_cache()[0] == st.DOWN)
r = st.set_mode(CALM)
ok("読み方を選んでも、選ばれた表示にしない", r[:2] == (st.DOWN, None) and all(skipped(v) for v in r[2:]) and skipped(st.set_split("nosplit", 5)[1]), str(r))
r = st.read_all()
ok("開いた時は、つまみを動かさない (前の表示のまま)", r[0] == st.DOWN and all(skipped(v) for v in (*r[1:8], r[9])) and r[8] == 3600, str(r))

print("== 画面 ==")
import app as studio  # noqa: E402
ui = studio.build_ui()
ids = {getattr(b, "elem_id", None) for b in ui.blocks.values()}
want = {"set-mem-state", "set-mem-free", "set-mem-all", "set-mem-again", "set-mem-idle", "set-read-cache", "set-read-clear", "set-read-mode",
        *(f"set-read-{k}" for k in st.TUNING), *(f"set-dir-{k}" for k in st.FOLDERS)}
ok("設定タブに、3 段の部品がある", want <= ids, str(want - ids))
names = {getattr(f, "api_name", None) for f in ui.fns.values()}
ok("ボタン・つまみに処理が付いている", {"free_memory", "free_memory_all", "memory_state", "set_idle", "set_cache", "clear_cache", "set_mode",
                                 *(f"set_{k}" for k in st.TUNING), *(f"open_{k}" for k in st.FOLDERS)} <= names, str(names))
ok("設定タブに、折りたたみを足していない", not any(type(b).__name__ == "Accordion" and getattr(b, "elem_id", None) != "top-log" and "設定" in str(getattr(b.parent, "label", ""))
                                    for b in ui.blocks.values()))

print()
print("ALL PASS" if ng == 0 else f"NG: {ng} 件")
sys.exit(1 if ng else 0)
