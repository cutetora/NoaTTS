"""キャラ⇔ボイス割り当てプリセットの保存・読込。

app.py から分離。presets/<名前>.json に {"mapping": {キャラ名: ボイス名}} を永続化する。
presets_dir は呼び出しのたびに settings.json から解決する（プリセット操作は稀な
UIクリックなのでコストは無視できる。app.py の cfg インスタンスと二重管理にしない）。
"""
import json
from pathlib import Path

import gradio as gr

from config import AppConfig
from engine.say_error import UserError, checked_name, say_error


def _presets_dir() -> Path:
    return Path(AppConfig.load().presets_dir)


def save_preset(name, mapping_state):
    try:
        name = checked_name(name, "プリセット名")
        if not mapping_state:
            raise UserError("キャラとボイスの割り当てがまだありません。③で割り当ててから保存してください")
        preset_dir = _presets_dir()
        preset_dir.mkdir(parents=True, exist_ok=True)
        data = {"mapping": mapping_state or {}}
        (preset_dir / f"{name}.json").write_text(
            json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        return f"プリセット '{name}' を保存しました"
    except Exception as e:
        return f"保存できませんでした。{say_error(e)}"


def load_preset(name):
    """読めない時は、今の割り当てを変えない。"""
    if not name:
        return gr.update(), "プリセットを選択してください"
    try:
        path = _presets_dir() / f"{name}.json"
        if not path.is_file():
            raise UserError(f"プリセット「{name}」が見つかりません。消された可能性があります")
        data = json.loads(path.read_text(encoding="utf-8"))
        mapping = data.get("mapping", {})
        display = "\n".join([f"  {k} → {v}" for k, v in mapping.items()])
        return mapping, f"プリセット '{name}' を読み込みました\n{display}"
    except Exception as e:
        return gr.update(), f"読み込めませんでした。{say_error(e)}"


def list_presets():
    preset_dir = _presets_dir()
    if not preset_dir.exists():
        return []
    return [p.stem for p in sorted(preset_dir.glob("*.json"))]
