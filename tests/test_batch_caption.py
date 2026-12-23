"""台本の「感情」列と指示の列 (Qwen3TTSシステムプロンプト) が Style caption として届くかを確かめる。
GPU・daemon は要らない (エンジンとボイスカードを偽物に差し替える)。"""
import io
import json
import os
import sys
import tempfile
import types
import urllib.error
from unittest import mock

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from batch import checks, generation, results  # noqa: E402
from batch.state import SCRIPT_COLUMNS, generation_context, speech_check_cache  # noqa: E402
from engine.remote_v5_engine import RemoteV5Engine  # noqa: E402
from engine.say_error import UserError  # noqa: E402

res = []


def check(name, good, info=""):
    res.append((name, "PASS" if good else "FAIL", str(info)[-160:]))


class FakeEngine:
    def __init__(self):
        self.calls = []

    def generate_for_script_row(self, **kw):
        self.calls.append(kw)
        return np.sin(np.arange(24000) / 20).astype(np.float32) * 0.3, 24000


CARDS = {
    "clone_plain": dict(voice_type="clone", default_caption=""),
    "clone_soft": dict(voice_type="clone", default_caption="優しい声で。"),
    "design": dict(voice_type="design", default_caption=""),
}


def card(name):
    return types.SimpleNamespace(name=name, language="Japanese", speaker="", ref_audio_path="", ref_text="",
                                 voice_description="", seed=7, attribute="", max_pause_sec=0.0, speed=1.0,
                                 clone_temperature=-1.0, **CARDS[name])


ROWS = [
    # キャラ, 感情, 指示, 期待する Style caption
    ("A", "", "少し照れながら", "少し照れながら"),
    ("A", "喜", "素っ気なく", "喜。素っ気なく"),
    ("B", "悲しそうに。", "小さな声で話している。", "優しい声で。悲しそうに。小さな声で話している。"),
    ("C", "", "ゆっくり", "ゆっくり"),
    ("C", "", "", ""),
    ("A", "囁く", "囁く", "囁く。囁く"),
]
MAP = {"A": "clone_plain", "B": "clone_soft", "C": "design"}
df = pd.DataFrame([[str(i), c, f"t{i}", "おはようございます", "", e, p, ""] for i, (c, e, p, _) in enumerate(ROWS)],
                  columns=SCRIPT_COLUMNS)
eng = FakeEngine()
nop = lambda *a, **k: None  # noqa: E731
with tempfile.TemporaryDirectory() as tmp, \
        mock.patch.object(generation, "get_engine", lambda: eng), mock.patch.object(results, "get_engine", lambda: eng), \
        mock.patch.object(generation.vm, "load_voice", card), mock.patch.object(generation.vm, "touch_voice", nop), \
        mock.patch.object(generation, "mark_generating") as mark, mock.patch.object(generation.cfg, "output_dir", tmp):
    generation.run_batch_generation(df, MAP, skip_existing=False, progress=nop)
    got = [c["clone_caption"] for c in eng.calls]
    check("一括生成で全行に届く", got == [r[3] for r in ROWS], got)

    eng.calls.clear()
    results.regenerate_row(1, df, MAP)
    check("この行を再生成でも届く", [c["clone_caption"] for c in eng.calls] == ["喜。素っ気なく"], eng.calls)

    # 照合が NG の間は、指示を残したまま seed だけ変えて作り直す
    eng.calls.clear()
    with mock.patch.object(checks, "check_voice_gender", lambda *a: ("✅ 女性", 220.0)), \
            mock.patch.object(checks, "check_speech_content", lambda *a: ("⚠️ 内容ズレ", "ちがう", "")):
        generation.run_batch_generation(df.iloc[[1]], MAP, skip_existing=False, do_speech_check=True, progress=nop)
        report = results.generate_ng_report()
    check("リトライでも指示を外さない", [(c["clone_caption"], c["seed"]) for c in eng.calls]
          == [("喜。素っ気なく", 7), ("喜。素っ気なく", -1), ("喜。素っ気なく", -1)], [(c["clone_caption"], c["seed"]) for c in eng.calls])
    check("NG レポートに渡した指示が出る", "Style caption (実際に渡した指示): 喜。素っ気なく" in report, report[-150:])

    mark.reset_mock()
    generation.run_batch_generation(df, {}, progress=nop)
    check("割り当て無しで止まった時に「生成中」を残さない", mark.call_args_list in ([], [mock.call(True), mock.call(False)]), mark.call_args_list)
generation_context.clear()
speech_check_cache.clear()

body = json.dumps({"error": "synthesis failed: style row 0: 274 tokens outside [1,256]; truncation is disabled"}).encode()
err = urllib.error.HTTPError("http://x", 500, "e", None, io.BytesIO(body))
with mock.patch("urllib.request.urlopen", side_effect=err):
    try:
        RemoteV5Engine()._synth("あ", style_caption="長い")
        msg = ""
    except UserError as e:
        msg = str(e)
check("長すぎる指示は日本語で伝える", "話し方の指示が長すぎます (274 トークン" in msg, msg)

for r in res:
    print(*r, sep=" | ")
print("ALL PASS" if all(r[1] == "PASS" for r in res) else "SOME FAIL")
sys.exit(0 if all(r[1] == "PASS" for r in res) else 1)
