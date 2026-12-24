"""作った音声を Whisper で聞き取り、セリフと大きく違わないかを見る。

漢字の読み間違いは、ほとんど見つけられない。Whisper が意味の通る漢字に直して書くため (docs/pitfalls.md)。
"""
import difflib
import re
import threading

import librosa
import numpy as np
import soundfile as sf

from engine.engine_control import cfg
from engine.say_error import UserError, say_error

MODEL = "large-v3-turbo"
_KANJI = re.compile(r"[一-龥々〆0-9]")
_lock = threading.Lock()
_model = None
_timer = None


def _free():
    global _model
    with _lock:
        _model = None   # ctranslate2 は、参照が無くなると VRAM を返す (CUDA の土台の約 0.5GB は、アプリを閉じるまで残る)


def loaded() -> bool:
    return _model is not None


def free() -> bool:
    """Whisper を今すぐ VRAM から外す (設定の画面のボタン)。載っていなかった時は False"""
    was = loaded()
    _free()
    return was


def _load():
    global _model
    if _model is None:
        import torch  # noqa: F401  CUDA の DLL は torch の中にある。先に読まないと、CUDA を入れていない PC で落ちる
        from faster_whisper import WhisperModel
        try:
            _model = WhisperModel(MODEL, device="cuda", compute_type="float16")
        except Exception as e:
            say_error(e)
            raise UserError(f"聞き取り用の Whisper を読み込めませんでした。はじめての時は、ネットの接続と、グラボのメモリの空き (約2.2GB) を確かめてください（詳しい原因: {type(e).__name__}）") from e
    return _model


def hear(path) -> str:
    """聞こえた言葉を返す。何も聞こえなければ ""。使わなくなったら、しばらくして VRAM を空ける"""
    global _timer
    with _lock:
        if _timer:
            _timer.cancel()
        try:
            wav, sr = sf.read(str(path), dtype="float32", always_2d=True)
            # ファイルのまま渡さない。faster-whisper 1.2.1 のファイル読み込みは、PyAV 19 で落ちる
            pcm = librosa.resample(wav.mean(axis=1), orig_sr=sr, target_sr=16000)
            segments, _ = _load().transcribe(np.ascontiguousarray(pcm), language="ja", beam_size=3)
            return "".join(s.text for s in segments).strip()
        finally:
            _timer = threading.Timer(max(30, int(cfg.ui_idle_unload_sec or 180)), _free)
            _timer.daemon = True
            _timer.start()


def _plain(s: str) -> str:
    """比べるための形。記号を除き、カタカナをひらがなにする"""
    s = re.sub(r"[^\w々〆]|[ー_]", "", s)
    return "".join(chr(ord(c) - 0x60) if "ァ" <= c <= "ヶ" else c for c in s)


def _differs(text: str, heard: str) -> str:
    if not heard:
        return "無音かも"
    if len(text) >= 2 and heard.count(text) >= 2:
        return "繰り返しかも"
    if len(heard) > len(text) * 2:
        return "余計な声かも"
    kana, same = not _KANJI.search(text), 0
    for op, a, b, c, d in difflib.SequenceMatcher(None, text, heard, autojunk=False).get_opcodes():
        if op == "equal":
            same += b - a
        elif op == "replace" and kana:   # 全部かなで書いたセリフは、漢字で聞き取られた所も合っていることにする
            same += min(b - a, 2 * len(_KANJI.findall(heard[c:d])))
    return "違うかも" if same < len(text) / 2 else ""


def differs(heard: str, *texts: str) -> str:
    """セリフと大きく違う時の、画面に出す短い言葉。合っていれば ""。texts (セリフと読み) のどれかに合えばよい"""
    out = [_differs(t, _plain(heard)) for t in map(_plain, texts) if t]
    return "" if "" in out or not out else out[0]
