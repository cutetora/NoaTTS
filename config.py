import json
import os
import subprocess
import sys
from dataclasses import dataclass, field, asdict
from pathlib import Path

BASE_DIR = Path(__file__).parent
# 設定・読み辞書は conf/ に集約 (フォルダ名は config.py との衝突を避け conf)
CONF_DIR = BASE_DIR / "conf"
CONFIG_PATH = CONF_DIR / "settings.json"


def open_folder(path) -> None:
    """フォルダを、OS のファイル画面 (Windows ならエクスプローラー) で開く。"""
    if hasattr(os, "startfile"):
        os.startfile(str(path))  # type: ignore[attr-defined]
    else:
        subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", str(path)])


@dataclass
class AppConfig:
    # TTS (Irodori-TTS v5)
    tts_device: str = "cuda:0"
    default_language: str = "Japanese"

    # 読み上げの使用モデル (空なら IrodoriV5Engine.DEFAULT_CHECKPOINT)。読み上げ設定の画面で選んだ HF repo_id
    irodori_v5_checkpoint: str = ""
    # ボイスデザイン用モデル (v5 の元モデル) を、最後に使ってからこの秒数で外す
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
    voices_dir: str = os.environ.get("NOATTS_VOICES_DIR") or str(BASE_DIR / "voices")
    output_dir: str = str(BASE_DIR / "output")
    script_dir: str = str(BASE_DIR / "script_data")  # 台本ページの台本とテイク

    # save 時に書き出さないフィールド (環境依存の絶対パス。BASE_DIR 基準で
    # 毎回再計算されるため保存不要。保存すると他環境で壊れる/配布で邪魔になる)
    _NO_SAVE = ("voices_dir", "output_dir", "script_dir")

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
