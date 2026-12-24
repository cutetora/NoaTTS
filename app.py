"""
NoaTTS Voice Studio (Irodori-TTS v5。生成は読み上げ daemon に頼む)
- Tab1: Voice Creation (説明から作る / 音声から作る / 保存した声を調整)
- Tab2: Script Page (/script/, script_page/)
- Tab3: Settings (メモリ・読み上げの調整・フォルダは ui/settings_tab.py)
"""

import os
import re
import sys
import json
import time
import threading
import traceback
from pathlib import Path

import gradio as gr
import numpy as np
import pandas as pd
import soundfile as sf

from config import AppConfig, BASE_DIR
from voice.voice_manager import VoiceManager, VoiceConfig
from ui import look
from ui.mascot import _mascot_head_html, _mascot_js, _APP_CSS
from engine.text_utils import normalize_tts_text
import engine.models_catalog as mcat
from engine import style_palette
from engine.ai_prompt import ai_prompt
import script_page

import engine.engine_control as ec
from engine.engine_control import (
    cfg, vm, monitor, get_engine, mark_generating, start_preload,
    _wait_for_preload,
)

from ui.ui_voice_create import build_create_tabs
from ui import settings_tab

# ════════════════════════════════════════════
# Tab 3: Settings
# ════════════════════════════════════════════

# ── モデル管理 (設定タブ「モデル管理」セクションのバックエンド) ──

def refresh_model_catalog(include_hf):
    """一覧(Dataframe)と選択肢(Dropdown)を更新する。更新確認(ネット)はしない。"""
    entries = mcat.list_for_ui(include_hf=include_hf)
    rows = mcat.to_table_rows(entries, with_update=False)
    choices = [(f"{e.label}  [{e.repo_id}]", e.repo_id) for e in entries]
    note = "" if not include_hf else "  (β=HuggingFace最新・動作未確認)"
    return (
        gr.update(value=rows),
        gr.update(choices=choices, value=(choices[0][1] if choices else None)),
        f"一覧を更新しました{note}",
    )


def check_model_updates(include_hf):
    """各モデルの更新状態(HFのlastModified比較)を確認して Dataframe を更新する。
    ネットアクセスを伴うため時間がかかる。"""
    entries = mcat.list_for_ui(include_hf=include_hf)
    rows = mcat.to_table_rows(entries, with_update=True)
    return gr.update(value=rows), "更新状態を確認しました"


def download_selected_model(repo_id):
    if not repo_id:
        return "モデルを選択してください"
    try:
        mcat.download_model(repo_id)
        return f"ダウンロード完了: {repo_id}"
    except Exception as e:
        return f"{repo_id} をダウンロードできませんでした。ネットの接続とディスクの空きを確かめてください（詳しい原因: {type(e).__name__}）"


def use_selected_model(repo_id):
    """選んだモデルを読み上げ daemon の使用モデルにする (daemon が設定にも保存する)。
    daemon 停止中は設定だけ書き換え、次回起動で反映する。"""
    if not repo_id:
        return "モデルを選択してください"
    try:
        import urllib.error
        import urllib.request
        port = os.environ.get("NOATTS_HTTP_PORT", "7870")
        req = urllib.request.Request(
            f"http://127.0.0.1:{port}/model", method="POST",
            data=repo_id.encode("utf-8"),
            headers={"Content-Type": "text/plain; charset=utf-8"})
        r = json.loads(urllib.request.urlopen(req, timeout=180).read().decode("utf-8"))
        if not r.get("ok"):
            return f"{repo_id} に切り替えられませんでした。前のモデルのまま使えます"
        return f"使用モデルを切り替えました: {repo_id}"
    except urllib.error.HTTPError:  # 読み上げは動いていて、切り替えだけ失敗した
        return f"{repo_id} に切り替えられませんでした。前のモデルのまま使えます"
    except Exception:
        cfg.irodori_v5_checkpoint = repo_id
        cfg.save()
        return f"使用モデルを設定しました: {repo_id} (読み上げソフトは次回起動時に反映)"


# ════════════════════════════════════════════
# UI
# ════════════════════════════════════════════

def _top_state() -> str:
    return look.status_line(ec.preload_status, monitor.line(), monitor.progress if monitor.is_active else None)


def build_ui():
    with gr.Blocks(title="NoaTTS", css=_APP_CSS) as app:
        # マスコットのCSS+HTMLは gr.HTML、JSは末尾の app.load(js=) で実行する。
        gr.HTML(_mascot_head_html(), elem_id="noa-css")
        with gr.Row(elem_id="topbar"):
            gr.HTML(look.BRAND, elem_id="top-brand")
            gr.HTML(look.NOA_HOME, elem_id="top-noa")
            top_state = gr.HTML(_top_state, elem_id="top-state")
            gr.HTML(look.SWITCH, elem_id="top-look")
        with gr.Accordion("進捗モニター（これまでの記録）", open=False, elem_id="top-log"):
            activity_display = gr.Textbox(monitor.render, show_label=False, interactive=False, lines=6, max_lines=12)

        monitor_timer = gr.Timer(value=1, active=True)
        monitor_timer.tick(lambda: (_top_state(), monitor.render()), outputs=[top_state, activity_display], show_progress="hidden")

        # ──────────────────────────────────
        # Tab 1: Voice Creation
        # ──────────────────────────────────
        with gr.Tab("ボイス作成", elem_id="tut-tab-create"):
            build_create_tabs()

        # ──────────────────────────────────
        # 台本ページ (/script/)。開くとそのまま移る
        # ──────────────────────────────────
        with gr.Tab("台本") as script_tab:
            gr.Markdown("[台本ページを開く](/script/)")
        script_tab.select(None, js="() => { location.href = '/script/'; }")

        # ──────────────────────────────────
        # AI連携 (Claude Code・Codex などに貼る文)
        # ──────────────────────────────────
        with gr.Tab("AI連携"):
            gr.Markdown(
                "### AI に、返事を声で読ませる\n"
                "1. 下の文を右上のボタンでコピーして、AI に貼り付けて送ります\n"
                "2. コマンドを動かしていいか聞かれたら、送り先が `127.0.0.1`（このパソコンの中）なのを確かめて許可します\n"
                "3. 「つながりました」と聞こえたら完成です\n\n"
                "**使えるのは、このパソコンの中でコマンドを動かせる AI です**（Claude Code・Codex・Gemini CLI・Cursor など）。"
                "ブラウザやスマホで開く ChatGPT・Claude・Gemini は、このパソコンにつなげないので喋れません。"
            )
            gr.Textbox(value=ai_prompt(), label="AI に貼る文", lines=18, max_lines=30, interactive=False,
                       buttons=["copy"], elem_id="tut-ai-prompt")
            gr.Markdown(
                "**いつも喋らせるには**: 会話を新しくすると忘れるので、この文を AI の設定ファイルにも書いておきます。"
                "Claude Code は `CLAUDE.md`、Codex は `AGENTS.md`、Gemini CLI は `GEMINI.md` です。"
                "AI に「この文を設定ファイルに書いておいて」と頼んでも書いてくれます。"
            )

        # ──────────────────────────────────
        # Tab 4: Settings
        # ──────────────────────────────────
        with gr.Tab("設定") as set_tab:
            read_settings, settings_out = settings_tab.build()
            set_tab.select(read_settings, outputs=settings_out, show_progress="hidden")

            gr.Markdown("### マスコット (ノア)")
            set_noa_visible = gr.Checkbox(
                value=True, label="ノアを表示する", interactive=True,
                info="マスコット(ノア)と、上の帯の小さな顔の表示/非表示。消えてしまったノアもここで復活します。",
                elem_id="set-noa-visible",
            )

            gr.Markdown("### モデル管理")
            gr.Markdown(
                "*読み上げに使うモデルの一覧・ダウンロード・使用切替。"
                "「HF最新も表示」を押すと HuggingFace の新しい版(β・動作未確認)も一覧に出ます。*"
            )
            _init_entries = mcat.list_for_ui(include_hf=False)
            _init_rows = mcat.to_table_rows(_init_entries, with_update=False)
            _init_choices = [(f"{e.label}  [{e.repo_id}]", e.repo_id) for e in _init_entries]
            model_table = gr.Dataframe(
                headers=["モデル", "種別", "状態", "更新"],
                value=_init_rows,
                interactive=False,
                label="利用可能なモデル",
                wrap=True,
            )
            with gr.Row():
                show_hf_chk = gr.Checkbox(value=False, label="HF最新も表示 (β・動作未確認)")
                refresh_cat_btn = gr.Button("一覧を更新")
                check_upd_btn = gr.Button("更新を確認 (HF照会)")
            model_select = gr.Dropdown(
                choices=_init_choices,
                value=(_init_choices[0][1] if _init_choices else None),
                label="操作するモデル",
            )
            with gr.Row():
                dl_model_btn = gr.Button("⬇️ ダウンロード", variant="primary")
                use_model_btn = gr.Button("✅ このモデルを使用", variant="primary")
            model_mgr_status = gr.Textbox(label="モデル管理ログ", interactive=False)

            refresh_cat_btn.click(
                refresh_model_catalog,
                inputs=[show_hf_chk],
                outputs=[model_table, model_select, model_mgr_status],
            )
            show_hf_chk.change(
                refresh_model_catalog,
                inputs=[show_hf_chk],
                outputs=[model_table, model_select, model_mgr_status],
            )
            check_upd_btn.click(
                check_model_updates,
                inputs=[show_hf_chk],
                outputs=[model_table, model_mgr_status],
            )
            dl_model_btn.click(
                download_selected_model,
                inputs=[model_select],
                outputs=[model_mgr_status],
            )
            use_model_btn.click(
                use_selected_model,
                inputs=[model_select],
                outputs=[model_mgr_status],
            )

        # マスコット(ノア)注入JSを load イベントで確実に発火させる。
        # Blocks(js=) は Gradio6.2 で発火しないことがあるため app.load(js=) を使う。
        app.load(None, None, None, js=_mascot_js())
        app.load(None, None, None, js="() => {" + style_palette.js() + "}")

    return app


if __name__ == "__main__":
    # Start model preloading in background
    start_preload()
    # Voice Studio(このプロセス)のVRAMをファイルに書き出す (読み上げ設定ウィンドウが表示用に読む)。
    ec.start_studio_vram_writer()
    app = build_ui()
    _favicon = Path(__file__).parent / "assets" / "noa_icon.png"
    # queue() を有効化: 5シード探索/喜怒哀楽4種など数十秒かかる生成でも
    # リクエストがタイムアウトせず順次処理される (特にボイスデザインは初回に元モデルの読み込みがある)。
    app.queue(default_concurrency_limit=1)
    # voices がリンクや別の場所だと、Gradio はアプリの外のファイルと見て配らない (「保存時サンプル」がエラーになる)
    server, _, _ = app.launch(server_name="127.0.0.1", server_port=int(os.environ.get("NOATTS_UI_PORT") or 7860),
                              allowed_paths=[cfg.voices_dir],
                              favicon_path=str(_favicon) if _favicon.exists() else None, prevent_thread_lock=True, head=look.head(), footer_links=[])
    script_page.attach(server)
    app.block_thread()
