"""NoaTTS の読み上げを MCP の道具 `say` 1つとして出す stdio サーバー。

Claude Code のプラグイン (integrations/claude-plugin) から起動される。標準ライブラリだけで動く。
Duet から Remote Control 経由で届く文章は外部由来なので、ここでは「読み上げる」以外の
ことを一切しない (ファイル・シェル・任意 URL には触らない)。
"""
import json
import os
import sys
import urllib.error
import urllib.request

SERVER_NAME = "noa-tts"
SERVER_VERSION = "1.0.0"
# 道具の名前と引数は Duet 側のルーティン文に書かれるので、変えると利用者の設定が壊れる。
TOOL_NAME = "say"
MAX_CHARS = 400
DEFAULT_URL = "http://127.0.0.1:7870"
SUPPORTED_PROTOCOLS = ("2025-06-18", "2025-03-26", "2024-11-05")

TOOL = {
    "name": TOOL_NAME,
    "description": (
        "NoaTTS で日本語の文章を声に出して読み上げる。予定の通知や作業結果の報告に使う。"
        f"text は {MAX_CHARS} 字以内の話し言葉にする (URL・記号・表は読みにくいので省く)。"
    ),
    "inputSchema": {
        "type": "object",
        "properties": {
            "text": {"type": "string", "description": f"読み上げる文章 ({MAX_CHARS} 字以内)"},
            "voice": {"type": "string", "description": "ボイスカード名。省略すると今の声で読む"},
        },
        "required": ["text"],
        "additionalProperties": False,
    },
}


def base_url():
    return (os.environ.get("NOA_TTS_URL") or DEFAULT_URL).rstrip("/")


def post_say(text, voice=None, timeout=10):
    """NoaTTS の POST /say を呼ぶ。戻り値は (成功したか, 利用者向けの説明)。"""
    body = {"text": text}
    if voice:
        body["voice"] = voice
    req = urllib.request.Request(
        base_url() + "/say",
        data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json; charset=utf-8"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            obj = json.loads(resp.read().decode("utf-8") or "{}")
            return True, f"読み上げを開始した ({obj.get('chars', len(text))}字)"
    except urllib.error.HTTPError as e:
        try:
            err = json.loads(e.read().decode("utf-8")).get("error", "")
        except Exception:
            err = ""
        return False, f"NoaTTS がエラーを返した (HTTP {e.code}) {err}".strip()
    except (urllib.error.URLError, OSError) as e:
        return False, f"NoaTTS に繋がらない ({base_url()})。起動しているか確かめて: {e}"


def call_say(args):
    if not isinstance(args, dict):
        return False, "引数が不正"
    text = str(args.get("text") or "").strip()
    voice = args.get("voice")
    if not text:
        return False, "text が空"
    if len(text) > MAX_CHARS:
        return False, f"text が長すぎる ({len(text)}字)。{MAX_CHARS}字以内に要約してから呼び直して"
    if voice is not None and not isinstance(voice, str):
        return False, "voice は文字列で指定する"
    return post_say(text, (voice or "").strip() or None)


def handle(msg):
    """JSON-RPC の1メッセージを処理する。通知 (id なし) には None を返す。"""
    method = msg.get("method")
    mid = msg.get("id")
    if mid is None:
        return None
    if method == "initialize":
        requested = (msg.get("params") or {}).get("protocolVersion")
        version = requested if requested in SUPPORTED_PROTOCOLS else SUPPORTED_PROTOCOLS[0]
        result = {
            "protocolVersion": version,
            "capabilities": {"tools": {}},
            "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
        }
    elif method == "ping":
        result = {}
    elif method == "tools/list":
        result = {"tools": [TOOL]}
    elif method == "tools/call":
        params = msg.get("params") or {}
        if params.get("name") != TOOL_NAME:
            return _error(mid, -32602, f"unknown tool: {params.get('name')}")
        ok, text = call_say(params.get("arguments") or {})
        result = {"content": [{"type": "text", "text": text}], "isError": not ok}
    else:
        return _error(mid, -32601, f"method not found: {method}")
    return {"jsonrpc": "2.0", "id": mid, "result": result}


def _error(mid, code, message):
    return {"jsonrpc": "2.0", "id": mid, "error": {"code": code, "message": message}}


def main():
    # Windows の既定コードページで日本語が化けないよう、バイト列で読み書きする。
    out = sys.stdout.buffer
    for raw in sys.stdin.buffer:
        line = raw.decode("utf-8", errors="replace").strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except ValueError:
            resp = _error(None, -32700, "parse error")
        else:
            resp = handle(msg) if isinstance(msg, dict) else _error(None, -32600, "invalid request")
        if resp is not None:
            out.write((json.dumps(resp, ensure_ascii=False) + "\n").encode("utf-8"))
            out.flush()


if __name__ == "__main__":
    main()
