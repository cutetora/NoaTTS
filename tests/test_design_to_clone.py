"""デザイン→クローンカード保存 (voice_creation.save_design_as_clone) の単体テスト。

GPU/モデル不要: 一時フォルダの VoiceManager に差し替え、prompt 抽出はしない。
実行: python tests/test_design_to_clone.py
"""
import json
import os
import sys
import tempfile
from pathlib import Path

_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, _ROOT)
os.chdir(_ROOT)

import numpy as np

from voice.voice_manager import VoiceManager
import voice.voice_creation as vcm

SR = 24000
FAIL = 0


def check(name, cond, detail=""):
    global FAIL
    if cond:
        print(f"  PASS: {name}")
    else:
        FAIL += 1
        print(f"  FAIL: {name} {detail}")


def tone(sec, pad=0.5):
    """前後に無音(pad秒)を持つ sec 秒の音声。"""
    t = np.arange(int(SR * sec)) / SR
    body = (0.3 * np.sin(2 * np.pi * 220 * t)).astype(np.float32)
    silence = np.zeros(int(SR * pad), dtype=np.float32)
    return SR, np.concatenate([silence, body, silence])


tmp = tempfile.mkdtemp(prefix="noa_d2c_")
vcm.vm = VoiceManager(tmp)
vcm.cfg.voices_dir = tmp


def save(name, audio=None, overwrite=False, seed=12345, ref_text="こんにちは"):
    return vcm.save_design_as_clone(
        name, audio if audio is not None else tone(5.0), seed, ref_text,
        "Japanese", "高めの声", "明るい", overwrite=overwrite, extract_prompt=False)


print("== 基本保存 ==")
msg, ok = save("花子_clone")
check("保存成功", ok, msg)
d = Path(tmp) / "花子_clone"
conf = json.loads((d / "config.json").read_text(encoding="utf-8"))
check("type=clone", conf["voice_type"] == "clone")
check("seed 引き継ぎ", conf["seed"] == 12345)
check("ref_text=テスト文", conf["ref_text"] == "こんにちは")
check("voice_description 引き継ぎ", conf["voice_description"] == "高めの声")
check("ref_audio.wav と sample.wav がある",
      (d / "ref_audio.wav").exists() and (d / "sample.wav").exists())
import soundfile as sf
ref_len = len(sf.read(str(d / "ref_audio.wav"))[0]) / SR
smp_len = len(sf.read(str(d / "sample.wav"))[0]) / SR
check("ref は無音トリム済み (≈5秒)、sample は元のまま (≈6秒)",
      4.8 < ref_len < 5.2 and 5.8 < smp_len < 6.2, f"ref={ref_len} sample={smp_len}")
check("config.json にパスはファイル名のみ", conf["ref_audio_path"] == "ref_audio.wav", conf["ref_audio_path"])
check("5秒は警告なし", "⚠️" not in msg)

print("== 上書き ==")
(d / "stale.txt").write_text("old", encoding="utf-8")
msg, ok = save("花子_clone")
check("同名は許可なしで拒否", not ok and "上書き" in msg, msg)
check("拒否時は既存を触らない", (d / "stale.txt").exists())
msg, ok = save("花子_clone", overwrite=True, seed=7)
check("許可ありで上書き成功", ok, msg)
check("フォルダがクリーンになる (旧ファイル消滅)", not (d / "stale.txt").exists())
check("新しい seed が入る", json.loads((d / "config.json").read_text(encoding="utf-8"))["seed"] == 7)

print("== 上書き中に保存が失敗したら旧カードを戻す ==")
before = (d / "config.json").read_text(encoding="utf-8")
(d / "keep.txt").write_text("keep", encoding="utf-8")
_orig_save = vcm.vm.save_voice
def _boom(*a, **k):
    raise OSError("disk full (test)")
vcm.vm.save_voice = _boom
msg, ok = save("花子_clone", overwrite=True, seed=999)
vcm.vm.save_voice = _orig_save
check("失敗は saved=False", not ok, msg)
check("旧 config.json がそのまま残る", (d / "config.json").read_text(encoding="utf-8") == before)
check("旧フォルダの他ファイルも残る", (d / "keep.txt").exists())
check("退避フォルダの残骸が無い",
      not [p for p in Path(tmp).parent.iterdir() if p.name.startswith(".voice_bak_") and p.parent == Path(tmp).parent
           and (p / "old").exists()])

print("== 大文字小文字だけ違う名前 ==")
save("Hanako")
msg, ok = save("hanako")
check("大文字小文字違いも同名として拒否し、既存の実名と種別を表示", not ok and "Hanako" in msg and "clone" in msg, msg)
msg, ok = save("hanako", overwrite=True)
check("許可すれば上書きできる", ok, msg)

print("== 長さ警告 ==")
msg, ok = save("short", audio=tone(1.0))
check("1秒は保存されるが警告", ok and "⚠️" in msg, msg)
msg, ok = save("long", audio=tone(12.0))
check("12秒は保存されるが警告", ok and "⚠️" in msg, msg)

print("== 入力検証 ==")
for bad in ["", "  ", "..", "a/b", "a\\b", "x:y", "花子.", "花子 .", "con", "NUL", "com1.txt", "lpt9"]:
    msg, ok = save(bad)
    check(f"不正名 {bad!r} は拒否", not ok, msg)
check("voices_dir の外は作られない", not (Path(tmp).parent / "b").exists())
msg, ok = vcm.save_design_as_clone("ng", None, 1, "x", "Japanese", extract_prompt=False)
check("サンプル無しは拒否", not ok, msg)
msg, ok = save("ng2", ref_text="  ")
check("テスト文が空なら拒否", not ok, msg)
msg, ok = save("noseed", seed=-1)
check("seed=-1 もそのまま -1", ok and json.loads((Path(tmp) / "noseed" / "config.json").read_text(encoding="utf-8"))["seed"] == -1)

print("== clone_prompt キャッシュ (エンジン差し替え) ==")
class _Eng:
    def __init__(self, ret):
        self.ret = ret
    def extract_clone_prompt(self, ref_audio, ref_text):
        return self.ret

save("cache1")
c1 = Path(tmp) / "cache1"
(c1 / "clone_prompt.pt").write_bytes(b"x")
_orig_get = vcm.get_engine
vcm.get_engine = lambda: _Eng(str(c1 / "clone_prompt.pt"))
st = vcm.extract_prompt_cache("cache1")
conf = json.loads((c1 / "config.json").read_text(encoding="utf-8"))
check("Irodori(.pt): 成功扱い", st.startswith("✅"), st)
check("Irodori(.pt): カードに .pt をファイル名のみで記録", conf["clone_prompt_path"] == "clone_prompt.pt", conf["clone_prompt_path"])
check("Irodori(.pt): pkl を作らない", not (c1 / "clone_prompt.pkl").exists())
check("Irodori(.pt): load_voice が実パスに解決", vcm.vm.load_voice("cache1").clone_prompt_path == str(c1 / "clone_prompt.pt"))

save("cache2")
c2 = Path(tmp) / "cache2"
vcm.get_engine = lambda: _Eng(str(c2 / "ref_audio.wav"))  # Irodori の失敗フォールバック (参照音声パス)
st = vcm.extract_prompt_cache("cache2")
check("Irodori(フォールバック): 警告を返し何も記録しない",
      st.startswith("⚠️") and json.loads((c2 / "config.json").read_text(encoding="utf-8"))["clone_prompt_path"] == ""
      and not (c2 / "clone_prompt.pkl").exists(), st)

save("cache3")
c3 = Path(tmp) / "cache3"
vcm.get_engine = lambda: _Eng({"dummy": "qwen prompt"})  # Qwen3 は pickle 化できるオブジェクト
st = vcm.extract_prompt_cache("cache3")
check("Qwen3: pkl を作りカードに記録", st.startswith("✅") and (c3 / "clone_prompt.pkl").exists()
      and json.loads((c3 / "config.json").read_text(encoding="utf-8"))["clone_prompt_path"] == "clone_prompt.pkl", st)
vcm.get_engine = _orig_get

print("== 古い記録の掃除 / 退避失敗 / 音声キャッシュキー ==")
save("cache4")
c4 = Path(tmp) / "cache4"
v4 = vcm.vm.load_voice("cache4"); v4.clone_prompt_path = str(c4 / "clone_prompt.pkl")
(c4 / "clone_prompt.pkl").write_bytes(b"old"); vcm.vm.save_voice(v4)
vcm.get_engine = lambda: _Eng(str(c4 / "ref_audio.wav"))  # フォールバック(.pt以外の文字列)
vcm.extract_prompt_cache("cache4")
check("キャッシュ無しの時は古い clone_prompt_path を空にする",
      json.loads((c4 / "config.json").read_text(encoding="utf-8"))["clone_prompt_path"] == "")
vcm.get_engine = _orig_get

_orig_mk = vcm.tempfile.mkdtemp
def _mk_fail(*a, **k):
    raise PermissionError("no write (test)")
vcm.tempfile.mkdtemp = _mk_fail
before4 = (c4 / "config.json").read_text(encoding="utf-8")
msg, ok = save("cache4", overwrite=True)
vcm.tempfile.mkdtemp = _orig_mk
check("退避先を作れなければ例外にせず拒否し、旧カードは無傷",
      (not ok) and "動かせません" in msg and (c4 / "config.json").read_text(encoding="utf-8") == before4, msg)

from daemon.worker import TTSWorker
class _VC:  # _cache_path が読む属性だけ持つ最小のカード
    def __init__(self, vt, ref):
        self.name = "same"; self.voice_type = vt; self.seed = 5; self.ref_audio_path = ref
w = object.__new__(TTSWorker)
k_design = w._cache_path("こんにちは", _VC("design", ""), "", 0, 1.0)
k_clone = w._cache_path("こんにちは", _VC("clone", str(d / "ref_audio.wav")), "", 0, 1.0)
check("同名・同seed でも 種別/参照音声が違えばキャッシュキーが変わる", k_design != k_clone)
check("同じ入力ならキーは安定", k_clone == w._cache_path("こんにちは", _VC("clone", str(d / "ref_audio.wav")), "", 0, 1.0))

print("== ザラザラの見分けと作り直し ==")
from engine.voice_check import MARKS, grade, measure, roughness
rng = np.random.default_rng(0)


def voice(noise=0.0, holes=False, sr=48000):
    """200Hz の倍音を重ねた、声の代わりの音。holes は 3〜8kHz を欠けさせる。"""
    t = np.arange(sr * 2) / sr
    a = sum((0.001 if holes and k * 200 > 3000 else 1) / k ** 0.5 * np.sin(2 * np.pi * 200 * k * t + k) for k in range(1, 40))
    return (0.05 * a + noise * rng.standard_normal(len(t))).astype(np.float32), sr


ref, ref_sr = __import__("soundfile").read("voices/preset_cool/sample.wav", dtype="float32")
check("同梱の声は引っかからない", roughness(ref, ref_sr) <= 0, roughness(ref, ref_sr))
check("雑音の多い声は引っかかる", roughness(*voice(noise=0.1)) > 0, roughness(*voice(noise=0.1)))
check("音の欠けた声は引っかかる", roughness(*voice(holes=True)) > 0, roughness(*voice(holes=True)))
clean, mid, bad = voice(noise=0.005), voice(noise=0.001), voice(holes=True)
check("きれい・少しザラつくかも・ザラザラかも を分ける", [grade(*v) for v in (clean, mid, bad)] == [0, 1, 2], [measure(*v) for v in (clean, mid, bad)])
check("測れない音には印を付けない", grade(np.zeros(100), 48000) is None)
check("同梱の声は、きれい", grade(ref, ref_sr) == 0, measure(ref, ref_sr))
check("短すぎる・無音は作り直さない", roughness(np.zeros(100), 48000) == 0 and roughness(np.zeros(96000), 48000) == 0)


class _Eng:
    """決めた順に、ザラザラ度 (scores) の音を返す代わりのエンジン。"""
    loaded_models = {"design"}

    def __init__(self, scores):
        self.scores, self.n = scores, 0

    def generate_voice_design(self, **k):
        self.n += 1
        return [((np.full(48000, self.scores[self.n - 1], np.float32), 48000), 100 + self.n)]


def design(scores, num):
    eng, keep = _Eng(scores), (vcm.get_engine, vcm.roughness)
    vcm.get_engine, vcm.roughness = (lambda: eng), (lambda w, sr: float(w[0]))
    try:
        return (*vcm.gen_voice_design("Japanese", "声", "こんにちは", num, progress=lambda *a, **k: None), eng.n)
    finally:
        vcm.get_engine, vcm.roughness = keep


a, s, r, m, n = design([-1, -1], 2)
check("問題なければ作り直さない", (s, r, n) == ([101, 102], [False, False], 2) and "ザラザラ" not in m, (s, r, n, m))
a, s, r, m, n = design([1, -1, -1], 2)
check("引っかかったら作り直し、良いものを残す", (s, r, n) == ([102, 103], [False, False], 3) and "1 回作り直しました" in m, (s, r, n, m))
a, s, r, m, n = design([3, 1, 2, 4, -1], 2)
check("3 回とも駄目なら一番ましなものに印を付ける",
      (s, r, n) == ([102, 105], [True, False], 5) and "ザラザラかも: サンプル 1" in m, (s, r, n, m))
a, s, r, m, n = design([1] * 8, 2)
check("全部駄目なら説明文を変えるよう案内する", r == [True, True] and n == 8 and "「声の説明」の言葉を変えて" in m, (r, n, m))

from ui.ui_voice_create import design_tab as dt
sr_wav = [(v[1], v[0]) for v in (clean, mid, bad)]
labels = [u["label"] for u in dt._filled("サンプル", sr_wav, marks=True)]
check("サンプルの名前に、音のきれいさの印が付く", labels == [f"サンプル {i + 1}　{MARKS[i]}" for i in range(3)], labels)
check("お手本と言い方には、印を付けない", [u["label"] for u in dt._filled("お手本", sr_wav)] == ["お手本 1", "お手本 2", "お手本 3"])
warns = [dt._view(sr_wav, [1, 2, 3], i, {}, dt.AS_IS, {}, -1)[-2] for i in range(3)]
check("ザラつく声を選んだ時だけ、お手本の段で知らせる",
      [w["visible"] for w in warns] == [False, True, True] and "サンプル 2 は「△ 少しザラつくかも」" in warns[1]["value"], warns)

print("== クローン用のお手本 ==")


class _Ref:
    """参照音声の中身と seed を控えて、決めた長さの音を返す代わりのエンジン。"""
    def __init__(self, sec):
        self.sec, self.refs, self.seeds = sec, [], []

    def generate_voice_clone(self, text, ref_audio, seed):
        self.refs.append((ref_audio, vcm.sf.info(ref_audio).duration))
        self.seeds.append(seed)
        return [(tone(self.sec, 0)[1], SR)]


def refs(sec, sample, text="文"):
    eng, keep = _Ref(sec), vcm.get_engine
    vcm.get_engine = lambda: eng
    try:
        return (*vcm.gen_clone_refs(sample, text, progress=lambda *a, **k: None), eng)
    finally:
        vcm.get_engine = keep


a, s, m, e = refs(7.0, tone(2.0))
check("3 本とも違う seed で作り、使った seed を返す", len(a) == 3 and s == e.seeds and len(set(s)) == 3, s)
check("無音を削ったサンプルを参照にする", all(1.9 < sec < 2.6 for _, sec in e.refs), e.refs)
check("一時ファイルを残さない", not any(os.path.exists(p) for p, _ in e.refs))
check("7 秒なら警告なし", "⚠️" not in m and "7.0秒" in m, m)
check("短い・長い時は警告", all("⚠️" in refs(sec, tone(2.0))[2] for sec in (2.0, 12.0)))
a, s, m, e = refs(7.0, None)
check("サンプルが無ければ、作らずに伝える", a == [] and not e.refs and "サンプル生成" in m, m)

print()
print("ALL PASS" if FAIL == 0 else f"{FAIL} FAILED")
sys.exit(1 if FAIL else 0)
