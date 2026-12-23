"""Voice Studio の生成関数を、試験用の読み上げ daemon で通して確かめる (GPU・daemon が要る)。
試験用 daemon の立て方は tests/test_remote_v5.py を参照。ボイス noa (クローン) と man (デザイン) を使う。"""
import os
import sys
import time

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
import engine.engine_control as ec  # noqa: E402
from voice import voice_creation as vcr  # noqa: E402
from ui.ui_voice_create import tuning_logic as tl  # noqa: E402

print("engine:", type(ec.get_engine()).__name__)
res = []


def run(name, fn, ok):
    t0 = time.time()
    try:
        out = fn()
        good = ok(out)
        res.append((name, "PASS" if good else "FAIL", f"{time.time() - t0:.1f}s", str(out)[-90:]))
    except Exception as e:
        res.append((name, "FAIL", f"{time.time() - t0:.1f}s", f"{type(e).__name__}: {e}"))


nop = lambda *a, **k: None  # noqa: E731
run("ボイスデザイン作成 x2", lambda: vcr.gen_voice_design("Japanese", "明るく元気な声の若い女性。",
                                                       "こんにちは、新しい声です。", 2, progress=nop),
    lambda o: len(o[0]) == 2 and len(o[1]) == 2 and len(o[2]) == 2)
noa = ec.vm.load_voice("noa")
run("クローン作成", lambda: vcr.gen_voice_clone(noa.ref_audio_path, "", "Japanese", "クローンのテストです。", progress=nop),
    lambda o: len(o[0]) == 1)
run("保存済みボイスの試聴 (noa)", lambda: vcr.test_saved_voice("noa", "試聴のテストです。", ""), lambda o: o[0] is not None)
run("保存済みボイスの試聴 (man=デザイン)", lambda: vcr.test_saved_voice("man", "試聴のテストです。", ""), lambda o: o[0] is not None)
run("チューニング試聴 (noa)", lambda: tl._tune_test("noa", 0.7, 42, 1.0, 0.0, "チューニングのテストです。"),
    lambda o: o[0] is not None)
run("感情4種 (man=デザイン)", lambda: tl._tune_emotion4_test("man", 0.7, 42, 1.0, 0.0),
    lambda o: sum(x is not None for x in o[:4]) == 4)
for r in res:
    print(*r, sep=" | ")
print("ALL PASS" if all(r[1] == "PASS" for r in res) else "SOME FAIL")
