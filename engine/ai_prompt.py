"""AI (Claude Code・Codex など) に貼る文。Voice Studio・トレイ・読み上げ設定の窓が同じものを出す。

元は assets/ai_prompt.txt。README 3 つにも同じ文がある (tests/test_noa_guide.py がそろっているか確かめる)。
"""
import os
from pathlib import Path

_PATH = Path(__file__).resolve().parent.parent / "assets" / "ai_prompt.txt"


def ai_prompt() -> str:
    text = _PATH.read_text(encoding="utf-8").strip()
    return text.replace("127.0.0.1:7870", f"127.0.0.1:{os.environ.get('NOATTS_HTTP_PORT') or 7870}")


def copy_text(text: str) -> None:
    """クリップボードへ入れる。失敗したら例外。"""
    import tkinter
    r = tkinter.Tk()
    try:
        r.withdraw()
        r.clipboard_clear()
        r.clipboard_append(text)
        r.update()  # クリップボードへ焼き付ける
    finally:
        r.destroy()
