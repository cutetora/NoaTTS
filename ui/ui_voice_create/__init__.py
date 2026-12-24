"""ボイス作成タブ (Tab1) の UI ビルダー群 (パッケージ)。

  design_tab.py … 「説明から作る」
  clone_tab.py … 「音声から作る」
  tuning_panel.py + tuning_logic.py … 「保存した声を調整」
  parts.py … 3 つのタブで共通の部品
"""
import gradio as gr

from engine.engine_control import vm
from .design_tab import build_design_tab
from .clone_tab import build_clone_tab
from .tuning_panel import build_tuning_panel


def build_create_tabs():
    with gr.Tabs() as tabs:
        made = [build_design_tab(), build_clone_tab()]
        tune_voice = build_tuning_panel()

    def _open_tune(name):
        return gr.Tabs(selected="tune"), gr.update(choices=vm.get_voice_choices(), value=name or None)

    for saved, btn in made:
        btn.click(_open_tune, inputs=[saved], outputs=[tabs, tune_voice], show_progress="hidden")
