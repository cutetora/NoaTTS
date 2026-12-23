"""台本ページの生成。1 行 = 1 テイク (WAV + JSON)。同じ条件のテイクは作り直さずに返す。"""
import hashlib
import json
import re
import threading
import time
from functools import lru_cache
from pathlib import Path

import numpy as np
import soundfile as sf

from engine.audio_utils import adjust_speed, check_audio_duration, trim_interior_pauses, trim_silence
from engine.engine_control import cfg, get_engine, mark_generating, vm
from engine.remote_v5_engine import DaemonUnavailable
from engine.text_utils import normalize_tts_text
from . import listen

TAKES = Path(cfg.script_dir) / "takes"
_write_lock = threading.Lock()
_count_lock = threading.Lock()
_running = 0
_touched: set[str] = set()


def load_card(name: str):
    if not name:
        raise ValueError("ボイスが選ばれていません")
    if name not in {d.name for d in vm.voices_dir.iterdir()}:
        raise ValueError(f"ボイス '{name}' が見つかりません")
    return vm.load_voice(name)


def reference(vc) -> str:
    """声の元になる音声。デザイン声は sample.wav を参照にして読む (daemon の読み上げと同じ)"""
    return vc.ref_audio_path if vc.voice_type == "clone" else vc.sample_audio_path


def list_voices() -> list[dict]:
    """名前はフォルダ名。手でコピーしたカードは config.json の name が元のままで、重なることがある"""
    out = []
    for d in sorted(vm.voices_dir.iterdir(), key=lambda p: p.name.lower()):
        if d.name.startswith("_") or not ((d / "config.json").is_file() or (d / "config.default.json").is_file()):
            continue
        try:
            vc = vm.load_voice(d.name)
        except Exception:
            continue
        out.append(dict(name=d.name, type=vc.voice_type, about=(vc.attribute or vc.voice_description or "").strip()[:60],
                        caption=(vc.default_caption or "").strip(), usable=bool(reference(vc))))
    return out


def take_path(key: str) -> Path:
    if not re.fullmatch(r"[0-9a-f]{16}", key):
        raise FileNotFoundError(key)
    return TAKES / f"{key}.wav"


def peaks(wav: np.ndarray, sr: int) -> list[int]:
    """画面に描く波形 (0〜99)。1 秒 40 本"""
    n = max(12, min(400, int(len(wav) / sr * 40)))
    edges = np.linspace(0, len(wav), n + 1).astype(int)
    p = np.array([np.abs(wav[a:b]).max() if b > a else 0 for a, b in zip(edges[:-1], edges[1:])])
    return [int(x) for x in np.round(p / max(p.max(), 1e-6) * 99)]


def gap(a: str, b: str) -> float:
    """話し方が変わる所の間 (秒)。v5 が 1 本で読んだ時の、区切りごとの間の中央値 (「、」.45 「。」.56 「…」1.16) に合わせた"""
    a, b = (re.sub(r"[（(][^）)]*[）)]", "", s).strip() for s in (a, b))
    if re.search(r"[…‥―─][。、！？!?」』]*$", a) or re.match(r"[「『]?[…‥―─]", b):
        return 1.1
    return .5 if re.search(r"[。．！？!?♪」』]$", a) else .4 if re.search(r"[、，,]$", a) else .06


def join(wavs: list[np.ndarray], gaps: list[float], sr: int) -> np.ndarray:
    """話し方の違う音をつなぐ。端を 8 ミリ秒なだらかにして、つなぎ目の「プツッ」を防ぐ"""
    n, out = int(sr * .008), []
    for i, w in enumerate(wavs):
        w = trim_silence(w, sr, top_db=40).copy()  # 普段の 25 だと、囁きの語尾が切れることがある
        w[:n] *= np.linspace(0, 1, n, dtype=np.float32)[:len(w)]
        w[-n:] *= np.linspace(1, 0, n, dtype=np.float32)[-len(w):]
        out += [np.zeros(int(sr * gaps[i - 1]), np.float32), w] if i else [w]
    return np.concatenate(out)


@lru_cache(maxsize=24)
def _speak(kind: str, ref: str, stamp: str, text: str, style: str, seed: int) -> tuple[np.ndarray, int]:
    """途中で話し方を変えた行の片側だけを直した時に、もう片側を作り直さないよう覚えておく。
    stamp は、同じ名前で録り直した参照音声を見分けるためのもの。返した配列は書き換えないこと"""
    kw = {"ref_audio": ref} if kind == "clone" else {"sample_audio": ref}
    return get_engine().generate_for_script_row(voice_type=kind, text=text, seed=seed, clone_caption=style, **kw)


def _generating(step: int):
    global _running
    with _count_lock:
        _running += step
        mark_generating(_running > 0)


def synth(o: dict) -> dict:
    """1 行を作り、テイクの情報を返す。parts = 途中で話し方が変わる行の、読む順の [文, 話し方]"""
    name = str(o.get("voice") or "")
    vc = load_card(name)
    ref = reference(vc)
    if not ref:
        raise ValueError(f"ボイス '{name}' に参照音声がありません")
    parts = []
    for p in o.get("parts") or [o]:
        raw = str(p.get("text") or "")
        style = "。".join(s.strip().rstrip("。") for s in (vc.default_caption or "", str(p.get("style") or "")) if s.strip())
        if text := normalize_tts_text(raw).strip():
            parts.append((text, style, raw))
    if not parts:
        raise ValueError("読む文がありません")
    seed = int(o.get("seed", -1))
    if seed < 0:
        seed = vc.seed if vc.seed >= 0 else 42
    speed, pause = float(vc.speed or 1.0), float(vc.max_pause_sec or 0.0)
    st = Path(ref).stat()
    stamp = f"{st.st_mtime_ns}-{st.st_size}"
    gaps = [gap(a[2], b[2]) for a, b in zip(parts, parts[1:])]
    key = hashlib.sha1(json.dumps([name, stamp, speed, pause, [p[:2] for p in parts], gaps, seed],
                                  ensure_ascii=False).encode()).hexdigest()[:16]
    wavp = take_path(key)
    metap = wavp.with_suffix(".json")
    if metap.is_file() and wavp.is_file():
        return {**json.loads(metap.read_text(encoding="utf-8")), "cached": True}

    t0 = time.time()
    _generating(1)
    try:
        made = [_speak(vc.voice_type, ref, stamp, text, style, seed) for text, style, _ in parts]
    except DaemonUnavailable:
        raise ValueError("読み上げに繋がりません。トレイの NoaTTS を起動してください") from None
    finally:
        _generating(-1)
    sr = made[0][1]
    wav = join([w for w, _ in made], gaps, sr) if gaps else made[0][0]
    wav = trim_silence(wav, sr)
    if pause > 0:
        wav = trim_interior_pauses(wav, sr, pause)
    if speed != 1.0:
        wav = adjust_speed(wav, sr, speed)
    status, sec, _ = check_audio_duration(wav, sr, "".join(p[0] for p in parts))
    meta = dict(id=key, seed=seed, sec=round(sec, 2), peaks=peaks(wav, sr),
                warn="長すぎるかも" if "❌" in status else "", ms=int((time.time() - t0) * 1000))
    with _write_lock:
        TAKES.mkdir(parents=True, exist_ok=True)
        sf.write(str(wavp), wav, sr, subtype="PCM_16")
        metap.write_text(json.dumps(meta), encoding="utf-8")
        if name not in _touched and vc.name == name:  # touch_voice は vc.name のフォルダへ書くので、違う時は別のカードを壊す
            _touched.add(name)
            vm.touch_voice(name)
    return {**meta, "cached": False}


def check(o: dict) -> dict:
    """テイクを聞き取って、セリフと比べる。ng = 大きく違う時の短い言葉 (合っていれば "")"""
    p = take_path(str(o.get("take") or ""))
    if not p.is_file():
        raise FileNotFoundError(p.name)
    _generating(1)
    try:
        heard = listen.hear(p)
    finally:
        _generating(-1)
    return dict(heard=heard, ng=listen.differs(heard, *map(str, o.get("texts") or [])))
