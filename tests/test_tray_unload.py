"""トレイの「モデル退避」の単体テスト。偽の daemon を別プロセスで立てて、本当に止まるか・起動し直せるかを見る。

GPU も本番の daemon も使わない (ポートは空いているものを使う)。
実行: python tests/test_tray_unload.py
"""
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_ROOT))
import tray

FAKE = r'''
import json, os, sys, threading
from http.server import BaseHTTPRequestHandler, HTTPServer
busy = json.loads(open(sys.argv[0] + ".busy").read())
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def out(self, o):
        b = json.dumps(o).encode(); self.send_response(200); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self): self.out({"ok": True, "speaking": False, "busy_voices": busy})
    def do_POST(self):
        self.out({"ok": True})
        if self.path == "/quit": threading.Timer(.2, lambda: os._exit(0)).start()
HTTPServer(("127.0.0.1", PORT), H).serve_forever()
'''
ng = 0


def ok(name, cond, info=""):
    global ng
    ng += not cond
    print("PASS" if cond else "FAIL", name, "" if cond else info)


class Icon:
    visible = True

    def __init__(self):
        self.notes = []

    def notify(self, msg, title=""):
        self.notes.append((title, msg))


def until(cond, sec=15):
    t0 = time.time()
    while time.time() - t0 < sec:
        if cond():
            return True
        time.sleep(0.1)
    return False


tmp = Path(tempfile.mkdtemp(prefix="noa_tray_"))
with socket.socket() as s:
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
fake = tmp / "fake_daemon.py"
fake.write_text(FAKE.replace("PORT", str(port)), encoding="utf-8")
busy = tmp / "fake_daemon.py.busy"
busy.write_text("[]")

tray.TTS_API_PORT, tray.TTS_API_URL, tray.DAEMON_SCRIPT = port, f"http://127.0.0.1:{port}", fake
tray.STATE_FILE, tray.DAEMON_LOG, tray.ROOT = tmp / "_state.txt", tmp / "daemon.log", tmp
tray.STATE_FILE.write_text("walk", encoding="utf-8")
icon = tray.state["icon"] = Icon()
up = lambda: tray.port_open(port)
label = lambda: next(i.text for i in tray.build_menu().items if "モデル" in i.text)


def press():
    tray.toggle_unload()
    until(lambda: not tray.state["unloading"])


try:
    ok("止まっている時は「モデル再ロード」", tray.get_current_state() == "idle" and "再ロード" in label(), label())
    press()
    ok("再ロードで daemon が起動する", until(up))
    tray._daemon_check["ts"] = 0
    ok("動いている時は「モデル退避」", tray.get_current_state() == "walk" and "退避" in label(), label())
    proc = tray.state["daemon_proc"]
    press()
    ok("退避で daemon のプロセスが終わる", until(lambda: proc.poll() is not None) and not up())
    ok("アイコンがすぐ寝る", tray.get_current_state() == "idle" and "再ロード" in label(), label())

    busy.write_text('["noa"]')
    press()
    until(up)
    proc = tray.state["daemon_proc"]
    press()
    ok("生成中は、止めずに知らせる", up() and len(icon.notes) == 1 and "生成" in icon.notes[0][0], icon.notes)
    press()
    ok("続けてもう一度押すと止まる", until(lambda: proc.poll() is not None), icon.notes)
finally:
    p = tray.state.get("daemon_proc")
    if p is not None and p.poll() is None:
        p.kill()

print("ALL PASS" if not ng else f"{ng} 件 FAIL")
sys.exit(bool(ng))
