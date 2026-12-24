"""「音声から作る」タブ (参照音声から声をまねる、BGM除去付き)。"""
import gradio as gr

from engine.audio_utils import trim_interior_pauses, adjust_speed
from engine.say_error import num
from voice.voice_creation import TEST_TEXT, gen_voice_clone, remove_bgm, save_voice_action, taken_name
from .parts import OVERWRITE, TAKEN, TO_TUNE, note


def build_clone_tab():
    """返り値: (最後に保存した声の名前, 「保存した声を調整する」のボタン)。調整のタブへ移る配線は __init__.py"""
    with gr.Tab("音声から作る（クローン）", id="clone", elem_id="tut-tab-clone"):
        vc_audios = gr.State([])
        vc_used_ref = gr.State("")   # 作った時の参照音声。保存の前に欄を空にされても、これを使う
        vc_saved = gr.State("")
        vc_lang = gr.State("Japanese")
        with gr.Row():
            # 左: お手本の音声を入れて作る
            with gr.Column(scale=1):
                vc_ref_audio = gr.Audio(label="参照音声 (3〜10秒)", type="filepath", elem_id="tut-ref-audio")
                vc_bgm_btn = gr.Button("BGM除去 (Demucs)", elem_id="tut-bgm-btn")
                vc_bgm_status = gr.Textbox(label="BGM除去ステータス", interactive=False, visible=False)
                # Irodori は書き起こしを使わない (参照音声だけでまねる)。カードの ref_text 欄のために残して隠す
                vc_ref_text = gr.Textbox(label="参照音声の書き起こし", visible=False)
                vc_text = gr.Textbox(label="テスト文", value=TEST_TEXT)
                vc_btn = gr.Button("クローン生成", variant="primary", elem_id="tut-gen-btn", elem_classes="go")
                vc_status = note()
                with gr.Accordion("話速とポーズ（保存した後でも変えられます）", open=False):
                    with gr.Row():
                        vc_speed = gr.Slider(0.7, 1.5, value=1.0, step=0.05, label="話速", info="1.0=等倍")
                        vc_max_pause = gr.Slider(0.0, 1.0, value=0.0, step=0.05, label="ポーズ上限秒", info="0=無効")

            # 右: 聞く → 保存
            with gr.Column(scale=1):
                vc_bgm_audio = gr.Audio(label="BGM除去済み音声 (試聴・DL可)", visible=False)
                vc_result_audio = gr.Audio(label="クローン結果", elem_id="tut-result")
                gr.Markdown("#### この声を保存")
                vc_save_name = gr.Textbox(label="名前", placeholder="ナレーター", elem_id="tut-save-name")
                vc_overwrite = gr.Checkbox(label=OVERWRITE, value=False, visible=False)
                with gr.Row():
                    vc_save_btn = gr.Button("この声を保存", variant="primary", elem_id="tut-save-btn")
                    vc_tune_btn = gr.Button(TO_TUNE, visible=False)
                vc_save_status = note()

        def _remove_bgm(audio_path):
            vocals_path, msg = remove_bgm(audio_path)
            if vocals_path:
                return (
                    gr.update(value=msg, visible=True),
                    gr.update(value=vocals_path, visible=True),
                    vocals_path,  # auto-set as ref audio
                )
            return (
                gr.update(value=msg, visible=True),
                gr.update(visible=False),
                audio_path,  # keep original
            )

        vc_bgm_btn.click(
            _remove_bgm,
            inputs=[vc_ref_audio],
            outputs=[vc_bgm_status, vc_bgm_audio, vc_ref_audio],
        )

        def _gen_clone(ref_path, ref_txt, lang, text, speed, max_pause):
            speed, max_pause = num(speed, 1.0) or 1.0, num(max_pause, 0.0)
            results, msg = gen_voice_clone(ref_path, ref_txt, lang, text)
            if results:
                sr, wav = results[0]
                if max_pause > 0:
                    wav = trim_interior_pauses(wav, sr, max_pause)
                if speed != 1.0:
                    wav = adjust_speed(wav, sr, speed)
                results = [(sr, wav)]
                msg = f"{msg} | 話速 {speed}倍、ポーズ上限 {max_pause}秒"
            audio_out = results[0] if results else None
            return results, msg, audio_out, ref_path if results else ""

        vc_btn.click(
            _gen_clone,
            inputs=[vc_ref_audio, vc_ref_text, vc_lang, vc_text, vc_speed, vc_max_pause],
            outputs=[vc_audios, vc_status, vc_result_audio, vc_used_ref],
        )

        def _save_clone(name, audios, ref_path, ref_txt, lang, speed, max_pause, overwrite=False):
            """戻り値: (結果の文, 上書きのチェック, 保存した名前, 「保存した声を調整する」のボタン)"""
            keep = gr.skip()
            if not audios:
                return "先にクローンを生成してください", keep, keep, keep
            if (old := taken_name(name)) and not overwrite:
                return TAKEN.format(old), gr.update(visible=True, value=False), keep, keep
            msg, saved = save_voice_action(
                name, "clone", lang, "", "", ref_path, ref_txt, audios[0],
                speed=speed, max_pause_sec=max_pause,
            )
            # 上書きは 1 回きり (次の保存で、うっかり別の声を消さないよう毎回戻す)
            return (msg, gr.update(visible=False, value=False), (name or "").strip() if saved else keep,
                    gr.update(visible=True) if saved else keep)

        vc_save_btn.click(
            _save_clone,
            inputs=[vc_save_name, vc_audios, vc_used_ref, vc_ref_text, vc_lang, vc_speed, vc_max_pause, vc_overwrite],
            outputs=[vc_save_status, vc_overwrite, vc_saved, vc_tune_btn],
        )
    return vc_saved, vc_tune_btn
