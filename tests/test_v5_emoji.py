"""v5 daemon の絵文字→Style caption 置き換えと、daemon の切替設定のテスト (GPU 不要)。
python tests/test_v5_emoji.py"""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from engine.irodori_v5_engine import split_emotion_emoji  # noqa: E402
from engine.emotion_emoji import EMOJI_STYLE_V5, EMOTION_EMOJI  # noqa: E402

FAIL = 0


def check(name, ok, detail=""):
    global FAIL
    if not ok:
        FAIL += 1
    print(f"  {'PASS' if ok else 'FAIL'}: {name}" + ("" if ok else f" -> {detail}"))


check("感情の絵文字はすべて v5 の置き換え表にある",
      all(e[0] in EMOJI_STYLE_V5 for e in EMOTION_EMOJI),
      [e[0] for e in EMOTION_EMOJI if e[0] not in EMOJI_STYLE_V5])

t, s = split_emotion_emoji("どうして…😭")
check("絵文字を外して Style caption にする", t == "どうして…" and s == [EMOJI_STYLE_V5["😭"]], (t, s))

t, s = split_emotion_emoji("😭えっ😭😭")
check("同じ絵文字は 1 回だけ", t == "えっ" and len(s) == 1, (t, s))

t, s = split_emotion_emoji("はぁ😮‍💨 ふぅ🌬️")
check("合成絵文字 (ZWJ・異体字セレクタ) の残りかすを残さない",
      t == "はぁ ふぅ" and len(s) == 2 and "\u200d" not in t and "\ufe0f" not in t, (repr(t), s))

t, s = split_emotion_emoji("😰待って⏩")
check("出てきた順に並べる", s == [EMOJI_STYLE_V5["😰"], EMOJI_STYLE_V5["⏩"]], s)

t, s = split_emotion_emoji("😭")
check("絵文字だけなら空文", t == "" and len(s) == 1, (t, s))

t, s = split_emotion_emoji("ふつうの文です。")
check("絵文字が無ければそのまま", t == "ふつうの文です。" and s == [], (t, s))

print()
print("ALL PASS" if FAIL == 0 else f"{FAIL} FAILED")
sys.exit(1 if FAIL else 0)
