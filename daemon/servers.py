"""3つの受信サーバー: named pipe / ファイル監視 / HTTP API。"""
import os
from pathlib import Path

from daemon import runtime, tuning
from .runtime import (
    PIPE_NAME, SAY_FILE, FLAG_PATH, VOICES_DIR, HTTP_HOST, HTTP_PORT,
    DAEMON_PID_PATH, CACHE_DIR, _stop_event, dispatch_speak, dispatch_dialogue, stop_speaking,
)

# /health・GET /model で返すエンジン名。Voice Studio が、v1 (Irodori v3) の daemon が残っていないか見分けるのに使う
ENGINE_LABEL = "v5"
from . import api_options as ao
from .textproc import clean_text
from .tuning import _set_gap, _set_nosplit, _set_firstcut, _set_tailpad
from .panel_html import CONTROL_PANEL_HTML
from .worker import TTSWorker

# ─── Named pipe サーバー ───

def pipe_server(worker: TTSWorker):
    import win32pipe
    import win32file
    import pywintypes

    print(f"[daemon] pipe待受: {PIPE_NAME}", flush=True)

    while not _stop_event.is_set():
        try:
            pipe = win32pipe.CreateNamedPipe(
                PIPE_NAME,
                win32pipe.PIPE_ACCESS_INBOUND,
                win32pipe.PIPE_TYPE_MESSAGE | win32pipe.PIPE_READMODE_MESSAGE | win32pipe.PIPE_WAIT,
                1, 65536, 65536, 0, None,
            )
        except Exception as e:
            print(f"[daemon] pipe作成失敗: {e}", flush=True)
            break

        try:
            win32pipe.ConnectNamedPipe(pipe, None)
            data = b""
            while True:
                try:
                    _, chunk = win32file.ReadFile(pipe, 65536)
                    data += chunk
                except pywintypes.error as e:
                    # ERROR_BROKEN_PIPE (109) = クライアントが切断
                    break
        except Exception as e:
            print(f"[daemon] pipe接続エラー: {e}", flush=True)
            continue
        finally:
            try:
                win32file.CloseHandle(pipe)
            except Exception:
                pass

        text = data.decode("utf-8", errors="replace").strip()
        if not text:
            continue

        if text == "##QUIT##":
            print("[daemon] 終了シグナル受信", flush=True)
            _stop_event.set()
            break

        cleaned = clean_text(text)
        if not cleaned:
            continue

        print(f"[daemon] テキスト受信 ({len(cleaned)}字)", flush=True)

        # 前の読み上げをキャンセルして新しいものを開始
        dispatch_speak(worker, cleaned)


# ─── ファイル監視サーバー ───

def file_watcher(worker):
    """_tts_say.txt の変更を監視し、書き換わったら読み上げる。
    transcript非依存・1ターン遅れ無し。トグル(tts_auto.flag)OFFなら無視。"""
    import time as _time

    last_mtime = None
    # 起動時の既存ファイルは読まない (古い内容の誤読防止)
    if SAY_FILE.exists():
        try:
            last_mtime = SAY_FILE.stat().st_mtime
        except OSError:
            pass

    print(f"[daemon] ファイル監視開始: {SAY_FILE.name}", flush=True)

    while not _stop_event.is_set():
        _time.sleep(0.4)
        try:
            if not SAY_FILE.exists():
                continue
            mt = SAY_FILE.stat().st_mtime
            if mt == last_mtime:
                continue
            last_mtime = mt
            # トグルOFFなら読み上げない
            if not FLAG_PATH.exists():
                continue
            text = SAY_FILE.read_text(encoding="utf-8").strip()
        except Exception:
            continue
        if not text:
            continue

        cleaned = clean_text(text)
        if not cleaned:
            continue
        print(f"[daemon] ファイルから受信 ({len(cleaned)}字)", flush=True)

        # 前の読み上げをキャンセルして新規開始
        dispatch_speak(worker, cleaned)


# ─── HTTP サーバー ───
# 別の開発・スクリプト・ブラウザから「文を投げれば読む」入口。
#   POST /say     text=... または JSON {"text": "..."} を読み上げ (トグル無視で必ず読む)
#   POST /stop    読み上げを中断
#   GET  /health  生存確認 (JSON)
#   GET  /vram    VRAM使用状況 (全体/NoaTTS/空き、MB)
#   POST /unload  モデルを VRAM から外す (ボイスデザイン用。{"all": true} で読み上げ用も)
#   GET  /        操作パネル画面 (使い方・curl例・テスト送信・状態)


def _vram_info() -> dict:
    """VRAM使用状況を返す (MB)。
    total/used/free は nvidia-smi (GPU全体)、noa はこの daemon プロセスが
    CUDA に確保した量 (torch)。Windows WDDM では nvidia-smi のプロセス別が
    取れないため、自プロセス分は torch.cuda.memory_reserved を使う。"""
    import subprocess
    info = {"ok": True, "total": 0, "used": 0, "free": 0, "noa": 0}
    # Windows では nvidia-smi 呼び出しのたびに一瞬コンソール窓が開くのを防ぐ
    creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    try:
        r = subprocess.run(
            ["nvidia-smi", "--query-gpu=memory.total,memory.used,memory.free",
             "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=5, creationflags=creationflags)
        nums = [int(x.strip()) for x in r.stdout.strip().splitlines()[0].split(",")]
        info["total"], info["used"], info["free"] = nums[0], nums[1], nums[2]
    except Exception as e:
        info["ok"] = False
        info["error"] = f"nvidia-smi: {e}"
    try:
        import torch
        if torch.cuda.is_available():
            # reserved = PyTorchがキャッシュ含め確保した量 (実使用に近い)
            info["noa"] = round(torch.cuda.memory_reserved() / (1024 * 1024))
    except Exception:
        pass
    return info


def http_server(worker):
    """別開発・ブラウザ向けの HTTP 入口。標準ライブラリのみ。"""
    import json
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

    panel_html = CONTROL_PANEL_HTML.replace("__PORT__", str(HTTP_PORT))

    def is_speaking():
        t = runtime._current_speak_thread
        return bool(t is not None and t.is_alive())

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass  # アクセスログ抑制

        def _send(self, code, body: bytes, ctype="application/json; charset=utf-8"):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Headers", "Content-Type")
            self.end_headers()
            self.wfile.write(body)

        def _json(self, code, obj):
            self._send(code, json.dumps(obj, ensure_ascii=False).encode("utf-8"))

        def do_OPTIONS(self):
            self._send(204, b"")

        def _synth(self, raw: bytes):
            """POST /synth — Voice Studio の生成を引き受ける (v5 はスタジオと同じ環境に載らないため)。
            JSON: text, voice_type (clone/design/custom), ref_audio, voice_description, sample_audio,
            seed (0 以上), style_caption, design (true で声の説明文だけから作る)。
            返り値: 32bit float の WAV (ネイティブのサンプルレート)。"""
            import io
            import soundfile as sf
            # 参照音声のパスを読むので、ブラウザ (Origin ヘッダを付ける) からは受けない
            if self.headers.get("Origin"):
                self._json(403, {"ok": False, "error": "not allowed from a browser"})
                return
            try:
                obj = json.loads(raw.decode("utf-8")) if raw else {}
                assert isinstance(obj, dict)
            except Exception:
                self._json(400, {"ok": False, "error": "invalid json"})
                return
            text = str(obj.get("text") or "").strip()
            voice_type = str(obj.get("voice_type") or "clone")
            design = bool(obj.get("design"))
            try:
                seed = int(obj.get("seed", -1))
            except (TypeError, ValueError):
                seed = -1
            paths = {k: str(obj.get(k) or "") for k in ("ref_audio", "sample_audio")}
            err = None
            if not text:
                err = "empty text"
            elif voice_type not in ("clone", "design", "custom"):
                err = f"unknown voice_type: {voice_type}"
            elif design and not str(obj.get("voice_description") or "").strip():
                err = "design needs voice_description"
            for k, p in paths.items():
                if p and (Path(p).suffix.lower() not in (".wav", ".mp3", ".flac", ".ogg", ".m4a")
                          or not Path(p).is_file()):
                    err = f"{k} is not an audio file: {p}"
            if err:
                self._json(400, {"ok": False, "error": err})
                return
            try:
                wav, sr = worker.synthesize_raw(
                    text, voice_type=voice_type, ref_audio=paths["ref_audio"],
                    voice_description=str(obj.get("voice_description") or ""),
                    sample_audio=paths["sample_audio"], seed=seed,
                    style_caption=str(obj.get("style_caption") or ""), design=design)
                buf = io.BytesIO()
                sf.write(buf, wav, sr, format="WAV", subtype="FLOAT")
            except Exception as e:
                print(f"[daemon] /synth 失敗: {e}", flush=True)
                self._json(500, {"ok": False, "error": f"synthesis failed: {e}"})
                return
            self._send(200, buf.getvalue(), ctype="audio/wav")
            print(f"[daemon] /synth 返却 ({voice_type}{' design' if design else ''} / {len(text)}字)", flush=True)

        def do_GET(self):
            path = self.path.split("?", 1)[0]
            if path == "/" or path == "/index.html":
                self._send(200, panel_html.encode("utf-8"),
                           "text/html; charset=utf-8")
            elif path == "/health":
                self._json(200, {"ok": True, "voice": worker.voice_name,
                                 # アクティブ声とは別に、一時ロードして使用中の声 (ボイスの整理が削除を拒否する)
                                 "busy_voices": worker.busy_voices(),
                                 "speaking": is_speaking(), "port": HTTP_PORT,
                                 "speed": worker.speed, "gap": tuning._gap_sec,
                                 "pause": worker.pause, "firstcut": tuning._first_cut,
                                 "nosplit": tuning._nosplit, "tailpad": tuning._tail_pad_sec,
                                 "auto": FLAG_PATH.exists(), "engine": ENGINE_LABEL,
                                 "model": getattr(worker, "_model_repo", None),
                                 # VRAM に載っているモデル ("read" 読み上げ用 / "design" ボイスデザイン用)
                                 "loaded": worker.loaded_models()})
            elif path == "/autostatus":
                self._json(200, {"ok": True, "auto": FLAG_PATH.exists()})
            elif path == "/voices":
                # 読み込める声 (config.json か config.default.json を持つもの) だけ返す。
                # voice 指定の存在チェックと同じ規則なので、ここに出る名前は必ず指定できる。
                self._json(200, {"ok": True, "voices": ao.list_voices(VOICES_DIR),
                                 "active": worker.voice_name})
            elif path == "/vram":
                self._json(200, _vram_info())
            elif path == "/model":
                self._json(200, {"ok": True, "engine": ENGINE_LABEL,
                                 "model": getattr(worker, "_model_repo", None)})
            elif path == "/cache":
                # 音声キャッシュ(WAV使い回し)の現在状態と保存件数。
                n = 0
                try:
                    if CACHE_DIR.is_dir():
                        n = sum(1 for _ in CACHE_DIR.glob("*.wav"))
                except Exception:
                    pass
                self._json(200, {"ok": True,
                                 "enabled": worker.cache_enabled,
                                 "files": n})
            else:
                self._json(404, {"ok": False, "error": "not found"})

        def do_POST(self):
            path = self.path.split("?", 1)[0]
            length = int(self.headers.get("Content-Length", 0) or 0)
            raw = self.rfile.read(length) if length else b""

            if path == "/stop":
                stop_speaking(worker)
                self._json(200, {"ok": True, "stopped": True})
                return

            if path == "/cache":
                # 音声キャッシュ(WAV使い回し)の既定ON/OFF・クリア。
                #   {"enabled": true/false}  既定のON/OFFを設定(cache.flagに永続化)
                #   {"action": "clear"}      キャッシュ済みWAVを全削除
                body = raw.decode("utf-8", errors="replace").strip()
                try:
                    obj = json.loads(body) if body else {}
                except Exception:
                    self._json(400, {"ok": False, "error": "invalid json"})
                    return
                if not isinstance(obj, dict):
                    self._json(400, {"ok": False, "error": "invalid json"})
                    return
                resp = {"ok": True}
                if str(obj.get("action", "")).lower() == "clear":
                    resp["cleared"] = worker.clear_cache()
                if "enabled" in obj:
                    resp["enabled"] = worker.set_cache(obj.get("enabled"))
                else:
                    resp["enabled"] = worker.cache_enabled
                self._json(200, resp)
                return

            if path == "/voice":
                body = raw.decode("utf-8", errors="replace").strip()
                name = body
                ctype = (self.headers.get("Content-Type") or "").lower()
                if "application/json" in ctype:
                    try:
                        name = str(json.loads(body or "{}").get("name", "")).strip()
                    except Exception:
                        self._json(400, {"ok": False, "error": "invalid json"})
                        return
                if not name:
                    self._json(400, {"ok": False, "error": "empty voice name"})
                    return
                try:
                    name = ao.resolve_voice(VOICES_DIR, name)  # 他の入口と同じ検証・実名への正規化
                except ao.OptionError:
                    self._json(404, {"ok": False, "voice": worker.voice_name,
                                     "error": "voice not found"})
                    return
                ok = worker.switch_voice(name)
                self._json(200 if ok else 404,
                           {"ok": ok, "voice": worker.voice_name,
                            "error": None if ok else "voice not found"})
                return

            if path == "/model":
                body = raw.decode("utf-8", errors="replace").strip()
                repo_id = body
                ctype = (self.headers.get("Content-Type") or "").lower()
                if "application/json" in ctype:
                    try:
                        repo_id = str(json.loads(body or "{}").get("repo_id", "")).strip()
                    except Exception:
                        self._json(400, {"ok": False, "error": "invalid json"})
                        return
                if not repo_id:
                    self._json(400, {"ok": False, "error": "empty repo_id"})
                    return
                # GPU再ロードで数十秒かかる (クライアントは長めのタイムアウトで待つ)
                ok = worker.switch_model(repo_id)
                self._json(200 if ok else 500,
                           {"ok": ok, "model": getattr(worker, "_model_repo", None),
                            "error": None if ok else "model switch failed"})
                return

            if path == "/unload":
                # モデルを VRAM から外す。{"all": true} で読み上げ用も (次に読む時に読み込み直す)。
                # 読み上げ・生成の最中は 409 で断る (途中で外すと、続きの文で読み込み直しになる)。
                try:
                    obj = json.loads(raw.decode("utf-8")) if raw.strip() else {}
                    everything = bool(obj.get("all")) if isinstance(obj, dict) else False
                except Exception:
                    self._json(400, {"ok": False, "error": "invalid json"})
                    return
                done = None if is_speaking() or worker.busy_voices() else worker.unload_models(everything)
                if done is None:
                    self._json(409, {"ok": False, "error": "busy"})
                    return
                self._json(200, {"ok": True, "unloaded": done, "loaded": worker.loaded_models()})
                return

            if path == "/speed":
                body = raw.decode("utf-8", errors="replace").strip()
                val = body
                ctype = (self.headers.get("Content-Type") or "").lower()
                if "application/json" in ctype:
                    try:
                        val = json.loads(body or "{}").get("speed", "")
                    except Exception:
                        self._json(400, {"ok": False, "error": "invalid json"})
                        return
                ok = worker.set_speed(val)
                self._json(200 if ok else 400,
                           {"ok": ok, "speed": worker.speed,
                            "error": None if ok else "invalid speed"})
                return

            if path == "/gap":
                # 文間無音(秒)を変更。再起動不要・gap.txtに永続化。
                body = raw.decode("utf-8", errors="replace").strip()
                val = body
                ctype = (self.headers.get("Content-Type") or "").lower()
                if "application/json" in ctype:
                    try:
                        val = json.loads(body or "{}").get("gap", "")
                    except Exception:
                        self._json(400, {"ok": False, "error": "invalid json"})
                        return
                try:
                    newgap = _set_gap(float(val))
                    self._json(200, {"ok": True, "gap": newgap})
                except (TypeError, ValueError):
                    self._json(400, {"ok": False, "error": "invalid gap"})
                return

            if path == "/tailpad":
                # 末尾余韻(秒)を変更。語尾欠け防止。再起動不要・tailpad.txt永続化。
                body = raw.decode("utf-8", errors="replace").strip()
                val = body
                ctype = (self.headers.get("Content-Type") or "").lower()
                if "application/json" in ctype:
                    try:
                        val = json.loads(body or "{}").get("tailpad", "")
                    except Exception:
                        self._json(400, {"ok": False, "error": "invalid json"})
                        return
                try:
                    newpad = _set_tailpad(float(val))
                    self._json(200, {"ok": True, "tailpad": newpad})
                except (TypeError, ValueError):
                    self._json(400, {"ok": False, "error": "invalid tailpad"})
                return

            if path == "/nosplit":
                # この文字数以下は分割しない(テンポ優先)。再起動不要・nosplit.txt永続化。
                body = raw.decode("utf-8", errors="replace").strip()
                val = body
                ctype = (self.headers.get("Content-Type") or "").lower()
                if "application/json" in ctype:
                    try:
                        val = json.loads(body or "{}").get("nosplit", "")
                    except Exception:
                        self._json(400, {"ok": False, "error": "invalid json"})
                        return
                try:
                    newn = _set_nosplit(val)
                    self._json(200, {"ok": True, "nosplit": newn})
                except (TypeError, ValueError):
                    self._json(400, {"ok": False, "error": "invalid nosplit"})
                return

            if path == "/firstcut":
                # 1文目早切りの目標文字数。0で無効。再起動不要・firstcut.txt永続化。
                body = raw.decode("utf-8", errors="replace").strip()
                val = body
                ctype = (self.headers.get("Content-Type") or "").lower()
                if "application/json" in ctype:
                    try:
                        val = json.loads(body or "{}").get("firstcut", "")
                    except Exception:
                        self._json(400, {"ok": False, "error": "invalid json"})
                        return
                try:
                    newc = _set_firstcut(val)
                    self._json(200, {"ok": True, "firstcut": newc})
                except (TypeError, ValueError):
                    self._json(400, {"ok": False, "error": "invalid firstcut"})
                return

            if path == "/pause":
                # 音声内ポーズ上限(秒)を変更。0で無加工。再起動不要・pause.txt永続化。
                body = raw.decode("utf-8", errors="replace").strip()
                val = body
                ctype = (self.headers.get("Content-Type") or "").lower()
                if "application/json" in ctype:
                    try:
                        val = json.loads(body or "{}").get("pause", "")
                    except Exception:
                        self._json(400, {"ok": False, "error": "invalid json"})
                        return
                try:
                    newp = worker.set_pause(float(val))
                    self._json(200, {"ok": True, "pause": newp})
                except (TypeError, ValueError):
                    self._json(400, {"ok": False, "error": "invalid pause"})
                return

            if path == "/toggle":
                # 自動読み上げ (tts_auto.flag) の作成/削除をトグル
                if FLAG_PATH.exists():
                    try:
                        FLAG_PATH.unlink()
                    except Exception:
                        pass
                    auto = False
                else:
                    try:
                        FLAG_PATH.write_text("on", encoding="utf-8")
                    except Exception:
                        pass
                    auto = FLAG_PATH.exists()
                print(f"[daemon] 自動読み上げ → {'ON' if auto else 'OFF'}", flush=True)
                self._json(200, {"ok": True, "auto": auto})
                return

            if path == "/quit":
                self._json(200, {"ok": True, "quitting": True})
                print("[daemon] HTTP /quit 受信、終了します", flush=True)
                _stop_event.set()
                # main の pipe_server は ConnectNamedPipe でブロッキング待機して
                # おり _stop_event では即抜けない。確実に死ぬよう、応答返却後に
                # プロセスごと自死する (別スレッドで少し遅らせて wfile flush を待つ)。
                import threading as _th
                import time as _t

                def _suicide():
                    _t.sleep(0.3)
                    try:
                        DAEMON_PID_PATH.unlink()
                    except Exception:
                        pass
                    os._exit(0)

                _th.Thread(target=_suicide, daemon=True).start()
                return

            if path == "/v1/audio/speech":
                # OpenAI Text-to-Speech API 互換エンドポイント。既存の OpenAI-TTS
                # クライアント(SDK/curl)から差し替えで使えるようにする。
                # body: {"input": "...", "voice": "<ボイスカード名>", "speed": 1.0,
                #        "response_format": "wav"|"pcm"} (model は無視)。
                # response_format で出力形式を指定 (wav/pcm/mp3/flac/ogg/opus/aac)。
                # 環境にエンコーダが無い形式は wav にフォールバックする。
                from engine.audio_utils import to_audio_bytes
                body = raw.decode("utf-8", errors="replace").strip()
                try:
                    obj = json.loads(body) if body else {}
                except Exception:
                    self._json(400, {"error": {"message": "invalid json"}})
                    return
                if not isinstance(obj, dict):
                    self._json(400, {"error": {"message": "invalid json"}})
                    return
                text = str(obj.get("input", "") or "").strip()
                fmt = str(obj.get("response_format", "") or "wav").lower()
                if not text:
                    self._json(400, {"error": {"message": "input is required"}})
                    return
                cleaned = clean_text(text)
                if not cleaned:
                    self._json(400, {"error": {"message": "nothing to speak after cleanup"}})
                    return
                # OpenAI の voice 名(alloy等)は NoaTTS には無いので、ボイスカードが
                # 存在すればそれを使い、無ければアクティブボイスにフォールバック(lenient_voice)。
                try:
                    opts = ao.parse_common(obj, VOICES_DIR, lenient_voice=True)
                except ao.OptionError as e:
                    self._json(400, {"error": {"message": str(e)}})
                    return
                try:
                    wav, sr = worker.synthesize_wav(
                        cleaned, voice=opts["voice"], speed=opts["speed"],
                        caption=opts["caption"], cache=opts["cache"])
                except Exception as e:
                    self._json(500, {"error": {"message": f"synthesis failed: {e}"}})
                    return
                try:
                    data, ctype = to_audio_bytes(wav, sr, fmt=fmt, target_sr=24000)
                except Exception as e:
                    self._json(500, {"error": {"message": f"encode failed: {e}"}})
                    return
                if not data:
                    self._json(500, {"error": {"message": "empty audio"}})
                    return
                self._send(200, data, ctype=ctype)
                print(f"[daemon] /v1/audio/speech 返却 ({len(cleaned)}字 / fmt={fmt})", flush=True)
                return

            if path == "/synth":
                self._synth(raw)
                return

            if path == "/say_wav":
                # 合成WAVを返す(鳴らさない)。Unity等クライアント再生用。
                # /say とは役割分離: 再生せず、24kHz/mono/16bit PCM のバイト列を同期返却。
                # output/ 共有ファイルに依存せずメモリ生成 → 並行リクエストでも取り違えない。
                from engine.audio_utils import to_wav_bytes
                body = raw.decode("utf-8", errors="replace").strip()
                try:
                    obj = json.loads(body) if body else {}
                except Exception:
                    self._json(400, {"ok": False, "error": "invalid json"})
                    return
                if not isinstance(obj, dict):
                    self._json(400, {"ok": False, "error": "invalid json"})
                    return
                text = str(obj.get("text", "") or "").strip()
                if not text:
                    self._json(400, {"ok": False, "error": "empty text"})
                    return
                cleaned = clean_text(text)
                if not cleaned:
                    self._json(400, {"ok": False, "error": "nothing to speak after cleanup"})
                    return
                # voice 指定があり実在しなければ 400 (GET /voices のIDのいずれか)。
                # speed / caption / cache の不正値も 400。
                try:
                    opts = ao.parse_common(obj, VOICES_DIR)
                except ao.OptionError as e:
                    self._json(400, {"ok": False, "error": str(e)})
                    return
                try:
                    wav, sr = worker.synthesize_wav(
                        cleaned, voice=opts["voice"], speed=opts["speed"],
                        caption=opts["caption"], cache=opts["cache"])
                    data = to_wav_bytes(wav, sr, target_sr=24000)
                except Exception as e:
                    self._json(500, {"ok": False, "error": f"synthesis failed: {e}"})
                    return
                # 失敗時に「200+0バイト」を返さない (Unity WavUtility が落ちるため)
                if not data or len(data) <= 44:
                    self._json(500, {"ok": False, "error": "empty audio"})
                    return
                print(f"[daemon] /say_wav 返却 ({len(cleaned)}字 / {len(data)}B)", flush=True)
                self._send(200, data, ctype="audio/wav")
                return

            if path == "/say_dialogue":
                # 複数キャラの掛け合いを声を切り替えながら連続再生する。
                #   {"segments": [{"voice":"sara","text":"...","caption":"<任意>"}, ...],
                #    "cache": true/false(任意)}
                # voice 省略/null はアクティブ声。実在しない voice は400。
                body = raw.decode("utf-8", errors="replace").strip()
                try:
                    obj = json.loads(body) if body else {}
                except Exception:
                    self._json(400, {"ok": False, "error": "invalid json"})
                    return
                if not isinstance(obj, dict):
                    self._json(400, {"ok": False, "error": "invalid json"})
                    return
                # トップレベルの voice/speed/caption は全セグメントの既定値、セグメント側が優先。
                try:
                    segments, cache, volume = ao.parse_dialogue(obj, VOICES_DIR, clean_text)
                except ao.OptionError as e:
                    self._json(400, {"ok": False, "error": str(e)})
                    return
                if volume is not None:
                    worker.volume = volume  # /say と同じく、以降の読み上げにも続く
                print(f"[daemon] /say_dialogue 受信 ({len(segments)}セグメント)", flush=True)
                dispatch_dialogue(worker, segments, cache=cache)
                self._json(200, {"ok": True, "segments": len(segments)})
                return

            if path != "/say":
                self._json(404, {"ok": False, "error": "not found"})
                return

            body = raw.decode("utf-8", errors="replace").strip()
            text = body
            # 全部 None=指定なし。voice=アクティブ声 / speed,caption=ボイスカードの値 /
            # cache=既定のON/OFF。指定した値はこの読み上げに限り有効 (volume だけは以降も続く)。
            opts = {"voice": None, "speed": None, "caption": None, "cache": None, "volume": None}
            ctype = (self.headers.get("Content-Type") or "").lower()
            if "application/json" in ctype:
                try:
                    obj = json.loads(body) if body else {}
                except Exception:
                    obj = None
                if not isinstance(obj, dict):
                    self._json(400, {"ok": False, "error": "invalid json"})
                    return
                text = str(obj.get("text") or "").strip()
                try:
                    opts = ao.parse_common(obj, VOICES_DIR, volume=True)
                except ao.OptionError as e:
                    self._json(400, {"ok": False, "error": str(e)})
                    return
            # form-encoded (text=...) も拾う
            elif body.startswith("text=") and "\n" not in body:
                from urllib.parse import parse_qs
                text = (parse_qs(body).get("text", [""])[0]).strip()

            if not text:
                self._json(400, {"ok": False, "error": "empty text"})
                return

            cleaned = clean_text(text)
            if not cleaned:
                self._json(400, {"ok": False, "error": "nothing to speak after cleanup"})
                return

            voice = opts["voice"]
            if opts["volume"] is not None:
                worker.volume = opts["volume"]  # 以降の読み上げにも続く
            print(f"[daemon] HTTP受信 ({len(cleaned)}字{', voice='+voice if voice else ''})", flush=True)
            if voice:
                # voice指定があれば、その声で読む(1セグメントの掛け合いとして処理)。
                dispatch_dialogue(
                    worker,
                    [{"voice": voice, "text": cleaned,
                      "caption": opts["caption"], "speed": opts["speed"]}],
                    cache=opts["cache"],
                )
            else:
                dispatch_speak(worker, cleaned, caption=opts["caption"],
                               cache=opts["cache"], speed=opts["speed"])
            self._json(200, {"ok": True, "chars": len(cleaned)})

    try:
        httpd = ThreadingHTTPServer((HTTP_HOST, HTTP_PORT), Handler)
    except OSError as e:
        print(f"[daemon] HTTPサーバー起動失敗 (port {HTTP_PORT}): {e}", flush=True)
        return
    print(f"[daemon] HTTP待受: http://{HTTP_HOST}:{HTTP_PORT}/", flush=True)

    while not _stop_event.is_set():
        httpd.timeout = 0.5
        httpd.handle_request()
    httpd.server_close()
