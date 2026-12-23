"""台本ページ (Voice Studio の /script/)。セリフを行ごとに作って、聞いて、直す画面。

server.py = 画面と API、synth.py = 1 行の生成、web/ = 画面 (部品を使わない素の JS)。
"""
from .server import attach  # noqa: F401
