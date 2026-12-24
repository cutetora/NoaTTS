"""Voice Studio の見た目。台本ページ (script_page/web/look.css) と同じ色で、「暗い」「明るい」を切り替える。

色の元は look.css だけ。ここでは、その色を Gradio の色の名前 (--block-... など) に割り当てる。
"""
import re
from html import escape
from pathlib import Path

_ROOT = Path(__file__).resolve().parent.parent


def head() -> str:
    """launch(head=) に渡す。css= だと Gradio がセレクタを書き換えて @media などが効かないので、<style> で入れる。"""
    look = (_ROOT / "script_page" / "web" / "look.css").read_text(encoding="utf-8")
    colors = re.findall(r"^\[data-look=[ac]\]\{[^{}]*--bg:[^{}]*\}", look, re.M)
    assert len(colors) == 2, "look.css の色の定義が見つからない"
    return ("<style>" + "\n".join(colors) + (_ROOT / "ui" / "look.css").read_text(encoding="utf-8") + "</style>"
            "<script>" + (_ROOT / "ui" / "look.js").read_text(encoding="utf-8") + "</script>")


BRAND = '<b>NoaTTS</b><span>Voice Studio</span>'
# 「閉じる」でノアが引っこむ顔。台本ページの上の帯 (script_page/web/index.html) と同じ絵・同じ id。動かすのは ui/mascot.py
NOA_HOME = ('<button id="noa-home" type="button" title="ノアを呼ぶ" aria-label="ノアを呼ぶ">'
            '<img src="/script/assets/noa_icon.png" alt="" width="34" height="34"></button>')
SWITCH = ('<div id="look" role="radiogroup" aria-label="見た目"><button type="button" role="radio" data-l="a" title="録音ソフト風">暗い</button>'
          '<button type="button" role="radio" data-l="c" title="ノアの色">明るい</button></div>')


def status_line(model: str, now: str, progress: float | None) -> str:
    """上の帯に出す 1 行。progress は 0〜1 で、何もしていない時は None。"""
    bar = "" if progress is None else f'<i style="width:{max(2, round(progress * 100))}%"></i>'
    kind = "ng" if model.startswith("❌") else "wait" if model.startswith("⏳") else ""
    model = model.lstrip("✅❌⏳️ ")
    return f'<span class="st-model {kind}">{escape(model)}</span><span class="st-now{"" if progress is None else " on"}">{escape(now)}</span>{bar}'
