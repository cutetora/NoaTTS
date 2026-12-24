"""ボイスデザインで作った声の「ザラザラ」を見分ける。

基準は 2026-12-23 に 12 本を耳で聞いた答えに合わせたもの。耳より厳しめに出るので、画面では言い切らない (docs/pitfalls.md)。
"""
from math import gcd

import numpy as np

HOLES_MIN = -27.0   # 2〜8kHz のなだらかさ (dB)。小さいほど音が欠けている
HNR_MIN = 6.0       # 声と雑音の比 (dB)。小さいほど雑音が混じっている
HOLES_GOOD = -24.0  # ここより上なら「きれい」。HOLES_MIN との間は、お手本にするとザラつきが気になることがある
MARKS = ("◎ きれい", "△ 少しザラつくかも", "⚠ ザラザラかも")


def measure(wav, sr: int) -> tuple[float, float] | None:
    """(2〜8kHz のなだらかさ, 声と雑音の比) を返す。短すぎる・声が無い時は None。"""
    from scipy.signal import resample_poly
    a = np.asarray(wav, dtype=np.float32)
    if a.ndim > 1:
        a = a.mean(axis=1)
    if len(a) < sr * 0.5:
        return None
    g = gcd(int(sr), 16000)
    x = resample_poly(a, 16000 // g, int(sr) // g)
    n, win = 1024, np.hanning(1024)
    frames = np.lib.stride_tricks.sliding_window_view(x, n)[::160] * win
    power = np.abs(np.fft.rfft(frames, axis=1)) ** 2 + 1e-12
    level = 10 * np.log10((frames ** 2).mean(axis=1) + 1e-12)
    # 声の高さ 70〜400Hz に当たるずれで、波形がどれだけ繰り返しているか (1 に近いほど雑音が無い)
    ac = np.fft.irfft(power, axis=1)
    ac_win = np.fft.irfft(np.abs(np.fft.rfft(win)) ** 2)
    rep = (ac[:, 40:230] / ac[:, :1] / (ac_win[40:230] / ac_win[0])).max(axis=1).clip(0, 0.9999)
    voiced = (level > np.percentile(level, 95) - 20) & (rep > 0.5) & (level > -70)
    if voiced.sum() < 10:
        return None
    band = power[voiced][:, 128:512]
    holes = np.median(10 * np.log10(np.exp(np.log(band).mean(axis=1)) / band.mean(axis=1)))
    hnr = np.median(10 * np.log10(rep[voiced] / (1 - rep[voiced])))
    return float(holes), float(hnr)


def roughness(wav, sr: int) -> float:
    """0 以下なら問題なし。正ならザラザラで、大きいほどひどい。測れない時は 0。"""
    m = measure(wav, sr)
    if m is None:
        return 0.0
    return max((HOLES_MIN - m[0]) / 10, (HNR_MIN - m[1]) / 5)


def grade(wav, sr: int) -> int | None:
    """MARKS の番号 (0=きれい 1=少しザラつくかも 2=ザラザラかも)。測れない時は None。"""
    m = measure(wav, sr)
    if m is None:
        return None
    if m[0] < HOLES_MIN or m[1] < HNR_MIN:
        return 2
    return 0 if m[0] >= HOLES_GOOD else 1
