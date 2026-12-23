"""Voice Studio の生成エンジン。生成は読み上げ daemon の POST /synth に頼む。

モデル (Irodori-TTS v5) は daemon が 1 つだけ持ち、スタジオ側では読み込まない (VRAM を二重に使わないため)。
daemon が止まっている時は DaemonUnavailable を出す。呼び方 (generate_* の引数) は v1 のエンジンと同じにしてあり、
v5 で使わない引数 (ref_text・voice_clone_prompt・temperature など) は受け取って捨てる。
"""
import io
import json
import os
import random
import re
import urllib.error
import urllib.request

import numpy as np

from engine.say_error import UserError

# daemon と同じ規則でポートを決める (daemon/runtime.py の HTTP_PORT)
_PORT = int(os.environ.get("NOATTS_HTTP_PORT") or 7870)
_BASE = f"http://127.0.0.1:{_PORT}"


class DaemonUnavailable(UserError):
    pass


class RemoteV5Engine:
    """スタジオ用の v5 エンジン。生成はすべて daemon の /synth。"""

    # generate_for_script_row に sample_audio (カードの sample.wav) を渡してもらう印。daemon の worker と同じ
    accepts_sample_audio = True

    def __init__(self, base_url: str = _BASE):
        self.base_url = base_url

    # ── 状態 ──

    def _health(self, timeout: float = 3.0) -> dict:
        try:
            with urllib.request.urlopen(self.base_url + "/health", timeout=timeout) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception:
            return {}

    @property
    def loaded_models(self) -> list[str]:
        # スタジオは「読み込み中」表示の判定にだけ使う。daemon が持っているので常に読み込み済み扱い
        return ["irodori_v5", "clone", "design", "custom"]

    def _load_model(self, voice_type: str = "", on_progress=None):
        """daemon が v5 で立っているかを確かめる (モデルの読み込みは daemon がする)。"""
        h = self._health()
        if not h.get("ok"):
            raise DaemonUnavailable("読み上げに繋がりません。トレイの NoaTTS を起動してください")
        if h.get("engine") != "v5":
            raise DaemonUnavailable("読み上げ daemon が v5 ではありません。トレイの「読み上げエンジン」を確認してください")
        return h

    def unload(self, voice_type: str | None = None):
        """モデルは daemon の持ち物なので、スタジオからは外さない。"""

    # ── 生成 ──

    def _synth(self, text: str, *, timeout: float = 300.0, **fields) -> tuple[np.ndarray, int]:
        import soundfile as sf
        if fields.get("voice_type") == "clone" and not fields.get("ref_audio"):
            # 参照なしで頼むと、エラーにならずに毎回ちがう声で読まれる
            raise UserError("このボイスには参照音声がありません。「B. ボイスクローン」で作り直してください")
        body = json.dumps({"text": text, **fields}, ensure_ascii=False).encode("utf-8")
        req = urllib.request.Request(self.base_url + "/synth", data=body, method="POST",
                                     headers={"Content-Type": "application/json; charset=utf-8"})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                data = r.read()
        except urllib.error.HTTPError as e:
            try:
                msg = json.loads(e.read().decode("utf-8")).get("error", "")
            except Exception:
                msg = ""
            m = re.search(r"style row \d+: (\d+) tokens outside \[1,(\d+)\]", msg)
            if m:
                raise UserError(f"話し方の指示が長すぎます ({m[1]} トークン。上限は {m[2]} で、日本語だと 400 字くらいです)。短くしてください") from None
            print(f"[studio] /synth {e.code}: {msg}", flush=True)
            msg = msg.removeprefix("synthesis failed: ")
            if "is not an audio file" in msg:
                raise UserError("参照音声を読めません。ファイルが消えたか、使えない形式です。wav か mp3 を入れてください") from None
            if msg == "empty text":
                raise UserError("読む文が空です。文を入れてください") from None
            if fields.get("ref_audio") and re.search(r"audio|sndfile|decod|format", msg, re.I) and "CUDA" not in msg:
                raise UserError("参照音声を読めません。壊れているか、使えない形式です。wav か mp3 を入れてください") from None
            if "out of memory" in msg:
                raise UserError("グラボのメモリが足りません。ほかのゲームやAIソフトを閉じてから、もう一度押してください") from None
            if any("ぁ" <= c <= "ヿ" for c in msg):
                raise UserError(msg) from None
            raise UserError(f"声を作れませんでした。もう一度押してください（詳しい原因: {msg[:160] or e.code}）") from None
        except (urllib.error.URLError, ConnectionError, TimeoutError) as e:
            print(f"[studio] 読み上げに繋がらない: {e}", flush=True)
            raise DaemonUnavailable("読み上げに繋がりません。トレイの NoaTTS を起動してください。起動した直後なら、少し待ってからもう一度押してください") from None
        wav, sr = sf.read(io.BytesIO(data), dtype="float32")
        if wav.ndim > 1:
            wav = wav.mean(axis=1)
        return wav, int(sr)

    @staticmethod
    def _seed(seed) -> int:
        # -1 (ランダム) もここで決めて送る。ボイスデザインは使った seed をカードに残すため
        s = int(seed) if seed is not None else -1
        return s if s >= 0 else random.randint(0, 2**31 - 1)

    def generate_voice_clone(self, text: str, language: str = "Japanese", ref_audio: str = "",
                             ref_text: str = "", voice_clone_prompt=None, temperature: float = -1.0,
                             seed: int = -1, clone_caption: str = "") -> list[tuple[np.ndarray, int]]:
        """ref_text・voice_clone_prompt・temperature は v5 では使わない。"""
        return [self._synth(text, voice_type="clone", ref_audio=ref_audio or "",
                            seed=self._seed(seed), style_caption=clone_caption or "")]

    def generate_voice_design(self, text: str, language: str = "Japanese", instruct: str = "",
                              num_samples: int = 1, seed: int = -1):
        """声の説明 (instruct) から作る。daemon が v5 の元モデルをその時だけ読み込む
        (初回は取得と読み込みで数十秒〜数分)。返り値は [((wav, sr), seed), ...]。"""
        if not (instruct or "").strip():
            raise UserError("声の説明が空です。どんな声かを文で書いてください (例: 高めの声で可愛い感じの少女)")
        results = []
        for _ in range(int(num_samples)):
            s = self._seed(seed)
            wav_sr = self._synth(text, voice_type="design", design=True, voice_description=instruct,
                                 seed=s, timeout=900.0)
            results.append((wav_sr, s))
        return results

    def generate_custom_voice(self, text: str, language: str = "Japanese", speaker: str = "",
                              instruct: str = "", num_samples: int = 1) -> list[tuple[np.ndarray, int]]:
        """v1 の Qwen3 カスタムボイスのカード用。v5 に話者プリセットは無いので、参照なしで作る。"""
        return [self._synth(text, voice_type="custom", seed=self._seed(-1)) for _ in range(int(num_samples))]

    def generate_for_script_row(self, voice_type: str, text: str, language: str = "Japanese",
                                instruct: str = "", speaker: str = "", ref_audio: str = "",
                                ref_text: str = "", voice_description: str = "", seed: int = -1,
                                voice_clone_prompt=None, clone_temperature: float = -1.0,
                                clone_caption: str = "", sample_audio: str = "") -> tuple[np.ndarray, int]:
        """台本の 1 行。デザイン声は daemon の読み上げと同じく sample.wav を参照にして MF で読む。"""
        return self._synth(text, voice_type=voice_type, ref_audio=ref_audio or "",
                           voice_description=voice_description or instruct or "",
                           sample_audio=sample_audio or "", seed=self._seed(seed),
                           style_caption=clone_caption or "")

    @staticmethod
    def build_instruct(attribute: str, emotion: str, instruction: str, template: str) -> str:
        """属性・感情・指示を「、」でつないだ文を返す (v5 の生成には使わない)。"""
        return "、".join(p.strip() for p in (attribute, emotion, instruction) if p and p.strip())

    def extract_clone_prompt(self, ref_audio: str, ref_text: str):
        """v5 は prompt キャッシュを使わない。参照音声のパスを返すとカードには何も書かれない。"""
        return ref_audio

