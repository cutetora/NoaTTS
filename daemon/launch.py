"""読み上げ daemon の起動コマンド。トレイと読み上げ設定の画面が同じ規則で v3 / v5 を選ぶ。"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DAEMON_SCRIPT = ROOT / "noa_tts_daemon.py"


def v5_python():
    """v5 daemon 用の Python (本体とは別環境)。無ければ None。"""
    for p in (ROOT / "python-v5" / "python.exe", ROOT / ".venv-v5" / "Scripts" / "python.exe"):
        if p.exists():
            return p
    return None


def selected_engine() -> str:
    """設定の読み上げエンジン ("v3" / "v5")。v5 を選んでいても環境が無ければ v3。"""
    try:
        from config import AppConfig
        eng = AppConfig.load().daemon_engine
    except Exception:
        eng = "v3"
    return "v5" if eng == "v5" and v5_python() else "v3"


def daemon_command(python_exe: str = sys.executable):
    """(起動コマンド, 環境変数) を返す。環境変数が None なら今の環境のまま (v3)。
    v5 は v3 と同じポート・pipe で立てる (投げる側は v3/v5 を意識しない)。同時には動かさない。"""
    if selected_engine() == "v5":
        return ([str(v5_python()), str(DAEMON_SCRIPT)],
                dict(os.environ, NOATTS_ENGINE="irodori_v5"))
    return [python_exe, str(DAEMON_SCRIPT)], None
