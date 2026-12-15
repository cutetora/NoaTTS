"""integrations/claude-plugin/mcp/noa_say_server.py (Claude Code プラグインの MCP サーバー) のテスト。
GPU・daemon 不要 (偽の /say サーバーを立てて、MCP サーバーを子プロセスで動かす)。
実行: python tests/test_claude_plugin_mcp.py
"""
import json
import os
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SERVER = os.path.join(_ROOT, "integrations", "claude-plugin", "mcp", "noa_say_server.py")

FAIL = 0
RECEIVED = []


def check(name, cond, detail=""):
    global FAIL
    if cond:
        print(f"  PASS: {name}")
    else:
        FAIL += 1
        print(f"  FAIL: {name} {detail}")


class FakeSay(BaseHTTPRequestHandler):
    def do_POST(self):
        raw = self.rfile.read(int(self.headers.get("Content-Length", 0) or 0))
        obj = json.loads(raw.decode("utf-8"))
        RECEIVED.append((self.path, self.headers.get("Content-Type"), obj))
        if obj.get("voice") == "nobody":
            code, resp = 404, {"ok": False, "error": "voice not found"}
        else:
            code, resp = 200, {"ok": True, "chars": len(obj["text"])}
        data = json.dumps(resp).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *a):
        pass


def run_session(messages, url):
    """MCP サーバーに JSON-RPC を流し、返ってきた行を id ごとの dict で返す。"""
    env = dict(os.environ, NOA_TTS_URL=url)
    payload = "".join(json.dumps(m, ensure_ascii=False) + "\n" for m in messages).encode("utf-8")
    proc = subprocess.run([sys.executable, SERVER], input=payload, capture_output=True,
                          env=env, timeout=30)
    lines = [json.loads(l) for l in proc.stdout.decode("utf-8").splitlines() if l.strip()]
    return {r.get("id"): r for r in lines}, lines


def call(mid, args):
    return {"jsonrpc": "2.0", "id": mid, "method": "tools/call",
            "params": {"name": "say", "arguments": args}}


def main():
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), FakeSay)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{httpd.server_address[1]}"

    print("\n=== プロトコル ===")
    by_id, lines = run_session([
        {"jsonrpc": "2.0", "id": 1, "method": "initialize",
         "params": {"protocolVersion": "2025-06-18", "capabilities": {},
                    "clientInfo": {"name": "test", "version": "0"}}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
        {"jsonrpc": "2.0", "id": 3, "method": "ping"},
        {"jsonrpc": "2.0", "id": 4, "method": "resources/list"},
        {"jsonrpc": "2.0", "id": 5, "method": "tools/call",
         "params": {"name": "rm", "arguments": {}}},
    ], url)
    init = by_id[1]["result"]
    check("initialize はクライアントの版を返す", init["protocolVersion"] == "2025-06-18")
    check("initialize で tools を名乗る", "tools" in init["capabilities"])
    check("通知には返事しない", len(lines) == 5, f"lines={len(lines)}")
    tools = by_id[2]["result"]["tools"]
    check("道具は say の1つだけ", [t["name"] for t in tools] == ["say"])
    check("ping に返事する", by_id[3].get("result") == {})
    check("未知のメソッドは -32601", by_id[4]["error"]["code"] == -32601)
    check("未知の道具はエラー", by_id[5]["error"]["code"] == -32602)

    by_id, _ = run_session([
        {"jsonrpc": "2.0", "id": 1, "method": "initialize",
         "params": {"protocolVersion": "1999-01-01"}},
    ], url)
    check("知らない版には対応する最新版を返す",
          by_id[1]["result"]["protocolVersion"] == "2025-06-18")

    print("\n=== say ===")
    RECEIVED.clear()
    by_id, _ = run_session([
        call(1, {"text": "15時からデザインレビューです。"}),
        call(2, {"text": "テスト", "voice": "noa"}),
        call(3, {"text": "   "}),
        call(4, {"text": "あ" * 401}),
        call(5, {"text": "あ" * 400}),
        call(6, {"text": "テスト", "voice": "nobody"}),
        call(7, {"text": "テスト", "voice": 3}),
    ], url)
    r1 = by_id[1]["result"]
    check("読み上げ成功", r1["isError"] is False, r1)
    path, ctype, body = RECEIVED[0]
    check("POST /say に送る", path == "/say")
    check("JSON で送る", ctype.startswith("application/json"))
    check("日本語が化けない", body == {"text": "15時からデザインレビューです。"}, body)
    check("voice を渡す", RECEIVED[1][2] == {"text": "テスト", "voice": "noa"}, RECEIVED[1])
    check("空文字は送らずエラー", by_id[3]["result"]["isError"] is True)
    check("401字は送らずエラー", by_id[4]["result"]["isError"] is True)
    check("400字は送る", by_id[5]["result"]["isError"] is False)
    r6 = by_id[6]["result"]
    check("daemon のエラーを伝える", r6["isError"] and "voice not found" in r6["content"][0]["text"], r6)
    check("voice が文字列でなければエラー", by_id[7]["result"]["isError"] is True)
    check("送ったのは成功分と daemon エラー分だけ", len(RECEIVED) == 4, len(RECEIVED))

    print("\n=== daemon 停止中 ===")
    httpd.shutdown()
    httpd.server_close()
    by_id, _ = run_session([call(1, {"text": "テスト"})], url)
    r = by_id[1]["result"]
    check("繋がらなければエラーで返す (落ちない)", r["isError"] and "繋がらない" in r["content"][0]["text"], r)

    print(f"\n{'OK' if FAIL == 0 else f'FAIL {FAIL} 件'}")
    sys.exit(1 if FAIL else 0)


if __name__ == "__main__":
    main()
