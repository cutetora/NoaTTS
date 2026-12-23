"""A. ボイスデザイン タブ (声の説明文から生成→キャラカード保存)。"""
import gradio as gr

from engine.say_error import num
from voice import random_desc
from voice.voice_creation import (
    DESIGN_EXAMPLE, TEST_TEXT, gen_voice_design, save_design_as_clone, save_voice_action,
)


def build_design_tab():
    # ── A. VoiceDesign ──
    with gr.Tab("A. ボイスデザイン"):
        vd_audios = gr.State([])
        vd_seeds = gr.State([])
        # 生成時のテスト文/言語/声の説明。生成後に入力欄を編集しても、クローン保存の
        # ref_text が実際に喋らせた文と食い違わないよう、生成時点の値を持っておく。
        vd_gen_meta = gr.State({})
        with gr.Row():
            # 左カラム: 入力・操作・保存
            with gr.Column(scale=1):
                vd_lang = gr.State("Japanese")
                vd_num = gr.Slider(1, 5, value=3, step=1, label="生成数")
                vd_desc = gr.Textbox(
                    label="声の説明 (声の特徴を記述)",
                    placeholder=f"空欄なら、この例で作ります: {DESIGN_EXAMPLE}",
                    lines=2, elem_id="tut-design-desc",
                )
                with gr.Accordion("🎲 声の説明を、組み合わせで作る", open=True, elem_id="tut-design-random"):
                    vd_who = gr.Radio(list(random_desc.PARTS), value=random_desc.GIRL, show_label=False, container=False,
                                      elem_id="tut-design-who", elem_classes="seg")
                    with gr.Row():
                        vd_parts = [gr.Dropdown([random_desc.ANY, *words], value=random_desc.ANY, label=name, min_width=120)
                                    for name, words in random_desc.PARTS[random_desc.GIRL].items()]
                    vd_random_btn = gr.Button("🎲 説明を作る（「おまかせ」の所はランダム）")
                vd_text = gr.Textbox(label="テスト文", value=TEST_TEXT, elem_id="tut-design-text")
                vd_btn = gr.Button("サンプル生成", variant="primary", elem_id="tut-design-gen", elem_classes="go")
                vd_status = gr.Textbox(label="ステータス", interactive=False, lines=6)

                # ── Save as character card ──
                gr.Markdown("#### キャラカードとして保存")
                with gr.Row():
                    vd_save_idx = gr.Slider(1, 5, value=1, step=1, label="保存サンプル番号", elem_id="tut-design-idx")
                    vd_save_name = gr.Textbox(label="キャラ名", placeholder="花子")
                # 保存対象サンプルのseedを明示 (VoiceDesignは声=seed依存のため再現に必須)
                vd_save_seed_info = gr.Markdown("*（サンプル未生成）*")
                vd_save_attr = gr.Textbox(
                    label="キャラ属性 (一括生成で最優先される人物像)",
                    placeholder="例: 明るく元気なお姉さん、ハキハキした話し方",
                    lines=2,
                )
                vd_save_btn = gr.Button("キャラカード保存", variant="primary")
                vd_save_status = gr.Textbox(label="保存結果", interactive=False)

                # ── Save as clone card (デザインの声を参照音声として固定) ──
                gr.Markdown(
                    "#### クローンカードとして保存（この声を固定）\n"
                    "上で選んだサンプルを**参照音声**、テスト文を**書き起こし**、"
                    "seed をそのままクローンカードに引き継ぎます。"
                    "声質は参照音声で決まり、クローンの seed は抑揚の揺れを固定します。"
                    "参照音声は 3〜10 秒が目安です。"
                )
                vd_clone_name = gr.Textbox(
                    label="クローンカード名", placeholder="空なら「キャラ名_clone」")
                vd_clone_overwrite = gr.Checkbox(
                    label="同名カードがあれば上書きを許可（フォルダを削除して作り直す）",
                    value=False)
                vd_clone_btn = gr.Button("クローンカードとして保存", variant="secondary", elem_id="tut-design-clone")
                vd_clone_status = gr.Textbox(
                    label="クローン保存結果", interactive=False, lines=3)

            # 右カラム: 生成結果(サンプル試聴)
            with gr.Column(scale=1):
                vd_audio1 = gr.Audio(label="サンプル 1", elem_id="tut-design-result")
                vd_audio2 = gr.Audio(label="サンプル 2")
                vd_audio3 = gr.Audio(label="サンプル 3")
                vd_audio4 = gr.Audio(label="サンプル 4", visible=False)
                vd_audio5 = gr.Audio(label="サンプル 5", visible=False)
        vd_all_audios = [vd_audio1, vd_audio2, vd_audio3, vd_audio4, vd_audio5]

        def _switch_who(who, *picked):
            """選べる言葉を入れ替える。もう片方にもある言葉は、選んだまま残す。"""
            return [gr.update(choices=[random_desc.ANY, *words], value=v if v in words else random_desc.ANY)
                    for v, words in zip(picked, random_desc.PARTS[who].values())]

        def _random_desc(who, high, tone, age, talk, now):
            return random_desc.make(who, high, tone, age, talk, avoid=now)

        vd_who.change(_switch_who, inputs=[vd_who, *vd_parts], outputs=vd_parts, show_progress="hidden")
        vd_random_btn.click(_random_desc, inputs=[vd_who, *vd_parts, vd_desc], outputs=[vd_desc])

        def _gen_design(lang, desc, text, count):
            blank = not (desc or "").strip()
            desc, text = (desc or "").strip() or DESIGN_EXAMPLE, (text or "").strip() or TEST_TEXT
            audios, seeds, rough, msg = gen_voice_design(lang, desc, text, count)
            if blank and audios:
                msg = "「声の説明」が空だったので、記入例の声で作りました。書き換えて、もう一度作れます\n" + msg
            updates = []
            for i in range(5):
                if i < len(audios):
                    updates.append(gr.update(value=audios[i], visible=True,
                                             label=f"サンプル {i+1} (seed={seeds[i]})"
                                                   + (" ⚠ ザラザラかも" if rough[i] else "")))
                else:
                    updates.append(gr.update(value=None, visible=i < 3,
                                             label=f"サンプル {i+1}"))
            seed_info = (f"**保存サンプル 1 → seed={seeds[0]}** （このseedがカードに保存され再現に使われます）"
                         if seeds else "*（サンプル未生成）*")
            meta = {"text": text, "lang": lang, "desc": desc} if audios else {}
            return [audios, seeds, msg, seed_info, meta, desc if audios else gr.update(), text] + updates

        vd_btn.click(
            _gen_design,
            inputs=[vd_lang, vd_desc, vd_text, vd_num],
            outputs=[vd_audios, vd_seeds, vd_status, vd_save_seed_info, vd_gen_meta,
                     vd_desc, vd_text]
                    + vd_all_audios,
        )

        def _show_save_seed(idx, seeds):
            """保存サンプル番号を変えたら、そのサンプルのseedを表示する。"""
            i = int(num(idx, 1)) - 1
            if seeds and 0 <= i < len(seeds):
                return f"**保存サンプル {i + 1} → seed={seeds[i]}** （このseedがカードに保存され再現に使われます）"
            return "*（そのサンプルは未生成）*"

        vd_save_idx.change(
            _show_save_seed,
            inputs=[vd_save_idx, vd_seeds],
            outputs=[vd_save_seed_info],
        )

        def _save_design(idx, name, audios, seeds, lang, meta, attr):
            i = int(num(idx, 1)) - 1
            if not audios or i >= len(audios):
                return "サンプルを先に生成してください", gr.update()
            seed = seeds[i] if seeds and i < len(seeds) else -1
            return save_voice_action(
                name, "design", lang, "", (meta or {}).get("desc", ""), "", "",
                audios[i], seed=seed, attribute=attr,
            )

        vd_save_btn.click(
            _save_design,
            inputs=[vd_save_idx, vd_save_name, vd_audios, vd_seeds,
                    vd_lang, vd_gen_meta, vd_save_attr],
            outputs=[vd_save_status, gr.State()],
        )

        def _save_design_clone(idx, clone_name, overwrite, audios, seeds, meta,
                               char_name, attr):
            i = int(num(idx, 1)) - 1
            if not audios or i >= len(audios):
                return "サンプルを先に生成してください", gr.update(value=False)
            name = (clone_name or "").strip()
            if not name and (char_name or "").strip():
                name = f"{char_name.strip()}_clone"
            seed = seeds[i] if seeds and i < len(seeds) else -1
            meta = meta or {}
            msg, _saved = save_design_as_clone(
                name, audios[i], seed,
                ref_text=meta.get("text", ""), language=meta.get("lang", "Japanese"),
                voice_desc=meta.get("desc", ""), attribute=attr,
                overwrite=bool(overwrite),
            )
            # 上書き許可は1回きり (次の保存で誤って消さないよう毎回戻す)
            return msg, gr.update(value=False)

        vd_clone_btn.click(
            _save_design_clone,
            inputs=[vd_save_idx, vd_clone_name, vd_clone_overwrite, vd_audios,
                    vd_seeds, vd_gen_meta, vd_save_name, vd_save_attr],
            outputs=[vd_clone_status, vd_clone_overwrite],
        )
