import json
from dataclasses import dataclass, field, asdict
from pathlib import Path

BASE_DIR = Path(__file__).parent
# 設定・読み辞書は conf/ に集約 (フォルダ名は config.py との衝突を避け conf)
CONF_DIR = BASE_DIR / "conf"
CONFIG_PATH = CONF_DIR / "settings.json"


@dataclass
class AppConfig:
    # TTS
    tts_engine_type: str = "qwen3"  # "qwen3" or "irodori"
    tts_model_size: str = "1.7B"
    tts_device: str = "cuda:0"
    default_language: str = "Japanese"

    # 使用モデル指定 (空文字 = 各エンジンの既定モデルを使う)
    # モデル管理UI でユーザーが選んだ HF repo_id をここに永続化する。
    irodori_checkpoint: str = ""        # 例 "Aratako/Irodori-TTS-500M-v3"
    irodori_vd_checkpoint: str = ""     # VoiceDesign 用
    # v5 daemon の使用モデル (空なら IrodoriV5Engine.DEFAULT_CHECKPOINT)。v3 の repo を
    # v5 で読むと落ちるので、irodori_checkpoint とは分けて持つ。
    irodori_v5_checkpoint: str = ""
    # トレイが起動する読み上げ daemon。"v3" (本体の環境) / "v5" (.venv-v5 の環境)。
    daemon_engine: str = "v3"
    # 軽量モード: ON で int4 軽量モデル(約1.5GB)を優先し、UIエンジンをアイドル時に
    # 自動解放する。OFF で通常 bf16 モデル(約1.8GB)・常駐。
    lightweight_mode: bool = False
    # 軽量モード時のUIアイドル自動アンロード秒数 (0で無効)。最後の生成からこの秒数
    # 無操作でUIエンジンを退避し、次の生成で自動再ロードする。
    ui_idle_unload_sec: int = 180

    # LLM
    llm_provider: str = "claude"  # "claude" or "ollama"
    claude_model: str = "haiku"
    ollama_url: str = "http://localhost:11434"
    ollama_model: str = "qwen3.5:27b"

    # Instruct template (属性 > 感情 > 指示)
    instruct_template: str = (
        "【最重要】あなたは{attribute}な性格です。"
        "この性格を最も強く反映してください。"
        "感情は「{emotion}」。{instruction}"
    )

    # Paths
    voices_dir: str = str(BASE_DIR / "voices")
    output_dir: str = str(BASE_DIR / "output")
    presets_dir: str = str(BASE_DIR / "presets")

    # save 時に書き出さないフィールド (環境依存の絶対パス。BASE_DIR 基準で
    # 毎回再計算されるため保存不要。保存すると他環境で壊れる/配布で邪魔になる)
    _NO_SAVE = ("voices_dir", "output_dir", "presets_dir")

    def save(self):
        data = {k: v for k, v in asdict(self).items() if k not in self._NO_SAVE}
        CONFIG_PATH.write_text(
            json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    @classmethod
    def load(cls) -> "AppConfig":
        # settings.json が無ければ settings.default.json からコピーして作る。
        # (配布物は settings.default.json のみ。ユーザーの設定変更で書き換わる
        #  settings.json は git 管理外にしてある)
        if not CONFIG_PATH.exists():
            default_path = CONF_DIR / "settings.default.json"
            if default_path.exists():
                try:
                    CONFIG_PATH.write_text(
                        default_path.read_text(encoding="utf-8"), encoding="utf-8")
                except Exception:
                    pass
        if CONFIG_PATH.exists():
            data = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
            valid = {k: v for k, v in data.items() if k in cls.__dataclass_fields__}
            return cls(**valid)
        return cls()
