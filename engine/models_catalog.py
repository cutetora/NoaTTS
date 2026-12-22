"""TTSモデルのカタログ・状態照会・ダウンロード (モデル管理UIのバックエンド)。

UI (app.py の設定タブ) から呼ばれる。HuggingFace 依存のロジックはここに集約し、
失敗時は必ずフォールバック (固定リストのみ表示) して UI に例外を漏らさない。

扱うのは Irodori-TTS v5 のモデルだけ。モデルの出どころは2系統:
  - VERIFIED  : 動作確認済み (推奨)。コードに固定で定義。
  - HF 動的   : HuggingFace を検索して取得。「動作未確認・β」として区別。
"""
from dataclasses import dataclass


@dataclass
class ModelEntry:
    repo_id: str
    label: str          # 表示名
    verified: bool      # True=動作確認済み(推奨) / False=β(動作未確認)


# ── 動作確認済みモデル (推奨) ─────────────────────────────
def verified_entries() -> list[ModelEntry]:
    from engine.irodori_v5_engine import IrodoriV5Engine
    return [
        ModelEntry(IrodoriV5Engine.DEFAULT_CHECKPOINT, "Irodori v5 Small MF (速い・既定)", True),
        ModelEntry(IrodoriV5Engine.ORIGINAL_CHECKPOINT,
                   "Irodori v5 Small (元モデル・声の説明文も読める)", True),
    ]


# ── HuggingFace 動的取得 (β・動作未確認) ──────────────────
def fetch_hf_candidates(limit: int = 20) -> list[ModelEntry]:
    """HF を検索して v5 の候補を返す。動作確認済みと重複するものは除外。
    ネット不通/API失敗時は空リストを返す (UI は固定リストのみ表示)。"""
    try:
        from huggingface_hub import list_models
        verified_ids = {e.repo_id for e in verified_entries()}
        out: list[ModelEntry] = []
        for m in list_models(author="Aratako", search="Irodori-TTS-v5", limit=limit):
            if m.id in verified_ids:
                continue
            out.append(ModelEntry(m.id, m.id, False))
        return out
    except Exception:
        return []


# ── ローカル状態 / 更新判定 ────────────────────────────────
def _local_last_modified(repo_id: str):
    """ローカルキャッシュにある場合、その最終更新時刻(aware datetime)を返す。
    scan_cache_dir は float(UNIX秒)を返すので datetime(UTC)に統一する
    (remote の model_info.lastModified が aware datetime のため比較可能にする)。
    無ければ None。"""
    try:
        from datetime import datetime, timezone
        from huggingface_hub import scan_cache_dir
        for r in scan_cache_dir().repos:
            if r.repo_id == repo_id:
                revs = list(r.revisions)
                if revs:
                    ts = max(rev.last_modified for rev in revs)
                    return datetime.fromtimestamp(ts, tz=timezone.utc)
    except Exception:
        pass
    return None


def is_downloaded(repo_id: str) -> bool:
    return _local_last_modified(repo_id) is not None


def _remote_last_modified(repo_id: str):
    try:
        from huggingface_hub import model_info
        return model_info(repo_id).lastModified
    except Exception:
        return None


def update_state(repo_id: str) -> str:
    """更新状態を文字列で返す: 未DL / 最新 / 更新あり / 確認不可。
    ネットアクセスを伴う (model_info)。"""
    local = _local_last_modified(repo_id)
    if local is None:
        return "未DL"
    remote = _remote_last_modified(repo_id)
    if remote is None:
        return "最新?(確認不可)"
    try:
        return "更新あり" if remote > local else "最新"
    except TypeError:
        return "最新?(確認不可)"


# ── ダウンロード ──────────────────────────────────────────
def download_model(repo_id: str):
    """指定モデルを取得する。snapshot_download でリポジトリ一式を落とす。
    成功でローカルパス、失敗で例外。UI 側で try/except すること。"""
    from huggingface_hub import snapshot_download
    return snapshot_download(repo_id=repo_id)


# ── UI 表示用のまとめ ─────────────────────────────────────
def list_for_ui(include_hf: bool = False) -> list[ModelEntry]:
    """UI 表示用のモデル一覧。verified を先に、HF候補(β)を後ろに。"""
    entries = verified_entries()
    if include_hf:
        entries += fetch_hf_candidates()
    return entries


def to_table_rows(entries: list[ModelEntry], with_update: bool = False) -> list[list]:
    """gr.Dataframe 用の行データに変換。
    列: モデル / 種別 / 状態 / 更新。with_update=False なら更新列は '-'."""
    rows = []
    for e in entries:
        kind = "推奨" if e.verified else "β(未確認)"
        dl = "DL済み" if is_downloaded(e.repo_id) else "未DL"
        upd = update_state(e.repo_id) if with_update else "-"
        rows.append([e.label, kind, dl, upd])
    return rows
