"""TTSエンジンのライフサイクル管理と全タブ共通の進捗モニター。

app.py から分離。アプリ全体で共有する状態の置き場:
  - cfg / vm          … 設定とボイスマネージャ (再代入されない。from-import可)
  - engine            … ロード済みエンジン (実行時に再代入される。必ず
                        `import engine_control as ec; ec.engine` で参照すること)
  - preload_status 等 … プリロード進捗 (同上。ec.preload_status で参照)
  - monitor           … ActivityMonitor (再代入されない。from-import可)
app.py / ui / voice / script_page がここに依存する (循環importを避けるための共有層)。
"""
import time
import threading
from pathlib import Path

from config import AppConfig, BASE_DIR
from voice.voice_manager import VoiceManager
from engine.remote_v5_engine import RemoteV5Engine

# ── Globals ──
cfg = AppConfig.load()
vm = VoiceManager(cfg.voices_dir)
engine: RemoteV5Engine | None = None
preload_status: str = "未ロード"

# トレイアプリ向け状態フラグ
is_generating: bool = False  # 生成中=True (トレイアイコンが走る)
engine_loaded_at: float = 0.0  # 最後にエンジンが使われた時刻 (アンロード判定用)


# トレイアイコンの状態書き出し先はプロジェクト直下の assets/ (tray.py が ROOT/assets を読む)。
# engine/ に移動後も engine/assets ではなくルートを指すよう BASE_DIR 基準にする。
_STATE_FILE = BASE_DIR / "assets" / "_state.txt"


def mark_generating(state: bool):
    """生成中フラグの更新 (トレイアプリ・自動アンロード判定用)."""
    global is_generating, engine_loaded_at
    is_generating = state
    # 開始/終了どちらも「最後の活動時刻」として記録 (アイドル自動アンロードの基準)。
    engine_loaded_at = time.time()
    # トレイアプリ向けに状態を書き出し
    try:
        _STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
        _STATE_FILE.write_text("run" if state else "walk", encoding="utf-8")
    except Exception:
        pass


def unload_engine_action():
    """エンジンを退避してVRAMを解放."""
    global engine
    if engine is None:
        return "既にアンロード済み"
    try:
        engine.unload()
    except Exception:
        pass
    engine = None
    try:
        import torch
        torch.cuda.empty_cache()
    except Exception:
        pass
    return "✅ モデルを退避しました (VRAM解放)"


# ── Voice Studio(app.py) の VRAM をファイルに書き出す ──────────
# 読み上げ設定ウィンドウ(別プロセス)は app.py の torch メモリを直接読めないため、
# app.py 自身が自プロセスの reserved を定期的にファイルへ書き出し、設定ウィンドウが
# それを読んで「Voice Studio が使っている VRAM」として表示する。
_STUDIO_VRAM_FILE = BASE_DIR / "assets" / "_studio_vram.txt"
_studio_vram_writer_started = False


def _write_studio_vram():
    try:
        import torch
        mb = 0
        if torch.cuda.is_available():
            mb = round(torch.cuda.memory_reserved() / (1024 * 1024))
        _STUDIO_VRAM_FILE.parent.mkdir(parents=True, exist_ok=True)
        _STUDIO_VRAM_FILE.write_text(str(mb), encoding="utf-8")
    except Exception:
        pass


def start_studio_vram_writer(interval: float = 3.0):
    """app.py の VRAM を定期的にファイルへ書き出す (設定ウィンドウ表示用)。
    多重起動はしない。アプリ起動時に1回だけ呼ぶ。"""
    global _studio_vram_writer_started
    if _studio_vram_writer_started:
        return
    _studio_vram_writer_started = True

    def _loop():
        while True:
            _write_studio_vram()
            time.sleep(interval)

    threading.Thread(target=_loop, daemon=True).start()


# ── Activity Monitor ──
class ActivityMonitor:
    """Global progress tracker visible across all tabs."""

    def __init__(self):
        self.task: str = ""
        self.progress: float = 0.0
        self.detail: str = ""
        self.start_time: float = 0.0
        self.is_active: bool = False
        self.log: list[str] = []

    def start(self, task: str):
        self.task = task
        self.progress = 0.0
        self.detail = ""
        self.start_time = time.time()
        self.is_active = True
        self._add_log(f"開始: {task}")

    def update(self, progress: float, detail: str = ""):
        self.progress = progress
        if detail:
            self.detail = detail

    def log_step(self, msg: str):
        self._add_log(msg)
        self.detail = msg

    def finish(self, msg: str = ""):
        elapsed = time.time() - self.start_time
        finish_msg = msg or f"{self.task} 完了"
        self._add_log(f"{finish_msg} ({elapsed:.1f}s)")
        self.is_active = False
        self.progress = 1.0
        self.detail = finish_msg

    def _add_log(self, msg: str):
        ts = time.strftime("%H:%M:%S")
        self.log.append(f"[{ts}] {msg}")
        if len(self.log) > 15:
            self.log = self.log[-15:]

    def line(self) -> str:
        """上の帯に出す 1 行。"""
        if not self.is_active:
            return "待機中" + (f"（前回: {self.detail}）" if self.detail else "")
        return f"{self.task} {int(self.progress * 100)}%・{time.time() - self.start_time:.0f} 秒" + (f"　{self.detail}" if self.detail else "")

    def render(self) -> str:
        lines = []
        if self.is_active:
            elapsed = time.time() - self.start_time
            bar_len = 20
            filled = int(bar_len * self.progress)
            bar = "█" * filled + "░" * (bar_len - filled)
            pct = int(self.progress * 100)
            lines.append(f"● {self.task}")
            lines.append(f"  {bar} {pct}%  ({elapsed:.0f}秒経過)")
            if self.detail:
                lines.append(f"  → {self.detail}")
        else:
            lines.append("待機中")

        if self.log:
            lines.append("")
            lines.append("─── ログ ───")
            for entry in self.log[-8:]:
                lines.append(entry)
        return "\n".join(lines)


monitor = ActivityMonitor()


def sample_audio_kw(eng, vc) -> dict:
    """generate_for_script_row の追加引数。デザイン声はカードの sample.wav を参照音声にして読む。"""
    return {"sample_audio": getattr(vc, "sample_audio_path", "") or ""}


def get_engine():
    """Voice Studio の生成エンジン。モデルは読み上げ daemon が持ち、生成は daemon の /synth に頼む。"""
    global engine, engine_loaded_at
    if engine is None:
        engine = RemoteV5Engine()
        engine_loaded_at = time.time()
    return engine


preload_start_time: float = 0.0
preload_done: bool = False


def _preload_worker():
    """Background thread: 読み上げ daemon が立つのを待つ。"""
    global preload_status, preload_start_time, preload_done
    try:
        preload_start_time = time.time()
        preload_status = "⏳ [0/5] エンジン初期化中..."
        eng = get_engine()

        def on_progress(msg):
            global preload_status
            elapsed = time.time() - preload_start_time
            preload_status = f"⏳ {msg} ({elapsed:.0f}秒経過)"

        # モデルは読み上げ daemon が持っている。立っているかだけ確かめる。
        # トレイは daemon とスタジオを同時に起動し、モデルの読み込みには数十秒かかるので少し待つ
        for _ in range(90):
            try:
                eng._load_model()
                break
            except Exception as e:
                on_progress(f"読み上げ daemon の起動を待っています... {e}")
                time.sleep(2)
        else:
            eng._load_model()
        preload_status = "✅ 準備完了 (Irodori-TTS v5 — 読み上げ daemon で生成)"
        preload_done = True
    except Exception as e:
        preload_status = f"❌ プリロードエラー: {e}"
        preload_done = True


def start_preload():
    """Start preloading in a background thread."""
    t = threading.Thread(target=_preload_worker, daemon=True)
    t.start()


def _wait_for_preload():
    """Block until background preload finishes (if running)."""
    while not preload_done and preload_start_time > 0:
        time.sleep(0.5)
