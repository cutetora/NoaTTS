"""「保存した声を調整」タブの UI 部品と配線。

ロジックは tuning_logic.py (UI非依存)。"""
import gradio as gr

from engine.engine_control import cfg, vm
from engine import style_palette
from pathlib import Path

from voice import voice_trash
from voice.voice_creation import (
    TEST_TEXT, preview_voice,
)
from .parts import note
from .tuning_logic import (
    _tune_refresh, _tune_load, _tune_extract_prompt, _tune_test,
    _tune_random_test, _tune_random5_seeds, _tune_seed_random3,
    _tune_emotion4_test, _tune_emotion4b_test, _tune_save,
)


def _delete_to_trash(name, allow):
    """ボイスをゴミ箱へ移動する (完全削除ではない。30日後に自動で完全削除)。
    確認チェックが無い・読み上げ中・同梱のボイスは移動せず、理由を返す。
    戻り値: (結果の文, ボイス一覧の更新, 確認チェックの更新=毎回 OFF に戻す)。"""
    off = gr.update(value=False)
    if not name:
        return "ボイスを選択してください", gr.update(), off
    if not allow:
        return "「削除を許可」にチェックしてから押してください", gr.update(), off
    try:
        root = Path(cfg.voices_dir).resolve().parent
        active = voice_trash.active_voice_names(root)
        r = voice_trash.move_to_trash(cfg.voices_dir, name, active)
    except voice_trash.TrashError as e:
        return str(e), gr.update(), off
    return (f"'{r['name']}' をゴミ箱へ移動しました。{voice_trash.RETENTION_DAYS}日後に自動で完全削除されます"
            f"（{voice_trash.TRASH_DIRNAME} フォルダ。読み上げ設定の「ボイスの整理」から元に戻せます）",
            gr.update(choices=vm.get_voice_choices(), value=None), off)


def build_tuning_panel():
    """返り値: 「調整するボイス」の欄 (ほかのタブで保存した声を、ここで選んだ状態にするため)"""
    with gr.Tab("保存した声を調整", id="tune") as tab:
        tune_voice_dd = _build(tab)
    return tune_voice_dd


def _build(tab):
    tune_seed_states = [gr.State(-1) for _ in range(5)]
    tune_audio_components = []
    tune_adopt_btns = []
    with gr.Row():
        # 左カラム: 声を選ぶ → 変える → 試聴 → 保存
        with gr.Column(scale=1):
            # 最初は選ばない。選んだ時にカードの設定を読むので、勝手に選ばれていると、読む前の値で上書き保存してしまう
            tune_voice_dd = gr.Dropdown(
                choices=vm.get_voice_choices(), value=None,
                label="調整するボイス", interactive=True, elem_id="tut-tune-voice",
            )
            # Temperature と prompt キャッシュは v1 (Qwen3 / Irodori v3) のカードの項目。v5 は使わないので隠し、
            # カードの値を読み書きする配線だけ残している
            tune_temp = gr.Slider(0.1, 1.0, value=0.3, step=0.05, label="Temperature", visible=False)
            tune_prompt_status = gr.Textbox(label="Promptキャッシュ状態", interactive=False, visible=False)
            tune_extract_btn = gr.Button("Promptを抽出してキャッシュ", variant="secondary", visible=False)
            with gr.Row():
                tune_speed = gr.Slider(0.7, 1.5, value=1.0, step=0.05, label="話速", info="1.0=等倍。上げると速い", elem_id="tut-tune-speed")
                tune_max_pause = gr.Slider(0.0, 1.0, value=0.0, step=0.05, label="ポーズ上限秒", info="0=無効。間を短縮")
            # 既定感情 (Style caption): 試聴に使うと同時に「設定をカードに保存」で default_caption として保存され、
            # daemon の読み上げ・台本に反映される。声は参照音声のまま、話し方だけを変える欄。
            tune_emotion = gr.Textbox(
                label="話し方 (保存対象)", lines=2, elem_id="tut-tune-style",
                placeholder="下のボタンで選ぶか、声の様子を文で書く  (空なら指定なし)",
                info="保存すると この声のいつもの話し方になり、読み上げにも反映されます。声そのものは変わりません",
            )
            _style_btns = []
            with gr.Column(elem_classes="sty-box"):
                for _g in style_palette.groups():
                    with gr.Row(elem_classes="sty-row"):
                        gr.HTML(f"<b>{_g['name']}</b>", elem_classes="sty-name")
                        for _c in _g["chips"]:
                            _style_btns.append((_c["id"], gr.Button(
                                _c["label"], variant="secondary", size="sm", elem_id=f"sty-{_c['id']}", elem_classes="sty-chip")))
            tune_test_text = gr.Textbox(label="テスト文", value=TEST_TEXT)
            with gr.Row():
                tune_test_btn = gr.Button("試聴", variant="primary", elem_id="tut-tune-test", elem_classes="go")
                tune_save_btn = gr.Button("設定をカードに保存", variant="primary", elem_id="tut-tune-save")
            tune_status = note()
            with gr.Accordion("ほかの聞き方（いろいろな文・気持ちで試す）", open=False):
                with gr.Row():
                    tune_random_btn = gr.Button("ランダム3文で試聴", variant="secondary")
                    tune_emotion4_btn = gr.Button("喜怒哀楽4種で試聴", variant="secondary")
                    tune_emotion4b_btn = gr.Button("照れ驚き眠気クール4種で試聴", variant="secondary")
            with gr.Accordion("言い方の揺れを選ぶ（シード）", open=False, elem_id="tut-tune-seed5"):
                gr.Markdown("同じ声でも、シード（数字）が変わると言い方が少し変わります。好きな言い方を探して、カードに固定できます。")
                tune_seed = gr.Number(label="Seed", info="-1=ランダム/固定値推奨", value=42, precision=0, elem_id="tut-tune-seed")
                with gr.Row():
                    tune_random5_btn = gr.Button("5シード探索", variant="secondary")
                    tune_seed_random3_btn = gr.Button("シード固定で3文", variant="secondary")
            with gr.Accordion("このボイスを削除", open=False):
                tune_del_ok = gr.Checkbox(
                    label="削除を許可（ゴミ箱へ移動。30日間は元に戻せて、その後は自動で完全削除）", value=False)
                tune_del_btn = gr.Button("このボイスを削除", variant="stop")
                tune_del_status = note()

        # 右カラム: 保存時サンプル + 試聴結果5個（各々に「このシードを採用」ボタン付き）
        with gr.Column(scale=1):
            tune_preview = gr.Audio(label="保存時サンプル", interactive=False)
            for i in range(5):
                tune_audio = gr.Audio(label=f"試聴結果 {i+1}", interactive=False, visible=(i == 0))
                tune_adopt_btn = gr.Button(f"⭐ このシードを採用", variant="secondary", visible=False, size="sm")
                tune_audio_components.append(tune_audio)
                tune_adopt_btns.append(tune_adopt_btn)

    # アクセス用エイリアス
    tune_audio = tune_audio_components[0]
    tune_audio2 = tune_audio_components[1]
    tune_audio3 = tune_audio_components[2]
    tune_audio4 = tune_audio_components[3]
    tune_audio5 = tune_audio_components[4]


    # 話し方のボタン: 押すたびに、欄へ文を入れる・外す (window.noaStyle は app.py が読み込む)
    for _id, _btn in _style_btns:
        _btn.click(None, inputs=[tune_emotion], outputs=[tune_emotion], js=f"(t) => noaStyle.toggle(t, '{_id}')")
    tune_emotion.change(None, inputs=[tune_emotion], js="(t) => { noaStyle.mark(t); }")

    # ほかのタブで保存した声・フォルダに足した声を、開いた時に一覧へ入れる。隠れている間に選ばれた声の、話し方のボタンの印も付け直す
    tab.select(_tune_refresh, outputs=[tune_voice_dd], show_progress="hidden")
    tab.select(None, inputs=[tune_emotion], js="(t) => { setTimeout(() => noaStyle.mark(t), 80); }")


    tune_voice_dd.change(
        _tune_load,
        inputs=[tune_voice_dd],
        outputs=[tune_temp, tune_seed, tune_speed, tune_max_pause, tune_prompt_status, tune_emotion],
    )
    # ボイス選択で保存時サンプルと現在アイコンも連動 (旧ボイス一覧から統合)
    tune_voice_dd.change(preview_voice, inputs=[tune_voice_dd], outputs=[tune_preview])


    tune_extract_btn.click(
        _tune_extract_prompt,
        inputs=[tune_voice_dd],
        outputs=[tune_prompt_status],
    )


    tune_test_btn.click(
        _tune_test,
        inputs=[tune_voice_dd, tune_temp, tune_seed, tune_speed, tune_max_pause, tune_test_text, tune_emotion],
        outputs=[tune_audio, tune_status],
    )


    tune_random_btn.click(
        _tune_random_test,
        inputs=[tune_voice_dd, tune_temp, tune_seed, tune_speed, tune_max_pause, tune_emotion],
        outputs=[tune_audio, tune_audio2, tune_audio3, tune_status],
    )


    tune_random5_btn.click(
        _tune_random5_seeds,
        inputs=[tune_voice_dd, tune_temp, tune_test_text, tune_speed, tune_max_pause, tune_emotion],
        outputs=tune_audio_components + tune_seed_states + tune_adopt_btns + [tune_status],
    )

    # 「このシードを採用」ボタンの処理
    for i in range(5):
        tune_adopt_btns[i].click(
            lambda s: (s, f"seed={s} を採用しました"),
            inputs=[tune_seed_states[i]],
            outputs=[tune_seed, tune_status],
        )


    tune_seed_random3_btn.click(
        _tune_seed_random3,
        inputs=[tune_voice_dd, tune_temp, tune_seed, tune_speed, tune_max_pause, tune_emotion],
        outputs=tune_audio_components + tune_adopt_btns + [tune_status],
    )


    tune_emotion4_btn.click(
        _tune_emotion4_test,
        inputs=[tune_voice_dd, tune_temp, tune_seed, tune_speed, tune_max_pause, tune_emotion],
        outputs=tune_audio_components + tune_adopt_btns + [tune_status],
    )
    tune_emotion4b_btn.click(
        _tune_emotion4b_test,
        inputs=[tune_voice_dd, tune_temp, tune_seed, tune_speed, tune_max_pause, tune_emotion],
        outputs=tune_audio_components + tune_adopt_btns + [tune_status],
    )


    tune_save_btn.click(
        _tune_save,
        inputs=[tune_voice_dd, tune_temp, tune_seed, tune_speed, tune_max_pause, tune_emotion],
        outputs=[tune_status],
    )

    tune_del_btn.click(
        _delete_to_trash, inputs=[tune_voice_dd, tune_del_ok],
        outputs=[tune_del_status, tune_voice_dd, tune_del_ok],
    )
    return tune_voice_dd
