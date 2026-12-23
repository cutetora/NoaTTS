"""例外を、画面に出す日本語の文にする。元の例外はコンソールに残す。"""
import re
import traceback


class UserError(ValueError):
    """利用者にそのまま見せてよい文を持つ例外。"""


class VoiceNotFound(UserError, FileNotFoundError):
    """ボイスカードのフォルダが無い。FileNotFoundError として受ける所もそのまま動く。"""


def num(v, default: float) -> float:
    """数の欄の値。空欄 (None・"") や数でないものは default にする。"""
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


NAME_NG = '\\ / : * ? " < > |'


def checked_name(name, what: str) -> str:
    """フォルダ名・ファイル名に使う名前を確かめて、前後の空白を取って返す。"""
    name = (name or "").strip()
    if not name:
        raise UserError(f"{what}を入れてください")
    if any(c in name for c in '\\/:*?"<>|') or name.strip(".") == "" or name.endswith("."):
        raise UserError(f"{what}に使えない文字があります（{NAME_NG} と、最後の「.」）")
    if re.match(r"^(con|prn|aux|nul|com[1-9]|lpt[1-9])(\..*)?$", name, re.IGNORECASE):
        raise UserError(f"「{name}」は Windows が使う名前なので、別の{what}にしてください")
    return name


def say_error(e: BaseException) -> str:
    """画面に出す 1〜2 文を返す。UserError・自作の日本語の例外は文をそのまま使う。"""
    if isinstance(e, UserError):
        return str(e)
    traceback.print_exception(e)
    kind, msg = type(e).__name__, str(e)
    if isinstance(e, PermissionError):
        return "ファイルに書き込めません。Excel などで開いていたら、閉じてからもう一度押してください"
    if isinstance(e, FileNotFoundError):
        return "ファイルが見つかりません。移動したか、消された可能性があります"
    if kind == "EmptyDataError":
        return "ファイルの中身が空です"
    if kind == "ParserError":
        return "CSV の形が崩れていて読めません。Excel で開いて、CSV で保存し直してください"
    if kind == "BadZipFile" or "Excel file format" in msg or "xlrd" in msg:
        return "この Excel ファイルは開けません。Excel で開いて「.xlsx」で保存し直してください"
    if kind in ("LibsndfileError", "NoBackendError"):
        return "この音声ファイルは読めません。wav か mp3 に変換してから入れてください"
    if any("ぁ" <= c <= "ヿ" for c in msg):  # 文になっている日本語 (ひらがな・カタカナ入り)
        return msg
    return f"うまくいきませんでした。もう一度試してください（詳しい原因: {kind} {msg[:160]}）"
