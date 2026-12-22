"""
Irodori-TTS v5 engine wrapper (daemon が使う IrodoriEngine と同じ呼び方)。

本体の環境では動かない (v5 は Python 3.12 以上・transformers 5 系が必要)。
.venv-v5 の環境で、NOATTS_ENGINE=irodori_v5 の daemon からだけ読み込む。

v3 との違い:
- 感情の絵文字は制御に使われない。そのまま渡すと音声が伸びるので、外して Style caption に置き換える。
- 参照音声は ref_wav をそのまま渡す。v5 のランタイムがファイル (パス・更新時刻・サイズ) ごとに
  エンコード結果をメモリに持つので、v3 の clone_prompt.pt (v3 でエンコードしたもの) は使わない。
- 既定の MeanFlow 版は Voice caption (声の説明文) を受け付けない。デザイン声のカードは
  サンプル音声 (sample.wav) を参照音声にして読む。
"""

import numpy as np
import torch

from engine.emotion_emoji import EMOJI_STYLE_V5, EMOTION_EMOJI_CHARS

# 絵文字の異体字セレクタとゼロ幅接合子。😮‍💨 や 🌬️ の一部で、単独で残ると読み上げに混ざる
_EMOJI_JOINERS = "\u200d\ufe0f"


def split_emotion_emoji(text: str) -> tuple[str, list[str]]:
    """文から感情の絵文字を外し、(外した後の文, 出てきた順の Style caption) を返す。
    同じ絵文字が何度出ても Style caption は 1 回だけ (重ねても強くはならない)。"""
    styles: list[str] = []
    # 複数文字の絵文字 (😮‍💨 等) を先に処理する
    for emo in sorted(EMOJI_STYLE_V5, key=len, reverse=True):
        if emo in text:
            text = text.replace(emo, "")
            if EMOJI_STYLE_V5[emo] not in styles:
                styles.append(EMOJI_STYLE_V5[emo])
    text = "".join(ch for ch in text if ch not in EMOTION_EMOJI_CHARS and ch not in _EMOJI_JOINERS)
    return text.strip(), styles


class IrodoriV5Engine:
    """Irodori-TTS v5 wrapper with the interface the daemon uses."""

    # 公式の MeanFlow 蒸留版。聞き比べで元モデル (40 ステップ) と差が分からず、約 4 倍速い。
    DEFAULT_CHECKPOINT = "Aratako/Irodori-TTS-v5-Small-MF"
    # 元モデル (40 ステップ)。MF 版と違い Voice caption を読める
    ORIGINAL_CHECKPOINT = "Aratako/Irodori-TTS-v5-Small"

    SPEAKERS = []
    LANGUAGES = ["Japanese"]
    # daemon がデザイン声のサンプル音声を渡してよいか (v3 の IrodoriEngine は受け取らない)
    accepts_sample_audio = True

    def __init__(self, device: str = "cuda:0", checkpoint: str | None = None):
        self.device = device
        self.checkpoint = checkpoint or self.DEFAULT_CHECKPOINT
        self._runtime = None

    @property
    def cache_tag(self) -> str:
        """音声キャッシュのキーに足す文字列。v3 で作った WAV を v5 で使い回さないため。"""
        return f"v5:{self.checkpoint}"

    @property
    def loaded_models(self) -> list[str]:
        return ["irodori_v5"] if self._runtime is not None else []

    def _load_runtime(self, on_progress=None):
        if self._runtime is not None:
            return self._runtime
        from irodori_tts.inference_runtime import InferenceRuntime, RuntimeKey, download_hf_checkpoint

        if on_progress:
            on_progress(f"[1/2] checkpoint DL/取得中 ({self.checkpoint})...")
        # v5 は tokenizer を checkpoint と同じ repo に同梱している。hf_hub_download で
        # model.safetensors だけ取ると tokenizer が無く読めないので、専用の関数で取る。
        checkpoint_path = download_hf_checkpoint(self.checkpoint)
        if on_progress:
            on_progress("[2/2] モデルをGPUにロード中...")
        self._runtime = InferenceRuntime.from_key(
            RuntimeKey(
                checkpoint=checkpoint_path,
                model_device=self.device,
                codec_device=self.device,
                model_precision="bf16",
                codec_precision="fp32",
            )
        )
        return self._runtime

    def supports_voice_caption(self) -> bool:
        rt = self._load_runtime()
        if not rt.is_meanflow:
            return True
        from irodori_tts.checkpoint import meanflow_supports_voice_caption
        return bool(meanflow_supports_voice_caption(rt.model_cfg, rt.train_cfg))

    def release_vd(self):
        """v3 の VoiceDesign 第二ランタイム解放の互換。v5 は 1 つのモデルで済むので何もしない。"""

    def unload(self, voice_type: str | None = None):
        if self._runtime is not None:
            del self._runtime
            self._runtime = None
        import gc
        gc.collect()
        torch.cuda.empty_cache()

    # ── Generation ──

    def _synthesize(self, text: str, *, ref_wav: str | None = None, seed: int | None = None,
                    voice_caption: str | None = None, style_caption: str | None = None):
        from irodori_tts.request import SamplingRequest

        text, emoji_styles = split_emotion_emoji(text)
        if not text:
            # 絵文字だけの文。外すと空になり、v5 は空文で例外を出すので短い無音を返す
            return np.zeros(2400, dtype=np.float32), 48000
        styles = [s for s in [(style_caption or "").strip()] + emoji_styles if s]
        kw = {"text": text}
        if styles:
            kw["style_caption"] = "".join(styles)
        if voice_caption:
            kw["voice_caption"] = voice_caption
        elif ref_wav:
            kw["ref_wav"] = ref_wav
        if seed is not None and seed >= 0:
            kw["seed"] = seed
        result = self._load_runtime().synthesize(SamplingRequest(**kw), log_fn=None)
        audio = result.audio
        if hasattr(audio, "cpu"):
            audio = audio.detach().float().cpu().numpy()
        return np.asarray(audio, dtype=np.float32).reshape(-1), int(result.sample_rate)

    def generate_for_script_row(
        self,
        voice_type: str,
        text: str,
        language: str = "Japanese",
        instruct: str = "",
        speaker: str = "",
        ref_audio: str = "",
        ref_text: str = "",
        voice_description: str = "",
        seed: int = -1,
        voice_clone_prompt=None,
        clone_temperature: float = -1.0,
        clone_caption: str = "",
        sample_audio: str = "",
    ) -> tuple[np.ndarray, int]:
        """1 文を生成する。clone_caption (カードの既定感情・HTTP の一時指定) は Style caption になる。
        voice_clone_prompt (v3 の latent キャッシュ) と clone_temperature は v5 では使わない。"""
        import os

        style = (clone_caption or "").strip() or None
        if voice_type == "clone":
            return self._synthesize(text, ref_wav=ref_audio or None, seed=seed, style_caption=style)
        if voice_type == "design":
            desc = (voice_description or instruct or "").strip()
            if desc and self.supports_voice_caption():
                return self._synthesize(text, voice_caption=desc, seed=seed, style_caption=style)
            # MeanFlow 版は声の説明文を読めない。カードのサンプル音声を参照音声にする
            if sample_audio and os.path.exists(sample_audio):
                return self._synthesize(text, ref_wav=sample_audio, seed=seed, style_caption=style)
            raise ValueError("このモデルは声の説明文に対応していません。"
                             "デザイン声はサンプル音声 (sample.wav) があるカードだけ読めます")
        if voice_type == "custom":
            return self._synthesize(text, seed=seed, style_caption=style)
        raise ValueError(f"Unknown voice type: {voice_type}")
