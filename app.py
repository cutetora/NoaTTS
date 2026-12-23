"""
NoaTTS Voice Studio (Irodori-TTS v5。生成は読み上げ daemon に頼む)
- Tab1: Voice Creation (VoiceDesign / VoiceClone)
- Tab2: Script Page (/script/, script_page/) と Script Batch Generation
- Tab3: Settings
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
from engine.audio_utils import process_audio, voicevox_notify, check_voice_gender, check_speech_content, trim_silence, check_audio_duration, adjust_speed, trim_interior_pauses
from ui.mascot import _mascot_head_html, _mascot_js, _APP_CSS, _WIDE_CSS
from engine.text_utils import normalize_tts_text
from voice.preset_manager import save_preset, load_preset, list_presets
import engine.models_catalog as mcat
from engine import style_palette
from engine.ai_prompt import ai_prompt
from engine.say_error import say_error
import script_page

import engine.engine_control as ec
from engine.engine_control import (
    cfg, vm, monitor, get_engine, mark_generating, start_preload,
    _wait_for_preload,
)

from batch import (
    SCRIPT_COLUMNS, RESULT_COLUMNS, create_template, load_script_file, assign_voice_to_char, stop_batch,
    run_batch_generation, on_result_row_select, generate_ng_report,
    export_ng_excel, regenerate_row, check_row, save_script_table,
    save_result_table, export_all,
)

from ui.ui_voice_create import (
    build_design_tab, build_clone_tab, build_tuning_panel,
)

# ════════════════════════════════════════════
# Tab 2: Script Batch Generation
# ════════════════════════════════════════════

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

def _engine_label() -> str:
    return "🎨 Irodori-TTS v5 (読み上げ daemon で生成・ボイスデザインは元モデル)"


def build_ui():
    with gr.Blocks(title="NoaTTS", css=_APP_CSS) as app:
        # マスコットのCSS+HTMLは gr.HTML、JSは末尾の app.load(js=) で実行する。
        gr.HTML(_mascot_head_html() + _WIDE_CSS)
        gr.Markdown(f"# NoaTTS — Voice Studio")
        engine_banner = gr.Markdown(f"### 現在のエンジン: **{_engine_label()}**")

        # ── Persistent monitor panel (always visible) ──
        with gr.Row():
            with gr.Column(scale=1):
                model_status = gr.Textbox(
                    label="モデル状態", value=ec.preload_status, interactive=False,
                    lines=1, max_lines=2,
                )
            with gr.Column(scale=2):
                activity_display = gr.Textbox(
                    label="進捗モニター", value="待機中", interactive=False,
                    lines=6, max_lines=12,
                )

        # Auto-refresh timer (always active, 1s interval is lightweight)
        monitor_timer = gr.Timer(value=1, active=True)

        def _poll_all():
            return ec.preload_status, monitor.render(), f"### 現在のエンジン: **{_engine_label()}**"

        monitor_timer.tick(
            _poll_all,
            outputs=[model_status, activity_display, engine_banner],
        )

        # ──────────────────────────────────
        # Tab 1: Voice Creation
        # ──────────────────────────────────
        with gr.Tab("ボイス作成", elem_id="tut-tab-create"):
            with gr.Tabs():
                build_design_tab()
                build_clone_tab()
                build_tuning_panel()

        # ──────────────────────────────────
        # 台本ページ (/script/)。開くとそのまま移る
        # ──────────────────────────────────
        with gr.Tab("台本") as script_tab:
            gr.Markdown("[台本ページを開く](/script/)")
        script_tab.select(None, js="() => { location.href = '/script/'; }")

        # ──────────────────────────────────
        # Tab 2: Script Batch Generation
        # ──────────────────────────────────
        with gr.Tab("セリフ一括生成"):
            # State
            script_df = gr.State(None)
            char_voice_map = gr.State({})

            # ① File load
            gr.Markdown("### ① ファイル読み込み\n*元のExcelまたはNG修正後のExcelを読み込めます*", elem_id="tut-batch-1")
            with gr.Row():
                script_file = gr.File(label="CSV / Excel ファイル", file_types=[".csv", ".xlsx", ".xls"])
                script_load_btn = gr.Button("読み込み", variant="primary")
                template_btn = gr.Button("テンプレート作成")
            template_file = gr.File(label="ダウンロード", visible=False)
            script_load_status = gr.Textbox(label="ステータス", interactive=False)

            # ② Table display
            gr.Markdown("### ② セリフテーブル", elem_id="tut-batch-2")
            gr.Markdown("*セリフ仮名は読みが曖昧な箇所のみ手動入力（空欄ならセリフをそのまま使用）*")
            script_table = gr.Dataframe(
                headers=SCRIPT_COLUMNS,
                label="セリフデータ",
                interactive=True,
                wrap=True,
            )

            # ③ Character-Voice mapping
            gr.Markdown("### ③ キャラ⇔ボイス紐付け", elem_id="tut-batch-3")
            char_dd = gr.Dropdown(choices=[], label="キャラ選択", interactive=True)

            script_load_btn.click(
                load_script_file,
                inputs=[script_file],
                outputs=[script_df, script_load_status, char_dd],
            ).then(
                lambda df: df if df is not None else gr.update(),
                inputs=[script_df],
                outputs=[script_table],
            )

            # テンプレート作成: 生成と同時にセリフテーブルへ反映し、DLリンクも出す。
            # (元ファイルパスもセットされるので、編集後そのまま「上書き保存」が効く)
            template_btn.click(
                create_template,
                outputs=[script_df, script_load_status, char_dd, template_file],
            ).then(
                lambda df: df if df is not None else gr.update(),
                inputs=[script_df],
                outputs=[script_table],
            )

            # Update script_df when table is edited
            script_table.change(
                lambda df: df,
                inputs=[script_table],
                outputs=[script_df],
            )

            with gr.Row():
                map_voice_dd = gr.Dropdown(choices=vm.get_voice_choices(), label="ボイス", interactive=True)
                map_assign_btn = gr.Button("割り当て")
            map_display = gr.Textbox(label="現在の割り当て", interactive=False, lines=5)

            map_assign_btn.click(
                assign_voice_to_char,
                inputs=[char_dd, map_voice_dd, char_voice_map],
                outputs=[char_voice_map, map_display],
            )

            # Refresh voice dropdown
            map_refresh_btn = gr.Button("ボイス一覧更新")
            map_refresh_btn.click(
                lambda: gr.update(choices=vm.get_voice_choices()),
                outputs=[map_voice_dd],
            )

            # Preset
            gr.Markdown("### プリセット", elem_id="tut-batch-preset")
            with gr.Row():
                preset_name_input = gr.Textbox(label="プリセット名", placeholder="プロジェクトA")
                preset_save_btn = gr.Button("保存")
                preset_dd = gr.Dropdown(choices=list_presets(), label="プリセット読込")
                preset_load_btn = gr.Button("読込")
            preset_status = gr.Textbox(label="プリセット状態", interactive=False)

            preset_save_btn.click(
                save_preset, inputs=[preset_name_input, char_voice_map],
                outputs=[preset_status],
            ).then(lambda: gr.update(choices=list_presets()), outputs=[preset_dd])

            preset_load_btn.click(
                load_preset, inputs=[preset_dd],
                outputs=[char_voice_map, preset_status],
            ).then(
                lambda m: "\n".join([f"  {k} → {v}" for k, v in m.items()]) if m else "",
                inputs=[char_voice_map], outputs=[map_display],
            )

            # セリフテーブル保存
            with gr.Row():
                script_save_btn = gr.Button("セリフテーブルを元ファイルに上書き保存")
            script_save_status = gr.Textbox(label="保存結果", interactive=False)

            script_save_btn.click(
                save_script_table,
                inputs=[script_df],
                outputs=[script_save_status],
            )

            # ④ Batch generation
            gr.Markdown("### ④ 一括生成", elem_id="tut-batch-4")

            # クローン安定化チェック表示
            with gr.Row():
                check_stable_btn = gr.Button("🔍 ボイスカードの安定化設定を確認", variant="secondary")
            stable_check_text = gr.Textbox(label="安定化設定", interactive=False, lines=12, visible=False)

            def _check_stable_settings(mapping_state):
                if not mapping_state:
                    return gr.update(value="キャラ⇔ボイスの割り当てを設定してください", visible=True)
                lines = ["キャラ → ボイス | 設定状態", "=" * 60]
                for char_name, voice_name in mapping_state.items():
                    try:
                        vc_cfg = vm.load_voice(voice_name)
                        # 共通フィールド
                        speed = getattr(vc_cfg, "speed", 1.0) or 1.0
                        max_pause = getattr(vc_cfg, "max_pause_sec", 0.0) or 0.0
                        caption = (getattr(vc_cfg, "default_caption", "") or "").strip()
                        speed_str = f"{float(speed):.2f}x" + (" (調整中)" if abs(float(speed) - 1.0) > 0.01 else "")
                        pause_str = (f"{float(max_pause):.2f}s" if float(max_pause) > 0 else "無効")
                        caption_str = caption if caption else "(なし)"
                        seed_str = str(vc_cfg.seed) if vc_cfg.seed >= 0 else "未設定"

                        warnings = []
                        if vc_cfg.voice_type == "clone" and vc_cfg.seed < 0:
                            seed_str = "未設定(自動で42使用)"
                            warnings.append("⚠️seed未設定")
                        if vc_cfg.voice_type == "design":
                            # v5 の高速版はデザイン声をカードの sample.wav を参照にして読む
                            sample = getattr(vc_cfg, "sample_audio_path", "") or ""
                            if not (sample and os.path.exists(sample)):
                                warnings.append("⚠️sample.wav 無し (読めません。作り直してください)")
                        if vc_cfg.voice_type == "custom":
                            warnings.append("⚠️v1 のカスタムボイス (読むたびに声が変わります)")
                        warning_str = " ".join(warnings) if warnings else "✅安定"

                        lines.append(f"  {char_name} → {voice_name} [{vc_cfg.voice_type}] {warning_str}")
                        lines.append(f"    seed={seed_str}  話速={speed_str}  最大ポーズ={pause_str}  話し方={caption_str}")
                    except Exception as e:
                        lines.append(f"  {char_name} → {voice_name}: ⚠️ {say_error(e)}")
                return gr.update(value="\n".join(lines), visible=True)

            check_stable_btn.click(
                _check_stable_settings,
                inputs=[char_voice_map],
                outputs=[stable_check_text],
            )

            with gr.Row():
                batch_btn = gr.Button("一括生成", variant="primary", size="lg")
                batch_stop_btn = gr.Button("停止", variant="stop")
            with gr.Row():
                batch_skip_existing = gr.Checkbox(label="未生成のみ (既存WAVスキップ)", value=True)
                batch_clone_stable = gr.Checkbox(label="クローン安定化 (seed固定)", value=True)
                batch_check_opt = gr.Checkbox(label="セリフチェック (Whisper照合)", value=False, elem_id="tut-batch-check")
                batch_only_star = gr.Checkbox(label="★ のみ生成 (おすすめ列が★の行のみ)", value=False)
            with gr.Row():
                batch_max_sec = gr.Number(label="1行最大秒数", info="0=無効 / 例:5.0=超過行に⚠️警告", value=0.0, precision=1)
            batch_status = gr.Textbox(label="生成ステータス", interactive=False, lines=5)

            # ⑤ 生成結果テーブル
            gr.Markdown("### ⑤ 生成結果 (行をクリックで再生)", elem_id="tut-batch-5")
            result_table = gr.Dataframe(
                headers=RESULT_COLUMNS,
                label="生成結果",
                interactive=True,
                wrap=True,
            )
            selected_row_idx = gr.State(-1)

            with gr.Row():
                result_audio = gr.Audio(label="プレビュー", interactive=False)
            with gr.Row():
                result_info = gr.Textbox(label="選択中の行", interactive=False)
                result_regen_btn = gr.Button("🔄 この行を再生成", variant="secondary")
                result_check_btn = gr.Button("🔍 この行をチェック", variant="secondary")
                ng_report_btn = gr.Button("📋 NGレポート", variant="secondary")
            ng_report_text = gr.Textbox(label="NGレポート", interactive=False, lines=10, visible=False)

            # 一括生成 → ステータス + 結果テーブル表示
            batch_btn.click(
                run_batch_generation,
                inputs=[script_df, char_voice_map, batch_skip_existing, batch_clone_stable, batch_check_opt, batch_only_star, batch_max_sec],
                outputs=[batch_status, result_table],
            )
            batch_stop_btn.click(
                stop_batch,
                outputs=[batch_status],
            )

            # 結果テーブル行クリック → 再生
            result_table.select(
                on_result_row_select,
                outputs=[result_audio, result_info, selected_row_idx],
            )

            # 再生成ボタン (生成のみ。チェックは別ボタンで)
            result_regen_btn.click(
                regenerate_row,
                inputs=[selected_row_idx, script_df, char_voice_map, result_table],
                outputs=[result_audio, result_info, result_table],
            )

            # チェックボタン (声質+セリフ照合)
            result_check_btn.click(
                check_row,
                inputs=[selected_row_idx, script_df, result_table],
                outputs=[result_audio, result_info, result_table],
            )

            # NGレポート
            def _show_ng_report():
                report = generate_ng_report()
                return gr.update(value=report, visible=True)

            ng_report_btn.click(
                _show_ng_report,
                outputs=[ng_report_text],
            )

            # ⑥ Export
            gr.Markdown("### ⑥ エクスポート", elem_id="tut-batch-6")
            with gr.Row():
                export_dir = gr.Textbox(label="出力先", value=cfg.output_dir)
            with gr.Row():
                export_btn = gr.Button("音声を一括エクスポート (WAV)", variant="primary")
                result_save_btn = gr.Button("生成結果テーブルを保存 (Excel)")
            with gr.Row():
                ng_export_btn = gr.Button("NG行をExcel出力", variant="stop")
            export_status = gr.Textbox(label="エクスポートステータス", interactive=False, lines=5)
            ng_export_file = gr.File(label="修正済みExcel (このまま①で読み込み可)", visible=False)

            export_btn.click(
                export_all, inputs=[script_df, export_dir],
                outputs=[export_status],
            )
            result_save_btn.click(
                save_result_table, inputs=[result_table, export_dir],
                outputs=[export_status],
            )

            def _export_ng(df_data, out_dir):
                msg, fpath = export_ng_excel(df_data, out_dir)
                if fpath:
                    return msg, gr.update(value=fpath, visible=True)
                return msg, gr.update(visible=False)

            ng_export_btn.click(
                _export_ng,
                inputs=[script_df, export_dir],
                outputs=[export_status, ng_export_file],
            )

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
        with gr.Tab("設定"):  # Tab 3
            gr.Markdown("### マスコット (ノア)")
            set_noa_visible = gr.Checkbox(
                value=True, label="ノアを表示する", interactive=True,
                info="右上のマスコット(ノア)の表示/非表示。消えてしまったノアもここで復活します。",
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
    server, _, _ = app.launch(server_name="127.0.0.1", server_port=int(os.environ.get("NOATTS_UI_PORT") or 7860),
                              favicon_path=str(_favicon) if _favicon.exists() else None, prevent_thread_lock=True)
    script_page.attach(server)
    app.block_thread()
