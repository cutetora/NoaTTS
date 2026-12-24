"""「説明から作る」タブ (声の説明 → サンプル → お手本 → 言い方 (seed) → カードに保存)。"""
import gradio as gr

from engine.say_error import UserError, checked_name, num, say_error
from engine.voice_check import MARKS, grade
from voice import random_desc
from voice.voice_creation import (
    DESIGN_CLONE_REF_MAX_SEC, DESIGN_CLONE_REF_MIN_SEC, DESIGN_EXAMPLE, REF_TEXT, TAKE_TEXT, TEST_TEXT,
    gen_clone_refs, gen_takes, gen_voice_design, ref_seconds, save_design_as_clone, taken_name,
)
from .parts import OVERWRITE, TAKEN, TO_TUNE, note

AS_IS, REFS = "サンプルのまま", ["お手本 1", "お手本 2", "お手本 3"]
MAX, TAKES = 5, 5   # サンプルの欄の数、言い方の欄の数
PICKED, THIS = "選択中", "これにする"
NO_PICK = "*① でサンプルを作って選ぶと、保存できます*"
NO_SAMPLE = "*① でサンプルを作ると、ここで選べます*"


def _pick_rows(name, count, pick, shown=None, first=({}, {})):
    """聞いて選ぶ行を count 本作る (最初に見せるのは shown 本)。first は 1 行めの音声とボタンに足す引数 (案内が指す elem_id)。
    返り値: 行・音声・選ぶボタンのリスト"""
    rows, audios, btns = [], [], []
    for i in range(count):
        with gr.Row(visible=shown is None or i < shown, elem_classes="smp") as row:
            audios.append(gr.Audio(label=f"{name} {i + 1}", interactive=False, buttons=["download"], scale=1,
                                   **(first[0] if i == 0 else {})))
            btns.append(gr.Button(pick, interactive=False, scale=0, min_width=118, **(first[1] if i == 0 else {})))
        rows.append(row)
    return rows, audios, btns


def _marks(count, n, picked, label):
    """選ぶボタンの見た目。作ってある n 本だけ押せて、選んだ 1 本は「選択中」"""
    on = [k == picked and k < n for k in range(count)]
    return [gr.update(value=PICKED if on[k] else label, variant="primary" if on[k] else "secondary", interactive=k < n)
            for k in range(count)]


def _grade(audio):
    return grade(audio[1], audio[0])


def _filled(name, audios, marks=False):
    """marks は音のきれいさの印を付けるか。説明から作ったサンプルにだけ付ける (理由は docs/pitfalls.md)"""
    out = []
    for k, a in enumerate(audios):
        g = _grade(a) if marks else None
        out.append(gr.update(value=a, label=f"{name} {k + 1}" + ("" if g is None else f"　{MARKS[g]}")))
    return out


def _empty(name, count, start=0):
    return [gr.update(value=None, label=f"{name} {k + 1}") for k in range(start, count)]


def _ref_of(pick, audios, seeds, meta, ref_pick, refs):
    """カードのお手本にする音声。返り値: (音声, それを作った seed, 作った時の文など)。まだ無ければ None"""
    if ref_pick in REFS:
        i, made = REFS.index(ref_pick), (refs or {}).get("audios") or []
        return (made[i], refs["seeds"][i], refs) if i < len(made) else None
    i = int(num(pick, 0))
    if not audios or not 0 <= i < len(audios):
        return None
    return audios[i], seeds[i] if seeds and i < len(seeds) else -1, meta or {}


def _take_of(pick, ref_pick, takes, take_pick):
    """選んだ言い方の番号。今のお手本で読ませたものが無ければ None (お手本を変えたら、前の言い方は使わない)"""
    t, i = takes or {}, int(num(take_pick, -1))
    return i if t.get("of") == [int(num(pick, 0)), ref_pick] and 0 <= i < len(t.get("seeds") or []) else None


def _view(audios, seeds, pick, refs, ref_pick, takes, take_pick):
    """選んだものに合わせて、選ぶボタンの印と「保存する内容」を直す。返り値は VIEW の並び"""
    n, pick = len(audios or []), int(num(pick, 0))
    made = len((refs or {}).get("audios") or [])
    take = _take_of(pick, ref_pick, takes, take_pick)
    n_takes = len(takes["audios"]) if (takes or {}).get("of") == [pick, ref_pick] else 0
    asis, warn = NO_SAMPLE, ""
    if 0 <= pick < n:
        sec = ref_seconds(audios[pick])
        asis = f"**サンプル {pick + 1} のまま**（{sec:.1f} 秒。"
        asis += ("このままで使えます）" if DESIGN_CLONE_REF_MIN_SEC <= sec <= DESIGN_CLONE_REF_MAX_SEC
                 else "⚠ 目安の 3〜10 秒の外です。左の「お手本を作り直す」がおすすめ）")
        g = _grade(audios[pick])
        if g:
            warn = f"サンプル {pick + 1} は「{MARKS[g]}」です。お手本もザラつくことがあります。聞いて気にならなければ、そのままで大丈夫です。"
    ref = _ref_of(pick, audios, seeds, {}, ref_pick, refs)
    summary = NO_PICK
    if ref:
        how = f"言い方 {take + 1}" if take is not None else ("お手本" if ref_pick in REFS else "サンプル") + "を作った時のまま"
        seed = takes["seeds"][take] if take is not None else ref[1]
        summary = (f"保存する内容　声: **サンプル {pick + 1}** ／ お手本: **{ref_pick}**（{ref_seconds(ref[0]):.1f} 秒）"
                   f" ／ 言い方: **{how}**（seed={seed}）")
    return (_marks(MAX, n, pick, "この声にする") + [asis] + _marks(1, min(n, 1), 0 if ref_pick == AS_IS else -1, THIS)
            + _marks(len(REFS), made, REFS.index(ref_pick) if ref_pick in REFS else -1, THIS)
            + _marks(TAKES, n_takes, -1 if take is None else take, THIS)
            + [gr.update(value=warn, visible=bool(warn)), summary])


def build_design_tab():
    """返り値: (最後に保存した声の名前, 「保存した声を調整する」のボタン)。調整のタブへ移る配線は __init__.py"""
    with gr.Tab("説明から作る（デザイン）", id="design"):
        vd_audios = gr.State([])
        vd_seeds = gr.State([])
        # 生成時のテスト文/言語/声の説明。生成後に入力欄を編集しても、カードの
        # ref_text が実際に喋らせた文と食い違わないよう、生成時点の値を持っておく。
        vd_gen_meta = gr.State({})
        vd_pick = gr.State(0)          # 選んだサンプル (0 始まり)
        vd_refs = gr.State({})         # 作ったお手本。作った時の文と声の説明も一緒に持つ
        vd_ref_pick = gr.State(AS_IS)  # カードのお手本にする音声 (AS_IS か REFS のどれか)
        vd_takes = gr.State({})        # 読ませた言い方。どのお手本で読んだか (of) も一緒に持つ
        vd_take_pick = gr.State(-1)
        vd_saved = gr.State("")
        vd_lang = gr.State("Japanese")

        gr.Markdown("#### ① 声の説明を書いて、サンプルを作る")
        with gr.Row():
            with gr.Column(scale=1):
                vd_desc = gr.Textbox(
                    label="声の説明 (声の特徴を記述)",
                    placeholder=f"空欄なら、この例で作ります: {DESIGN_EXAMPLE}",
                    lines=2, elem_id="tut-design-desc",
                )
                with gr.Column(elem_id="tut-design-random", elem_classes="boxed"):
                    with gr.Row(elem_classes="boxed-top"):
                        gr.Markdown("🎲 声の説明を、組み合わせで作る")
                        vd_who = gr.Radio(list(random_desc.PARTS), value=random_desc.GIRL, show_label=False, container=False,
                                          elem_id="tut-design-who", elem_classes="seg", scale=0, min_width=250)
                    with gr.Row():
                        vd_parts = [gr.Dropdown([random_desc.ANY, *words], value=random_desc.ANY, label=name, min_width=120)
                                    for name, words in random_desc.PARTS[random_desc.GIRL].items()]
                    vd_random_btn = gr.Button("🎲 説明を作る（「おまかせ」の所はランダム）")
            with gr.Column(scale=1, elem_classes="picks"):
                with gr.Row():
                    vd_text = gr.Textbox(label="テスト文", value=TEST_TEXT, elem_id="tut-design-text", scale=4)
                    vd_num = gr.Dropdown(list(range(1, MAX + 1)), value=3, label="生成数", scale=1, min_width=96)
                vd_btn = gr.Button("サンプル生成", variant="primary", elem_id="tut-design-gen", elem_classes="go")
                gr.Markdown("聞いて、いちばん近い声を「この声にする」で選びます。名前の横の印は、音のきれいさの目安です"
                            f"（{' ／ '.join(MARKS)}）。お手本は、選んだ声のザラつきもまねます。", elem_classes="hint")
                vd_rows, vd_all_audios, vd_pick_btns = _pick_rows(
                    "サンプル", MAX, "この声にする", shown=3,
                    first=(dict(elem_id="tut-design-result"), dict(elem_id="tut-design-idx")))
                vd_status = note()

        gr.Markdown("#### ② お手本にする音声を決める")
        with gr.Row():
            with gr.Column(scale=1):
                gr.Markdown(
                    "保存したカードは、ここで決めた音声をお手本（参照音声）にして読みます。目安は 3〜10 秒です。"
                    "サンプルが短い時は、同じ声で 7 秒くらいのお手本に作り直せます。", elem_classes="hint")
                with gr.Row():
                    vd_ref_text = gr.Textbox(label="お手本の文 (読むと 7 秒くらい)", value=REF_TEXT, lines=2, min_width=320)
                    vd_ref_btn = gr.Button("お手本を作り直す", elem_id="tut-design-ref", scale=0, min_width=160)
                vd_ref_warn = gr.Markdown(visible=False, elem_id="design-rough")
                vd_ref_status = note()
            with gr.Column(scale=1, elem_id="tut-design-pick", elem_classes="picks"):
                with gr.Row(elem_classes="smp"):
                    vd_asis_info = gr.Markdown(NO_SAMPLE, elem_classes="smp-text", container=False)
                    vd_asis_btn = gr.Button(THIS, interactive=False, scale=0, min_width=118)
                _, vd_ref_audios, vd_ref_btns = _pick_rows("お手本", len(REFS), THIS)

        gr.Markdown("#### ③ 言い方を選ぶ（seed）")
        with gr.Row():
            with gr.Column(scale=1):
                gr.Markdown(
                    "同じお手本でも、seed（数字）が変わると言い方が少し変わります。保存したカードと同じ読み方で 5 通り読ませて、"
                    "好きな言い方を選べます。読ませない時は、お手本を作った時の seed になります。", elem_classes="hint")
                with gr.Row():
                    vd_take_text = gr.Textbox(label="読ませる文", value=TAKE_TEXT, min_width=320)
                    vd_take_btn = gr.Button("5 通り読ませる", elem_id="tut-design-take", scale=0, min_width=160)
                vd_take_status = note()
            with gr.Column(scale=1, elem_classes="picks"):
                _, vd_take_audios, vd_take_btns = _pick_rows("言い方", TAKES, THIS)

        gr.Markdown("#### ④ 名前を付けて保存")
        vd_summary = gr.Markdown(NO_PICK, elem_id="tut-design-summary")
        gr.Markdown("お手本の音声をまねて読む、seed を固定したカード（「音声から作る」のカードと同じ形）で保存します。",
                    elem_classes="hint")
        with gr.Row():
            vd_save_name = gr.Textbox(label="名前", placeholder="花子", elem_id="tut-design-name", scale=2)
            vd_save_attr = gr.Textbox(label="ひとこと説明 (台本で声を選ぶ一覧に出る)",
                                      placeholder="空なら「声の説明」が出ます", scale=3)
            vd_save_btn = gr.Button("この声を保存", variant="primary", elem_id="tut-design-save", scale=0, min_width=180)
        vd_overwrite = gr.Checkbox(label=OVERWRITE, value=False, visible=False)
        vd_save_status = note()
        vd_tune_btn = gr.Button(TO_TUNE, visible=False)

        def _switch_who(who, *picked):
            """選べる言葉を入れ替える。もう片方にもある言葉は、選んだまま残す。"""
            return [gr.update(choices=[random_desc.ANY, *words], value=v if v in words else random_desc.ANY)
                    for v, words in zip(picked, random_desc.PARTS[who].values())]

        def _random_desc(who, high, tone, age, talk, now):
            return random_desc.make(who, high, tone, age, talk, avoid=now)

        vd_who.change(_switch_who, inputs=[vd_who, *vd_parts], outputs=vd_parts, show_progress="hidden")
        vd_random_btn.click(_random_desc, inputs=[vd_who, *vd_parts, vd_desc], outputs=[vd_desc])

        def _rows_shown(count, audios):
            return [gr.update(visible=i < max(int(num(count, 3)), len(audios or []), 3)) for i in range(MAX)]

        vd_num.change(_rows_shown, inputs=[vd_num, vd_audios], outputs=vd_rows, show_progress="hidden")

        # 選んだものが変わると、ボタンの印と「保存する内容」を直す (_view の返り値と同じ並び)
        VIEW = vd_pick_btns + [vd_asis_info, vd_asis_btn] + vd_ref_btns + vd_take_btns + [vd_ref_warn, vd_summary]
        PICKS = [vd_audios, vd_seeds, vd_pick, vd_refs, vd_ref_pick, vd_takes, vd_take_pick]
        GEN_OUT = ([vd_audios, vd_seeds, vd_status, vd_gen_meta, vd_desc, vd_text,
                    vd_pick, vd_refs, vd_ref_pick, vd_takes, vd_take_pick, vd_ref_status, vd_take_status]
                   + vd_rows + vd_all_audios + vd_ref_audios + vd_take_audios + VIEW)
        PICK_OUT = ([vd_pick, vd_refs, vd_ref_pick, vd_takes, vd_take_pick, vd_ref_status, vd_take_status]
                    + vd_ref_audios + vd_take_audios + VIEW)
        REF_OUT = ([vd_refs, vd_ref_status, vd_ref_pick, vd_ref_text, vd_takes, vd_take_pick, vd_take_status]
                   + vd_ref_audios + vd_take_audios + VIEW)
        REF_PICK_OUT = [vd_ref_pick, vd_takes, vd_take_pick, vd_take_status] + vd_take_audios + VIEW
        TAKE_OUT = [vd_takes, vd_take_pick, vd_take_status, vd_take_text] + vd_take_audios + VIEW
        keep = gr.skip()

        def _gen_design(lang, desc, text, count):
            blank = not (desc or "").strip()
            desc, text = (desc or "").strip() or DESIGN_EXAMPLE, (text or "").strip() or TEST_TEXT
            audios, seeds, _, msg = gen_voice_design(lang, desc, text, count)
            if not audios:   # 作れなかった時は、前のサンプルを消さない
                return [keep, keep, msg] + [keep] * (len(GEN_OUT) - 3)
            if blank:
                msg = "「声の説明」が空だったので、記入例の声で作りました。書き換えて、もう一度作れます\n" + msg
            n = len(audios)
            # お手本と言い方は前のサンプルのものなので、一緒に消す
            return ([audios, seeds, msg, {"text": text, "lang": lang, "desc": desc}, desc, text, 0, {}, AS_IS, {}, -1, "", ""]
                    + [gr.update(visible=i < max(n, 3)) for i in range(MAX)]
                    + _filled("サンプル", audios, marks=True) + _empty("サンプル", MAX, n)
                    + _empty("お手本", len(REFS)) + _empty("言い方", TAKES) + _view(audios, seeds, 0, {}, AS_IS, {}, -1))

        vd_btn.click(_gen_design, inputs=[vd_lang, vd_desc, vd_text, vd_num], outputs=GEN_OUT,
                     show_progress_on=vd_all_audios)

        def _pick_sample(i):
            def pick_sample(audios, seeds, pick, refs, ref_pick, takes, take_pick):
                if i == int(num(pick, 0)):
                    return [keep] * (len(PICK_OUT) - len(VIEW)) + _view(audios, seeds, pick, refs, ref_pick, takes, take_pick)
                # お手本と言い方は前に選んだ声のものなので、消す
                return ([i, {}, AS_IS, {}, -1, "", ""] + _empty("お手本", len(REFS)) + _empty("言い方", TAKES)
                        + _view(audios, seeds, i, {}, AS_IS, {}, -1))
            return pick_sample

        for i, btn in enumerate(vd_pick_btns):
            btn.click(_pick_sample(i), inputs=PICKS, outputs=PICK_OUT, show_progress="hidden")

        def _make_refs(pick, text, audios, meta, seeds):
            i = int(num(pick, 0))
            text = (text or "").strip() or REF_TEXT
            made, made_seeds, msg = gen_clone_refs(audios[i] if audios and 0 <= i < len(audios) else None, text)
            if not made:   # 作れなかった時は、前のお手本を消さない
                return [keep, msg] + [keep] * (len(REF_OUT) - 2)
            refs = {**(meta or {}), "audios": made, "seeds": made_seeds, "text": text}
            # 言い方は前のお手本で読んだものなので、消す
            return ([refs, msg, REFS[0], text, {}, -1, ""] + _filled("お手本", made) + _empty("言い方", TAKES)
                    + _view(audios, seeds, i, refs, REFS[0], {}, -1))

        vd_ref_btn.click(_make_refs, inputs=[vd_pick, vd_ref_text, vd_audios, vd_gen_meta, vd_seeds], outputs=REF_OUT,
                         show_progress_on=vd_ref_audios)

        def _pick_ref(k):
            def pick_ref(audios, seeds, pick, refs, ref_pick, takes, take_pick):
                if k == ref_pick:
                    return [keep] * (len(REF_PICK_OUT) - len(VIEW)) + _view(audios, seeds, pick, refs, ref_pick, takes, take_pick)
                # 言い方は前のお手本で読んだものなので、消す
                return [k, {}, -1, ""] + _empty("言い方", TAKES) + _view(audios, seeds, pick, refs, k, {}, -1)
            return pick_ref

        for k, btn in zip([AS_IS, *REFS], [vd_asis_btn, *vd_ref_btns]):
            btn.click(_pick_ref(k), inputs=PICKS, outputs=REF_PICK_OUT, show_progress="hidden")

        def _make_takes(pick, ref_pick, text, audios, seeds, meta, refs):
            text = (text or "").strip() or TAKE_TEXT
            ref = _ref_of(pick, audios, seeds, meta, ref_pick, refs)
            made, made_seeds, msg = gen_takes(ref[0] if ref else None, text)
            if not made:   # 作れなかった時は、前の言い方を消さない
                return [keep, keep, msg] + [keep] * (len(TAKE_OUT) - 3)
            takes = {"audios": made, "seeds": made_seeds, "text": text, "of": [int(num(pick, 0)), ref_pick]}
            return [takes, 0, msg, text] + _filled("言い方", made) + _view(audios, seeds, pick, refs, ref_pick, takes, 0)

        vd_take_btn.click(_make_takes,
                          inputs=[vd_pick, vd_ref_pick, vd_take_text, vd_audios, vd_seeds, vd_gen_meta, vd_refs],
                          outputs=TAKE_OUT, show_progress_on=vd_take_audios)

        def _pick_take(i):
            def pick_take(audios, seeds, pick, refs, ref_pick, takes):
                return [i] + _view(audios, seeds, pick, refs, ref_pick, takes, i)
            return pick_take

        for i, btn in enumerate(vd_take_btns):
            btn.click(_pick_take(i), inputs=PICKS[:-1], outputs=[vd_take_pick] + VIEW, show_progress="hidden")

        def _save_design(pick, name, attr, overwrite, audios, seeds, meta, ref_pick, refs, takes=None, take_pick=-1):
            """選んだ声を、音声をお手本にして読むカード (voice_type=clone) として保存する。
            戻り値: (結果の文, 上書きのチェック, 保存した名前, 「保存した声を調整する」のボタン)"""
            if ref_pick in REFS and not (refs or {}).get("audios"):
                return "お手本がまだありません。「お手本を作り直す」を押すか、「サンプルのまま」を選んでください", keep, keep, keep
            ref = _ref_of(pick, audios, seeds, meta, ref_pick, refs)
            if not ref:
                return "サンプルを先に生成してください", keep, keep, keep
            try:
                name = checked_name(name, "名前")
            except UserError as e:
                return say_error(e), keep, keep, keep
            if (old := taken_name(name)) and not overwrite:
                return TAKEN.format(old), gr.update(visible=True, value=False), keep, keep
            audio, seed, made = ref
            take = _take_of(pick, ref_pick, takes, take_pick)
            msg, saved = save_design_as_clone(
                name, audio, seed if take is None else takes["seeds"][take],
                ref_text=made.get("text", ""), language=made.get("lang", "Japanese"),
                voice_desc=made.get("desc", ""), attribute=attr, overwrite=bool(overwrite),
            )
            # 上書きは 1 回きり (次の保存で、うっかり別の声を消さないよう毎回戻す)
            return msg, gr.update(visible=False, value=False), name if saved else keep, gr.update(visible=True) if saved else keep

        vd_save_btn.click(
            _save_design,
            inputs=[vd_pick, vd_save_name, vd_save_attr, vd_overwrite, vd_audios, vd_seeds, vd_gen_meta,
                    vd_ref_pick, vd_refs, vd_takes, vd_take_pick],
            outputs=[vd_save_status, vd_overwrite, vd_saved, vd_tune_btn],
        )
    return vd_saved, vd_tune_btn
