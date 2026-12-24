"""ボイス作成ドメインのロジック (UI非依存)。

app.py から分離。サンプル生成(custom/design/clone)・BGM除去・ボイスカード保存/
削除/試聴。UI(ui_voice_create.py / app.py)から呼ばれる。
エンジン/設定/進捗は engine_control の共有層を使う。
"""
import os
import random
import re
import shutil
import sys
import tempfile
import time
from pathlib import Path

import gradio as gr
import numpy as np
import soundfile as sf

from voice.voice_manager import VoiceConfig
from engine.voice_check import roughness
from engine.say_error import UserError, checked_name, num, say_error
from engine.audio_utils import trim_silence, trim_interior_pauses, adjust_speed
from engine.engine_control import (
    cfg, vm, monitor, get_engine, mark_generating, _wait_for_preload, sample_audio_kw,
)


TEST_TEXT = "こんにちは、テスト音声です。"                        # テスト文が空の時に読む文
DESIGN_EXAMPLE = "高めの声で可愛い感じの少女、元気でハキハキした話し方"  # 「声の説明」が空の時に使う文
REF_TEXT = "こんにちは。今日はいい天気ですね。少し歩いて、おいしいものを食べに行きませんか？"  # お手本の文。読むと 7 秒くらい
TAKE_TEXT = "おはようございます。今日も一日、よろしくお願いします。"   # 言い方を聞き比べる文


def refresh_voice_list():
    return gr.update(choices=vm.get_voice_choices())


def test_saved_voice(voice_name, test_text, test_instruct):
    """Generate audio using a saved voice card for preview."""
    if not voice_name:
        return None, "ボイスを選択してください"
    if not test_text or not test_text.strip():
        return None, "テキストを入力してください"
    try:
        vc = vm.load_voice(voice_name)
        vm.touch_voice(voice_name)
        eng = get_engine()
        monitor.start(f"ボイステスト: {voice_name}")

        instruct = test_instruct.strip() if test_instruct else ""

        t0 = time.time()
        if vc.voice_type == "custom":
            # v1 の Qwen3 カスタムボイスのカード。v5 に話者は無いので参照なしで読む
            full_instruct = type(eng).build_instruct(vc.attribute, "", instruct, cfg.instruct_template) if vc.attribute else instruct
            results = eng.generate_custom_voice(
                text=test_text, language=vc.language,
                speaker=vc.speaker, instruct=full_instruct,
            )
            wav, sr = results[0]
        elif vc.voice_type == "design" and sample_audio_kw(eng, vc).get("sample_audio"):
            # v5 の読み上げはデザイン声を sample.wav で読む。試聴も同じ読み方にする
            # (説明文から作り直すと、読み上げとは別の声になる)
            wav, sr = eng.generate_for_script_row(
                voice_type="design", text=test_text, language=vc.language,
                voice_description=vc.voice_description, seed=vc.seed,
                clone_caption=instruct, **sample_audio_kw(eng, vc),
            )
        elif vc.voice_type == "design":
            full_instruct = vc.voice_description
            if vc.attribute:
                full_instruct += f"。{vc.attribute}"
            if instruct:
                full_instruct += f"。{instruct}"
            results = eng.generate_voice_design(
                text=test_text, language=vc.language,
                instruct=full_instruct, num_samples=1, seed=vc.seed,
            )
            (wav, sr), _ = results[0]
        elif vc.voice_type == "clone":
            # Irodori は ref_text を使わないので、参照音声さえあれば再生成できる。
            if not vc.ref_audio_path:
                monitor.finish("クローンボイスは参照音声が必要です")
                return None, "クローンボイスの参照データが不足しています"
            results = eng.generate_voice_clone(
                text=test_text, language=vc.language,
                ref_audio=vc.ref_audio_path, ref_text=vc.ref_text,
                seed=vc.seed,  # daemon/バッチと同じ seed で試聴する (-1 ならランダム)
            )
            wav, sr = results[0]
        else:
            return None, f"不明なボイスタイプ: {vc.voice_type}"

        elapsed = time.time() - t0
        audio_len = len(wav) / sr
        msg = f"生成完了 ({elapsed:.1f}s / 音声{audio_len:.1f}s) [{vc.voice_type}]"
        if vc.seed >= 0:
            msg += f" seed={vc.seed}"
        monitor.finish(msg)
        return (sr, wav), msg
    except Exception as e:
        msg = say_error(e)
        monitor.finish(msg)
        return None, msg


# ════════════════════════════════════════════
# Tab 1: Voice Creation
# ════════════════════════════════════════════

ROUGH_RETAKES = 3   # ザラザラだった時に作り直す回数 (サンプル 1 つにつき)


def gen_voice_design(language, voice_desc, test_text, num_samples, progress=gr.Progress()):
    """返り値は (音声, seed, ザラザラが残ったか, 状況の文)。先の 3 つはサンプルごとのリスト。

    ザラザラの声は別の seed で作り直し、直らなければ一番ましなものを残す。"""
    try:
        eng = get_engine()
        monitor.start("ボイスデザイン生成")
        if "design" not in eng.loaded_models:
            monitor.update(0, "ボイスデザイン用のモデル (v5 元モデル) を準備中... 初回はダウンロードで数分かかります")
        n = max(1, int(num(num_samples, 3)))
        voice_desc = (voice_desc or "").strip() or DESIGN_EXAMPLE
        test_text = (test_text or "").strip() or TEST_TEXT
        audio_results = []  # (sr, wav)
        seed_results = []   # seed per sample
        gen_times = []
        rough = []
        retakes = 0
        t_total = time.time()
        for i in range(n):
            monitor.update(i / n, f"サンプル {i+1}/{n} 生成中...")
            progress(i / n, desc=f"音声生成中 {i+1}/{n}...")
            t0 = time.time()
            best = None
            for take in range(ROUGH_RETAKES + 1):
                if take:
                    retakes += 1
                    note = f"サンプル {i+1}/{n} がザラザラだったので作り直し中 ({take}/{ROUGH_RETAKES})..."
                    monitor.update(i / n, note)
                    progress(i / n, desc=note)
                (wav, sr), seed_used = eng.generate_voice_design(
                    text=test_text, language=language,
                    instruct=voice_desc, num_samples=1, seed=-1,
                )[0]
                score = roughness(wav, sr)
                if best is None or score < best[0]:
                    best = (score, wav, sr, seed_used)
                if score <= 0:
                    break
            score, wav, sr, seed_used = best
            gen_time = time.time() - t0
            rough.append(score > 0)
            audio_results.append((sr, wav))
            seed_results.append(seed_used)
            gen_times.append(gen_time)
            monitor.log_step(f"サンプル{i+1} 完了 ({gen_time:.1f}s, seed={seed_used})")
        elapsed = time.time() - t_total
        times = " / ".join([f"{t:.1f}s" for t in gen_times])
        audio_lens = " / ".join([f"{len(a[1])/a[0]:.1f}s" for a in audio_results])
        seeds_str = " / ".join([str(s) for s in seed_results])
        msg = (
            f"{n}サンプル生成完了 (合計 {elapsed:.1f}s)\n"
            f"生成時間: {times}\n音声長: {audio_lens}\n"
            f"Seed: {seeds_str}"
        )
        if retakes:
            msg += f"\nザラザラの声を {retakes} 回作り直しました"
        if all(rough):
            msg += "\n⚠ 全部ザラザラかもしれません。「声の説明」の言葉を変えてみてください"
        elif any(rough):
            msg += "\n⚠ ザラザラかも: サンプル " + "・".join(str(i + 1) for i, r in enumerate(rough) if r)
        monitor.finish(msg.split("\n")[0])
        return audio_results, seed_results, rough, msg
    except Exception as e:
        msg = say_error(e)
        monitor.finish(msg)
        return [], [], [], msg


def as_ref(audio):
    """カードの参照音声にする形 (float32・前後の無音なし) にする。返り値: (wav, sr)。
    保存する時と、保存の前に読ませる時で同じ形にしないと、聞いた言い方とカードの言い方がずれる。"""
    sr, wav = audio
    wav = np.asarray(wav)
    if wav.dtype == np.int16:
        wav = wav.astype(np.float32) / 32768.0
    return trim_silence(wav, sr), sr


def ref_seconds(audio) -> float:
    """カードの参照音声にした時の長さ (秒)。"""
    wav, sr = as_ref(audio)
    return len(wav) / sr


def _read_as_clone(ref_audio, text, count, what, progress):
    """ref_audio をお手本にして、text を seed を変えて count 回読む。返り値: (音声のリスト, seed のリスト)。
    ザラザラの印は付けない。基準 (engine/voice_check.py) は説明から作ったサンプルに合わせたもので、
    まねて読んだ音は、きれいでも 2〜5dB 低く出る (2026-12-24 に 16 本で測った)。"""
    if ref_audio is None:
        raise UserError("先に「サンプル生成」で声を作ってください")
    eng = get_engine()
    monitor.start(f"{what}を作成")
    fd, path = tempfile.mkstemp(prefix="noa_sample_", suffix=".wav")
    os.close(fd)
    try:
        sf.write(path, *as_ref(ref_audio))
        audios, seeds = [], []
        for i in range(count):
            monitor.update(i / count, f"{what} {i+1}/{count} 生成中...")
            progress(i / count, desc=f"{what}を作成中 {i+1}/{count}...")
            seed = random.randint(0, 2**31 - 1)
            out, out_sr = eng.generate_voice_clone(text=text, ref_audio=path, seed=seed)[0]
            audios.append((out_sr, out))
            seeds.append(seed)
        return audios, seeds
    finally:
        Path(path).unlink(missing_ok=True)


def gen_clone_refs(sample_audio, text, count=3, progress=gr.Progress()):
    """サンプルの声をまねて、クローンの参照音声にする長めの音声を作る。返り値: (音声のリスト, seed のリスト, 結果の文)。

    「声の説明」と seed が同じでも、文を変えると別の声になる (docs/pitfalls.md)。だから説明からは作らない。"""
    try:
        text = (text or "").strip() or REF_TEXT
        audios, seeds = _read_as_clone(sample_audio, text, count, "お手本", progress)
        secs = [ref_seconds(a) for a in audios]
        msg = "お手本を作りました。長さ: " + " / ".join(f"{s:.1f}秒" for s in secs)
        if min(secs) < DESIGN_CLONE_REF_MIN_SEC or max(secs) > DESIGN_CLONE_REF_MAX_SEC:
            msg += (f"\n⚠️ {DESIGN_CLONE_REF_MIN_SEC:.0f}〜{DESIGN_CLONE_REF_MAX_SEC:.0f}秒が目安です。"
                    "「お手本の文」の長さを変えて、もう一度作ってください")
        monitor.finish(msg.split("\n")[0])
        return audios, seeds, msg
    except Exception as e:
        msg = say_error(e)
        monitor.finish(msg)
        return [], [], msg


def gen_takes(ref_audio, text, count=5, progress=gr.Progress()):
    """保存したカードが読むのと同じやり方 (ref_audio をお手本に、seed を固定) で、seed 違いを count 本読む。
    返り値: (音声のリスト, seed のリスト, 結果の文)。"""
    try:
        text = (text or "").strip() or TAKE_TEXT
        audios, seeds = _read_as_clone(ref_audio, text, count, "言い方", progress)
        msg = f"{count} 通り読みました。聞いて、好きな言い方を選んでください\nSeed: " + " / ".join(map(str, seeds))
        monitor.finish(msg.split("\n")[0])
        return audios, seeds, msg
    except Exception as e:
        msg = say_error(e)
        monitor.finish(msg)
        return [], [], msg


def gen_voice_clone(ref_audio_path, ref_text, language, test_text, progress=gr.Progress()):
    try:
        if not ref_audio_path:
            return [], "参照音声をアップロードしてください"
        if not os.path.exists(ref_audio_path):
            raise UserError("参照音声を読めません。ファイルが消えています。もう一度入れてください")
        ref, ref_sr = read_audio(ref_audio_path)  # 壊れたファイルは、作る前にここで断る
        if not str(ref_audio_path).lower().endswith((".wav", ".mp3", ".flac", ".ogg", ".m4a")):
            ref_audio_path = os.path.join(tempfile.mkdtemp(prefix="noa_ref_"), "ref.wav")  # 読み上げ側が受け取る形式にする
            sf.write(ref_audio_path, ref, ref_sr)
        eng = get_engine()
        monitor.start("ボイスクローン生成")
        if "clone" not in eng.loaded_models:
            monitor.update(0, "VoiceClone モデル読み込み中...")
        monitor.update(0.3, "クローン音声生成中...")
        progress(0.3, desc="クローン音声生成中...")
        t0 = time.time()
        results = eng.generate_voice_clone(
            text=(test_text or "").strip() or TEST_TEXT, language=language,
            ref_audio=ref_audio_path, ref_text=(ref_text or "").strip(),
        )
        elapsed = time.time() - t0
        wav, sr = results[0]
        audio_len = len(wav) / sr
        msg = f"クローン生成完了 (生成 {elapsed:.1f}s / 音声長 {audio_len:.1f}s)"
        monitor.finish(msg)
        return [(sr, wav)], msg
    except Exception as e:
        msg = say_error(e)
        monitor.finish(msg)
        return [], msg


def read_audio(path):
    """音声を (波形, sr) で読む。soundfile が読めない形式 (m4a など) は librosa に任せる。"""
    try:
        return sf.read(path)
    except sf.LibsndfileError as e:
        import librosa
        try:
            wav, sr = librosa.load(path, sr=None, mono=False)
            return wav.T, int(sr)
        except Exception:
            raise e from None


def remove_bgm(audio_path, progress=gr.Progress()):
    """Remove BGM from audio using Demucs, return vocals-only wav."""
    if not audio_path:
        return None, "音声ファイルを選択してください"
    try:
        import subprocess, tempfile, shutil
        monitor.start("BGM除去 (Demucs)")
        monitor.update(0.1, "Demucs 実行中...")

        out_dir = tempfile.mkdtemp(prefix="demucs_")
        script_path = os.path.join(out_dir, "run_demucs.py")
        vocals_out = os.path.join(out_dir, "vocals.wav").replace("\\", "/")
        wav, sr = read_audio(audio_path)
        audio_in = os.path.join(out_dir, "in.wav").replace("\\", "/")
        sf.write(audio_in, wav, sr, subtype="FLOAT")
        with open(script_path, "w", encoding="utf-8") as sf_script:
            sf_script.write(f"""
import soundfile as sf
import numpy as np
import torch
from demucs.pretrained import get_model
from demucs.apply import apply_model

# Load audio with soundfile (avoids torchaudio/torchcodec issues)
data, sr = sf.read("{audio_in}", dtype="float32")
if data.ndim == 1:
    data = np.stack([data, data])  # mono to stereo
else:
    data = data.T  # (samples, channels) -> (channels, samples)
wav = torch.from_numpy(data).float()

# Run Demucs
model = get_model("htdemucs")
model.to("cuda")
ref = wav.mean(0)
wav_norm = (wav - ref.mean()) / ref.std()
sources = apply_model(model, wav_norm[None].to("cuda"), device="cuda")[0]
sources = sources * ref.std() + ref.mean()

# Extract vocals and save
vocals = sources[model.sources.index("vocals")].cpu().numpy()
sf.write("{vocals_out}", vocals.T, sr)
print("OK")
""")
        result = subprocess.run(
            [sys.executable, script_path],
            capture_output=True, text=True, timeout=300,
        )
        if result.returncode != 0:
            print(result.stderr, flush=True)
            why = "グラボのメモリが足りません。ほかのゲームやAIソフトを閉じてください" if "out of memory" in result.stderr \
                else f"詳しい原因: {(result.stderr.strip().splitlines() or ['不明'])[-1][:160]}"
            monitor.finish("BGM を取り除けませんでした")
            return None, f"BGM を取り除けませんでした（{why}）"

        # Find vocals output
        from pathlib import Path
        vocals_files = [Path(out_dir) / "vocals.wav"]
        if not vocals_files[0].exists():
            vocals_files = list(Path(out_dir).rglob("vocals.wav"))
        if not vocals_files:
            monitor.finish("ボーカルファイルが見つかりません")
            return None, "ボーカルファイルが見つかりません"

        # Copy to persistent location
        dest = str(Path(cfg.output_dir) / "bgm_removed_vocals.wav")
        Path(cfg.output_dir).mkdir(parents=True, exist_ok=True)
        shutil.copy2(str(vocals_files[0]), dest)
        shutil.rmtree(out_dir, ignore_errors=True)

        monitor.finish("BGM除去完了")
        return dest, f"BGM除去完了 → {dest}"
    except Exception as e:
        msg = say_error(e)
        monitor.finish(msg)
        return None, msg


def save_voice_action(name, voice_type, language, speaker, voice_desc,
                      ref_audio_path, ref_text, sample_audio,
                      seed=-1, attribute="", speed=1.0, max_pause_sec=0.0):
    """Returns (status_msg, saved)。同じ名前のカードがあれば、その上に書く (確かめるのは呼ぶ側)。"""
    try:
        name = checked_name(name, "名前")
        if voice_type == "clone" and not (ref_audio_path and os.path.exists(ref_audio_path)):
            raise UserError("参照音声がありません。入れ直して、もう一度「クローン生成」を押してください")
        vc = VoiceConfig(
            name=name,
            voice_type=voice_type,
            language=language,
            attribute=attribute or "",
            speaker=speaker or "",
            voice_description=voice_desc or "",
            seed=max(-1, int(num(seed, -1))),
            ref_text=ref_text or "",
            speed=num(speed, 1.0) or 1.0,
            max_pause_sec=num(max_pause_sec, 0.0),
        )
        sample_wav = None
        sample_sr = 24000
        ref_data = None
        ref_sr_val = 24000

        if sample_audio is not None:
            sample_sr, sample_wav = sample_audio
            if isinstance(sample_wav, np.ndarray) and sample_wav.dtype == np.int16:
                sample_wav = sample_wav.astype(np.float32) / 32768.0

        if ref_audio_path and os.path.exists(ref_audio_path):
            ref_data, ref_sr_val = read_audio(ref_audio_path)
            vc.ref_audio_path = ref_audio_path

        vm.save_voice(vc, sample_audio=sample_wav, sample_sr=sample_sr,
                       ref_audio_data=ref_data, ref_sr=ref_sr_val)
        return f"'{name}' を保存しました", True
    except Exception as e:
        return f"保存できませんでした。{say_error(e)}", False


def extract_prompt_cache(name):
    """クローンカードの参照音声から clone_prompt を抽出してキャッシュし、カードに記録する (v1 のエンジン向け)。
    v5 は参照音声をそのまま使い、RemoteV5Engine.extract_clone_prompt は何も作らない。UI の抽出ボタンは隠している。
    戻り値はステータス文字列 (失敗時は「エラー: …」)。"""
    if not name:
        return "ボイスを選択してください"
    try:
        vc_cfg = vm.load_voice(name)
        if not vc_cfg.ref_audio_path or not os.path.exists(vc_cfg.ref_audio_path):
            return "ref_audioが見つかりません"
        eng = get_engine()
        monitor.start(f"Prompt抽出: {name}")
        prompt = eng.extract_clone_prompt(
            ref_audio=vc_cfg.ref_audio_path,
            ref_text=vc_cfg.ref_text,
        )
        voice_dir = Path(cfg.voices_dir) / name
        voice_dir.mkdir(parents=True, exist_ok=True)
        if isinstance(prompt, str):
            # Irodori: 戻り値は latent キャッシュ(.pt)のパス。失敗時は参照音声パスにフォールバックする。
            # パス文字列を pkl に包むと絶対パスが残り、フォルダ移動で参照が切れて
            # エラーにならず別の声で喋るため、.pt は直接カードに記録し、それ以外は何も記録しない。
            if prompt.endswith(".pt") and os.path.exists(prompt):
                vc_cfg.clone_prompt_path = prompt
                vm.save_voice(vc_cfg)
                monitor.finish("Prompt抽出完了")
                return "✅ キャッシュ済み"
            # 以前の記録 (古い pkl / .pt) を残すと「参照音声をそのまま使う」表示と食い違う
            vc_cfg.clone_prompt_path = ""
            vm.save_voice(vc_cfg)
            monitor.finish("キャッシュ生成なし")
            return "⚠️ キャッシュを作れませんでした（参照音声をそのまま使います）"
        import pickle
        prompt_path = voice_dir / "clone_prompt.pkl"
        with open(str(prompt_path), "wb") as f:
            pickle.dump(prompt, f)
        vc_cfg.clone_prompt_path = str(prompt_path)
        vm.save_voice(vc_cfg)
        monitor.finish("Prompt抽出完了")
        return "✅ キャッシュ済み"
    except Exception as e:
        monitor.finish(f"エラー: {e}")
        return f"エラー: {e}"


# デザインのサンプルをクローン参照音声に使う時の推奨長 (UI の「参照音声 3〜10秒」と同じ)
DESIGN_CLONE_REF_MIN_SEC = 3.0
DESIGN_CLONE_REF_MAX_SEC = 10.0


def _checked_voice_dir(name):
    """ボイス名を検証して (名前, voices/<名> の絶対パス) を返す。
    上書き時に rmtree するため、区切り文字や '..' で voices_dir の外を指す名前は ValueError。"""
    name = (name or "").strip()
    if not name or name in (".", "..") or any(c in name for c in '\\/:*?"<>|'):
        raise ValueError("カード名が空か、使えない文字(\\ / : * ? \" < > |)を含んでいます")
    # Windows の予約デバイス名 (CON, NUL, COM1 …) は拡張子付きでも実ファイルにならない
    if re.match(r"^(con|prn|aux|nul|com[1-9]|lpt[1-9])(\..*)?$", name, re.IGNORECASE):
        raise ValueError(f"'{name}' は Windows の予約名のため使えません")
    base = Path(cfg.voices_dir).resolve()
    d = (base / name).resolve()
    # Win32 は末尾の '.' や空白を無視するため "花子." が実際には "花子" フォルダを指し、
    # 上書き時に別カードを消しかねない (存在しない名前だと resolve では検出できない)。
    if name.endswith((".", " ")):
        raise ValueError("カード名の末尾に「.」や空白は使えません")
    # 大文字小文字だけは Windows が実在フォルダの表記に直して返すので、無視して比較する
    if d.parent != base or d.name.lower() != name.lower():
        raise ValueError("カード名が不正です")
    return name, d


def _voice_type_of(voice_dir):
    """既存カードの voice_type を表示用に読む (読めなければ「種別不明」)。"""
    import json
    try:
        data = json.loads((Path(voice_dir) / "config.json").read_text(encoding="utf-8"))
        return data.get("voice_type") or "種別不明"
    except Exception:
        return "種別不明"


def _find_existing_voice_dir(base, name):
    """voices_dir 直下から name と大文字小文字を無視して一致するフォルダを返す (無ければ None)。"""
    try:
        for p in Path(base).iterdir():
            if p.is_dir() and p.name.lower() == name.lower():
                return p
    except OSError:
        pass
    return None


def taken_name(name) -> str:
    """同じ名前 (大文字小文字は区別しない) のカードがあれば、そのフォルダ名。無ければ ""。"""
    name = (name or "").strip()
    p = _find_existing_voice_dir(cfg.voices_dir, name) if name else None
    return p.name if p else ""


def save_design_as_clone(name, sample_audio, seed, ref_text, language,
                         voice_desc="", attribute="", overwrite=False,
                         extract_prompt=False):
    """ボイスデザインで選んだサンプルを、クローンカードとして保存する。

    サンプル音声 = 参照音声(ref_audio.wav)、生成時のテスト文 = ref_text、デザインの seed =
    カードの seed。クローンの seed は声質ではなくサンプリングの揺れを固定するだけで、
    声質は参照音声が担う点に注意 (seed を引き継いでも同じ声になる保証は seed ではなく参照音声)。
    同名フォルダがある時は overwrite=True の場合だけ、フォルダごと削除して作り直す。
    Returns (status_msg, saved)。"""
    try:
        name, voice_dir = _checked_voice_dir(name)
    except ValueError as e:
        return f"保存できません: {e}", False
    if sample_audio is None:
        return "サンプルを先に生成してください", False
    if not (ref_text or "").strip():
        return "テスト文(参照音声の書き起こし)が空です。サンプルを生成し直してください", False

    sr, wav = sample_audio
    wav = np.asarray(wav)
    if wav.dtype == np.int16:
        wav = wav.astype(np.float32) / 32768.0
    # 先頭・末尾の無音は参照音声としてノイズになるので落とす (sample.wav は元のまま残す)
    ref_wav, _ = as_ref(sample_audio)
    dur = len(ref_wav) / sr
    warn = ""
    if not (DESIGN_CLONE_REF_MIN_SEC <= dur <= DESIGN_CLONE_REF_MAX_SEC):
        warn = (f"\n⚠️ 参照音声が {dur:.1f}秒です (推奨 {DESIGN_CLONE_REF_MIN_SEC:.0f}〜"
                f"{DESIGN_CLONE_REF_MAX_SEC:.0f}秒)。「お手本を作る」で、ちょうどいい長さのお手本を作れます")

    existing = _find_existing_voice_dir(voice_dir.parent, name)
    backup_root = None
    if existing is not None:
        if not overwrite:
            return (f"'{existing.name}' ({_voice_type_of(existing)}) は既に存在します。"
                    f"上書きするなら、上書きにチェックして、もう一度押してください"), False
        # 先に消さず、まず退避する。保存に失敗した時に旧カードも新カードも無くなるのを防ぐ。
        # 退避先は voices_dir の外 (残骸がボイス一覧に出ないように) で、rename できる同一ドライブ。
        try:
            backup_root = Path(tempfile.mkdtemp(prefix=".voice_bak_", dir=voice_dir.parent.parent))
            os.replace(existing, backup_root / "old")
        except OSError as e:
            if backup_root is not None:
                shutil.rmtree(backup_root, ignore_errors=True)
            return "元のカードを動かせませんでした。この声で読み上げ中なら、終わってからもう一度押してください", False

    seed = int(seed) if seed is not None and int(seed) >= 0 else -1
    vc = VoiceConfig(
        name=name, voice_type="clone", language=language or "Japanese",
        attribute=attribute or "", voice_description=voice_desc or "",
        seed=seed, ref_text=ref_text.strip(),
    )
    try:
        vm.save_voice(vc, sample_audio=wav, sample_sr=sr,
                      ref_audio_data=ref_wav, ref_sr=sr)
    except Exception as e:
        if backup_root is not None:
            shutil.rmtree(voice_dir, ignore_errors=True)  # 書きかけを消して旧カードを戻す
            try:
                os.replace(backup_root / "old", existing)
                shutil.rmtree(backup_root, ignore_errors=True)
                return f"保存できませんでした。{say_error(e)}\n(元のカードに戻しました)", False
            except OSError as e2:
                return f"保存できませんでした。{say_error(e)}\n⚠️ 元のカードを戻せませんでした。退避先: {backup_root / 'old'} ({e2})", False
        return f"保存できませんでした。{say_error(e)}", False
    if backup_root is not None:
        shutil.rmtree(backup_root, ignore_errors=True)

    msg = f"'{name}' を保存しました (お手本 {dur:.1f}秒, seed={seed})"
    if backup_root is not None:
        # daemon はボイスの読み込みを起動時と切替時にしか行わない
        msg += "\n(上書きしました。読み上げ中のボイスなら、別のボイスへ切り替えてから選び直すと反映されます)"
    if extract_prompt:
        # v5 は prompt キャッシュを使わないので既定では作らない (v1 のエンジン向けに残している)
        status = extract_prompt_cache(name)
        msg += f"\nprompt: {status}"
    return msg + warn, True


def delete_voice_action(name):
    if not name:
        return "ボイスを選択してください", gr.update()
    vm.delete_voice(name)
    return f"'{name}' を削除しました", gr.update(choices=vm.get_voice_choices())


def preview_voice(name):
    p = vm.get_sample_path(name)
    if p and os.path.exists(p):
        return p
    return None
