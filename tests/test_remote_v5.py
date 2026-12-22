r"""Voice Studio のエンジン (RemoteV5Engine) を、試験用の読み上げ daemon に向けて確かめる (GPU・daemon が要る)。
試験用 daemon を本番と別のポートで立ててから実行する:
  set NOATTS_HTTP_PORT=7872& set NOATTS_PIPE_NAME=\\.\pipe\noa_tts_test& set NOATTS_PID_FILE=.tts_daemon_test_pid
  python noa_tts_daemon.py            (別のターミナルで)
  python tests/test_remote_v5.py      (同じ環境変数で)"""
import json
import os
import sys
import time
import urllib.error
import urllib.request

import soundfile as sf

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
from engine.remote_v5_engine import RemoteV5Engine, DaemonUnavailable  # noqa: E402
from voice.voice_manager import VoiceManager  # noqa: E402

OUT = os.path.join(os.path.dirname(__file__), "output", "remote_v5")
os.makedirs(OUT, exist_ok=True)
VOICES = os.path.join(ROOT, "voices")
eng = RemoteV5Engine()
print("base", eng.base_url)
results = []


def check(name, fn):
    t0 = time.time()
    try:
        r = fn()
        results.append((name, "PASS", f"{time.time() - t0:.2f}s {r or ''}"))
    except Exception as e:
        results.append((name, "FAIL", f"{type(e).__name__}: {e}"))


def save(tag, wav, sr):
    sf.write(os.path.join(OUT, f"{tag}.wav"), wav, sr)
    assert len(wav) > sr * 0.3, "音声が短すぎる"
    return f"{len(wav) / sr:.1f}秒 sr={sr}"


vm = VoiceManager(VOICES)
noa = vm.load_voice("noa")
design_vc = vm.load_voice("man")  # デザインのボイスカード

check("health", lambda: eng._load_model()["engine"])
check("clone", lambda: save("clone", *eng.generate_voice_clone(
    "こんにちは、スタジオから v5 で作ったクローンの声だよ。", ref_audio=noa.ref_audio_path, seed=42)[0]))
check("clone+style", lambda: save("clone_style", *eng.generate_voice_clone(
    "ねえ、こっそり教えてあげる。", ref_audio=noa.ref_audio_path, seed=42,
    clone_caption="耳元で囁くように、ひそひそ声で話している。")[0]))


def design():
    (wav_sr, s), = eng.generate_voice_design("はじめまして、説明文だけで作った声です。",
                                             instruct="落ち着いた低めの声の男性。", seed=-1)
    return save("design", *wav_sr) + f" seed={s}"


check("design (元モデル初回)", design)
check("design (2回目)", design)
check("row design card (sample.wav)", lambda: save("row_design", *eng.generate_for_script_row(
    voice_type="design", text="デザイン声のカードを、サンプル音声で読んでいます。",
    voice_description=design_vc.voice_description, seed=design_vc.seed, sample_audio=design_vc.sample_audio_path)))
check("row clone", lambda: save("row_clone", *eng.generate_for_script_row(
    voice_type="clone", text="台本の一行を読んでいます。", ref_audio=noa.ref_audio_path, seed=noa.seed)))
check("custom", lambda: save("custom", *eng.generate_custom_voice("参照なしで作った声です。")[0]))


def expect_http(code, body, headers=None):
    req = urllib.request.Request(eng.base_url + "/synth", data=json.dumps(body).encode(), method="POST",
                                 headers={"Content-Type": "application/json", **(headers or {})})
    try:
        urllib.request.urlopen(req, timeout=30)
    except urllib.error.HTTPError as e:
        assert e.code == code, f"{e.code} != {code}"
        return f"{e.code} {e.read().decode()[:60]}"
    raise AssertionError("成功してしまった")


check("Origin付きは403", lambda: expect_http(403, {"text": "a", "ref_audio": noa.ref_audio_path},
                                              {"Origin": "http://evil.example"}))
check("音声でないパスは400", lambda: expect_http(400, {"text": "a", "ref_audio": r"C:\Windows\win.ini"}))
check("空文は400", lambda: expect_http(400, {"text": ""}))
check("説明なしのdesignは400", lambda: expect_http(400, {"text": "a", "design": True}))


def down():
    try:
        RemoteV5Engine("http://127.0.0.1:7899").generate_voice_clone("a", ref_audio=noa.ref_audio_path)
    except DaemonUnavailable as e:
        return str(e)[:40]
    raise AssertionError("例外が出ない")


check("daemon停止時はDaemonUnavailable", down)

for r in results:
    print(*r, sep=" | ")
print("ALL PASS" if all(r[1] == "PASS" for r in results) else "SOME FAIL")
