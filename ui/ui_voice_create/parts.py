"""ボイス作成の 3 つのタブで共通の部品。"""
import gradio as gr

OVERWRITE = "同じ名前の声に上書きする"
TAKEN = ("「{}」という名前の声が、もうあります。別の名前にすると、両方残せます。"
         f"置き換える時は「{OVERWRITE}」にチェックを入れて、もう一度押してください")
TO_TUNE = "保存した声を調整する"


def note(**kw):
    """結果の文を出す欄。空の間は ui/look.css が隠す (placeholder=" " は、空かどうかを CSS で見分けるための印)"""
    return gr.Textbox(show_label=False, interactive=False, placeholder=" ", elem_classes="note", **kw)
