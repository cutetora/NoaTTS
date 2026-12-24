"""「保存した声を調整」のロジック (UI非依存・全関数が引数渡し)。

試聴/シード探索/喜怒哀楽/設定保存のハンドラ群。UI部品を一切掴んでいないため
単体で呼び出してテストできる。"""
import os
import time

from pathlib import Path

import gradio as gr

from engine import style_palette
from engine.engine_control import cfg, vm, monitor, get_engine, sample_audio_kw
from engine.audio_utils import trim_silence, trim_interior_pauses, adjust_speed
from engine.say_error import num, say_error
from voice.voice_creation import TEST_TEXT, extract_prompt_cache


def _numbers(seed, speed, max_pause):
    """数の欄。空欄なら seed=-1 (ランダム)・等倍・ポーズ上限なし。"""
    return max(-1, int(num(seed, -1))), num(speed, 1.0) or 1.0, max(0.0, num(max_pause, 0.0))


def _speak(eng, vc, text, seed, speed, max_pause, caption, trim=True):
    """カードの声で 1 本作り、話速とポーズまで仕上げる。デザインの声は、読み上げと同じく sample.wav で読む。"""
    kw = sample_audio_kw(eng, vc)
    if vc.voice_type == "design" and not kw["sample_audio"]:
        (wav, sr), _ = eng.generate_voice_design(text=text, language=vc.language, instruct=vc.voice_description, seed=seed)[0]
    else:
        wav, sr = eng.generate_for_script_row(
            voice_type=vc.voice_type, text=text, language=vc.language, speaker=vc.speaker,
            ref_audio=vc.ref_audio_path, voice_description=vc.voice_description, seed=seed,
            clone_caption=(caption or "").strip(), **kw)
    if trim:
        wav = trim_silence(wav, sr)
    if max_pause > 0:
        wav = trim_interior_pauses(wav, sr, max_pause)
    if speed != 1.0:
        wav = adjust_speed(wav, sr, speed)
    return sr, wav


def _tune_refresh():
    # 旧「保存済みボイス一覧」を統合したため全ボイス対象 (クローン限定フィルタ廃止)
    return gr.update(choices=vm.get_voice_choices())


def _tune_load(name):
    if not name:
        return 0.5, -1, 1.0, 0.0, "ボイスを選択してください", ""
    try:
        vc_cfg = vm.load_voice(name)
    except Exception as e:
        gr.Warning(say_error(e))
        return 0.5, -1, 1.0, 0.0, "", ""
    temp = vc_cfg.clone_temperature if vc_cfg.clone_temperature > 0 else 0.5
    speed = getattr(vc_cfg, "speed", 1.0) or 1.0
    max_pause = getattr(vc_cfg, "max_pause_sec", 0.0) or 0.0
    default_caption = getattr(vc_cfg, "default_caption", "") or ""
    # v5 は prompt キャッシュを使わない (欄は隠している)
    prompt_status = ""
    return temp, vc_cfg.seed, float(speed), float(max_pause), prompt_status, default_caption


def _tune_extract_prompt(name):
    # 実体は voice_creation.extract_prompt_cache (デザイン→クローン保存と共用)
    return extract_prompt_cache(name)


def _tune_test(name, temp, seed, speed, max_pause, test_text, emotion_caption=""):
    if not name:
        return None, "ボイスを選択してください"
    try:
        seed, speed, max_pause = _numbers(seed, speed, max_pause)
        vc_cfg = vm.load_voice(name)
        vm.touch_voice(name)
        eng = get_engine()
        caption = (emotion_caption or "").strip()
        t0 = time.time()
        sr, wav = _speak(eng, vc_cfg, (test_text or "").strip() or TEST_TEXT, seed, speed, max_pause, caption, trim=False)
        elapsed = time.time() - t0
        # 感情は v5 の Style caption として渡る (声は参照音声のまま)
        cap_line = f"\n  🎭 話し方: 「{caption}」" if caption else ""
        pause_line = f"\n  ポーズ上限: {max_pause}秒" if max_pause > 0 else ""
        info = (
            f"生成完了 ({elapsed:.1f}s) | 音声長 {len(wav)/sr:.1f}s\n"
            f"  seed: {seed if seed >= 0 else 'ランダム'}\n"
            f"  話速: {speed}x"
            f"{pause_line}"
            f"{cap_line}"
        )
        return (sr, wav), info
    except Exception as e:
        return None, say_error(e)


_RANDOM_SENTENCES = [
    "おはようございます、今日もいい天気ですね。",
    "えっ、本当に？ それはすごいね！",
    "ちょっと待ってください、今行きますから。",
    "うーん、どうしようかな…迷っちゃうな。",
    "やったー！ ついに完成したよ！",
    "ごめんなさい、少し遅れちゃいました。",
    "ねえねえ、聞いて聞いて！ すっごい話があるの！",
    "お疲れ様です。今日は大変でしたね。",
    "あのさ、ちょっと相談があるんだけど…",
    "わあ、きれい！ こんな景色初めて見た！",
    "もう、しょうがないなぁ。仕方ないか。",
    "ありがとう、すごく嬉しい！",
    "はい、了解しました。すぐに取り掛かります。",
    "えへへ、ちょっと照れちゃうな。",
    "さて、そろそろ始めましょうか。",
]


def _tune_random_test(name, temp, seed, speed, max_pause, emotion_caption=""):
    if not name:
        return None, None, None, "ボイスを選択してください"
    try:
        import random
        texts = random.sample(_RANDOM_SENTENCES, 3)
        seed, speed, max_pause = _numbers(seed, speed, max_pause)
        vc_cfg = vm.load_voice(name)
        vm.touch_voice(name)
        eng = get_engine()

        audios = []
        for txt in texts:
            audios.append(_speak(eng, vc_cfg, txt, seed, speed, max_pause, emotion_caption))

        status = f"3文生成完了 seed={seed}\n"
        status += "\n".join([f"  {i+1}. {t}" for i, t in enumerate(texts)])
        return (
            gr.update(value=audios[0], visible=True),
            gr.update(value=audios[1], visible=True),
            gr.update(value=audios[2], visible=True),
            status,
        )
    except Exception as e:
        return None, None, None, say_error(e)


def _tune_random5_seeds(name, temp, test_text, speed, max_pause, emotion_caption=""):
    """Generate 5 versions with random seeds - to find the best seed."""
    if not name:
        return [None]*5 + [-1]*5 + [gr.update(visible=False)]*5 + ["ボイスを選択してください"]
    try:
        import random
        seeds = [random.randint(1, 2**31 - 1) for _ in range(5)]
        _, speed, max_pause = _numbers(-1, speed, max_pause)
        test_text = (test_text or "").strip() or TEST_TEXT
        vc_cfg = vm.load_voice(name)
        vm.touch_voice(name)
        eng = get_engine()

        audios = []
        monitor.start(f"5シード生成: {name}")
        for idx, s in enumerate(seeds):
            monitor.update(idx / 5, f"seed {idx+1}/5: {s}")
            audios.append(_speak(eng, vc_cfg, test_text, s, speed, max_pause, emotion_caption))
        monitor.finish("5シード生成完了")

        status = "5つのseedで生成完了\n"
        for i, s in enumerate(seeds):
            status += f"  試聴結果 {i+1}: seed={s}\n"
        # Audios + seed states + adopt buttons + status
        audio_updates = [
            gr.update(value=audios[i], visible=True, label=f"試聴結果 {i+1} (seed={seeds[i]})")
            for i in range(5)
        ]
        adopt_updates = [gr.update(visible=True) for _ in range(5)]
        return audio_updates + seeds + adopt_updates + [status]
    except Exception as e:
        msg = say_error(e)
        monitor.finish(msg)
        return [None]*5 + [-1]*5 + [gr.update(visible=False)]*5 + [msg]


# シード固定でランダム3文試聴 (一貫性確認用)
def _tune_seed_random3(name, temp, seed, speed, max_pause, emotion_caption=""):
    if not name:
        return [None]*5 + [gr.update(visible=False)]*5 + ["ボイスを選択してください"]
    if num(seed, -1) < 0:
        return [None]*5 + [gr.update(visible=False)]*5 + ["seed値を固定してください (採用ボタン or 手動入力)"]
    try:
        import random
        texts = random.sample(_RANDOM_SENTENCES, 3)
        seed, speed, max_pause = _numbers(seed, speed, max_pause)
        vc_cfg = vm.load_voice(name)
        vm.touch_voice(name)
        eng = get_engine()

        audios = []
        monitor.start(f"シード固定3文生成: {name} seed={seed}")
        for idx, txt in enumerate(texts):
            monitor.update(idx / 3, f"{idx+1}/3: {txt[:15]}")
            audios.append(_speak(eng, vc_cfg, txt, seed, speed, max_pause, emotion_caption))
        monitor.finish("3文生成完了")

        status = f"seed={seed} 固定で3文生成完了\n"
        for i, t in enumerate(texts):
            status += f"  {i+1}. {t}\n"
        audio_updates = [
            gr.update(value=audios[i], visible=True, label=f"試聴結果 {i+1}: {texts[i][:20]}")
            for i in range(3)
        ] + [gr.update(value=None, visible=False) for _ in range(2)]
        adopt_updates = [gr.update(visible=False) for _ in range(5)]
        return audio_updates + adopt_updates + [status]
    except Exception as e:
        msg = say_error(e)
        monitor.finish(msg)
        return [None]*5 + [gr.update(visible=False)]*5 + [msg]


# 感情4種セット (各 (表示名, テストセリフ, 話し方のボタンの id))。喜怒哀楽 と もう1系統。
_EMOTION_SAMPLES = [
    ("喜", "やった〜! ついに完成したよ! めっちゃ嬉しい!", "joy"),
    ("怒", "もう! 何回言わせるの? いい加減にしてよ!", "rage"),
    ("哀", "ごめん…ちょっと一人にしてくれる? 今は無理…", "sad"),
    ("楽", "ふふっ、楽しいね。こうして話してるだけで安心するな。", "fun"),
]
# 別系統の4種 (照れ・驚き・眠気・クール)。喜怒哀楽より細やかなニュアンス。
_EMOTION_SAMPLES2 = [
    ("照れ", "えっ、そ、そんなこと言われたら…照れちゃうじゃん…", "shy"),
    ("驚き", "ええっ!? 嘘でしょ!? 信じられない、本当に!?", "shock"),
    ("眠気", "ふぁ…あ…もう眠くて…まぶたが…重い…おやすみ…", "sleepy"),
    ("クール", "ふん。別に。どうでもいいわ、そんなこと。", "cold"),
]


def _tune_emotion_set(name, temp, seed, speed, max_pause, emotion_caption, samples, set_label):
    """感情セット(samples)を順に caption として生成・試聴する汎用ハンドラ。
    喜怒哀楽4種・別系統4種で共有。最大5枠 (4種+空き1) に対応。"""
    if not name:
        return [None]*5 + [gr.update(visible=False)]*5 + ["ボイスを選択してください"]
    try:
        seed, speed, max_pause = _numbers(seed, speed, max_pause)
        vc_cfg = vm.load_voice(name)
        vm.touch_voice(name)
        eng = get_engine()

        audios = []
        extra_cap = (emotion_caption or "").strip()
        n = len(samples)
        monitor.start(f"{set_label}生成: {name} seed={seed}")
        for idx, (emo, txt, chip) in enumerate(samples):
            monitor.update(idx / max(n, 1), f"{idx+1}/{n}: {emo}")
            # 「喜」のような名前だけだと声がほとんど変わらないので、声の様子を書いた文で渡す
            cap = style_palette.say(chip) + extra_cap
            audios.append(_speak(eng, vc_cfg, txt, seed, speed, max_pause, cap))
        monitor.finish(f"{set_label}生成完了")

        status = f"{set_label}生成完了 (seed={seed})\n"
        for emo, txt, _ in samples:
            status += f"  [{emo}] {txt}\n"
        audio_updates = [
            gr.update(value=audios[i], visible=True,
                      label=f"[{samples[i][0]}] {samples[i][1][:25]}")
            for i in range(n)
        ] + [gr.update(value=None, visible=False) for _ in range(5 - n)]
        adopt_updates = [gr.update(visible=False) for _ in range(5)]
        return audio_updates + adopt_updates + [status]
    except Exception as e:
        msg = say_error(e)
        monitor.finish(msg)
        return [None]*5 + [gr.update(visible=False)]*5 + [msg]


def _tune_emotion4_test(name, temp, seed, speed, max_pause, emotion_caption=""):
    return _tune_emotion_set(name, temp, seed, speed, max_pause, emotion_caption,
                             _EMOTION_SAMPLES, "喜怒哀楽4種")


def _tune_emotion4b_test(name, temp, seed, speed, max_pause, emotion_caption=""):
    return _tune_emotion_set(name, temp, seed, speed, max_pause, emotion_caption,
                             _EMOTION_SAMPLES2, "照れ驚き眠気クール4種")


def _tune_save(name, temp, seed, speed, max_pause, default_caption=""):
    if not name:
        return "ボイスを選択してください"
    try:
        vc_cfg = vm.load_voice(name)
        seed, speed, max_pause = _numbers(seed, speed, max_pause)
        vc_cfg.clone_temperature = num(temp, 0.3)
        vc_cfg.seed = seed
        vc_cfg.speed = speed
        vc_cfg.max_pause_sec = max_pause
        # 既定感情 (この声をこの感情で恒久的に読ませる)。design/clone で読み上げに反映。
        vc_cfg.default_caption = (default_caption or "").strip()
        vm.save_voice(vc_cfg)
        cap_msg = f", 話し方「{vc_cfg.default_caption}」" if vc_cfg.default_caption else ""
        return f"'{name}' の設定を保存しました (seed={seed if seed >= 0 else "ランダム"}, 話速={speed}倍, ポーズ上限={max_pause}秒{cap_msg})"
    except Exception as e:
        return f"保存できませんでした。{say_error(e)}"

