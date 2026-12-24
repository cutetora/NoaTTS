"""「設定」タブの上の 3 段: グラボのメモリ・読み上げの調整・フォルダ。

値の持ち主は読み上げ daemon (HTTP で読み書きする) と conf/settings.json。この画面は値を持たず、開くたびに読み直す。
"""
import json
import os
import urllib.error
import urllib.request
from pathlib import Path

import gradio as gr

from config import AppConfig, open_folder as _open
import engine.engine_control as ec
from engine.engine_control import cfg, monitor
from script_page import listen
from ui.ui_voice_create.parts import note

DOWN = "読み上げソフトが動いていません。トレイの NoaTTS を起動してから、もう一度試してください"
OLD = "読み上げソフトが前の版のまま動いています。トレイの NoaTTS を閉じて起動し直すと、ここから外せるようになります"
BUSY = "いま読み上げか生成の最中なので、外せませんでした。終わってから、もう一度押してください"
NAMES = {"read": "読み上げ用モデル", "design": "ボイスデザイン用モデル", "whisper": "聞き取り用（Whisper）"}
# 読み上げの調整値: 名前 → (画面での呼び名, 単位, 上限, 刻み, 説明)。名前は daemon の POST 先と /health のキー
TUNING = {
    "gap": ("文と文の間", "秒", 2, 0.05, "文を 1 つずつ作って、順に読みます。そのつなぎ目に入れる無音です。"),
    "tailpad": ("読み終わりの余白", "秒", 2, 0.05, "最後の音が途中で切れる時に増やします。"),
    "pause": ("文の中の間の上限", "秒", 2, 0.05, "読点などで空いた間を、この長さまでに詰めます。0 で詰めません。"),
    "nosplit": ("この文字数までは、分けずに一息で読む", "字", 300, 5,
                "分けて読むと、つなぎ目に間が空きます。0 で、いつも句点で分けます。大きくするほど、グラボのメモリを多く使います。"),
    "firstcut": ("長い文の出だしを、読点で早めに切る", "字", 200, 5,
                 "読み始めを早くします。0 で切りません。出だしが短く切れると、読み間違いが出やすくなります。"),
}
# 読み方の選択肢: 名前 → つまみ 2 つの値。先頭は daemon/tuning.py の既定値と同じにしておく (テストで突き合わせている)
MODES = {"読み間違いを減らす": {"nosplit": 60, "firstcut": 0}, "メモリを節約": {"nosplit": 0, "firstcut": 30}}
FOLDERS = {"voices": ("声のカード", "voices_dir"), "output": ("書き出した音声", "output_dir"), "script": ("台本のデータ", "script_dir")}


def _daemon(path: str, body=None, timeout: float = 8.0):
    """読み上げ daemon に聞く。返り値: (HTTP の番号, JSON)。繋がらない時は (0, {})。"""
    port = os.environ.get("NOATTS_HTTP_PORT") or "7870"
    data = None if body is None else json.dumps(body).encode("utf-8")
    req = urllib.request.Request(f"http://127.0.0.1:{port}{path}", data=data, method="GET" if data is None else "POST",
                                 headers={} if data is None else {"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read().decode("utf-8"))
        except Exception:
            return e.code, {}
    except Exception:
        return 0, {}


def _gb(mb) -> str:
    return f"{(mb or 0) / 1024:.1f}"


def _loaded(health: dict) -> list:
    """いま載っているモデルの名前。前の版の daemon は loaded を返さず、読み上げ用をいつも持っている"""
    return list(health.get("loaded", ["read"])) + (["whisper"] if listen.loaded() else [])


def memory_state() -> str:
    """いま載っているモデルと、グラボのメモリの使われ方。"""
    _, h = _daemon("/health", timeout=3)
    if not h.get("ok"):
        return DOWN + ("" if not listen.loaded() else f"（{NAMES['whisper']}は載っています）")
    on = _loaded(h)
    lines = ["**いま載っているモデル**　" + " ／ ".join(f"{NAMES[k]}: {'**載っている**' if k in on else '載っていない'}" for k in NAMES)]
    _, v = _daemon("/vram")
    if v.get("total"):
        lines.append(f"**グラボのメモリ**　全体 {_gb(v['total'])} GB のうち {_gb(v['used'])} GB を使用中（空き {_gb(v['free'])} GB）。"
                     f"読み上げソフトの分は {_gb(v.get('noa'))} GB")
    return "\n\n".join(lines)


def free_memory(everything: bool):
    """モデルを外す。everything で読み上げ用も。返り値: (結果の文, 状態の文)"""
    if ec.is_generating or monitor.is_active:  # 合間に外れると、続きの 1 本が読み込み直しで遅くなる
        return BUSY, memory_state()
    before = _daemon("/vram")[1].get("free")
    done = ["whisper"] if listen.free() else []
    code, r = _daemon("/unload", {"all": bool(everything)}, timeout=30)
    if code == 200:
        done = list(r.get("unloaded") or []) + done
    after = _daemon("/vram")[1].get("free")
    msg = ("外しました: " + "・".join(NAMES[k] for k in done)) if done else ""
    if done and before and after:
        msg += f"。空きは {_gb(before)} → {_gb(after)} GB"
    if "read" in done:
        msg += "\n読み上げ用モデルは、次に読む・作る時に自動で読み込み直します（その 1 回だけ、少し待ちます）"
    if code != 200:
        msg = "\n".join(m for m in (msg, DOWN if code == 0 else BUSY if code == 409 else OLD) if m)
    elif not done:
        msg = "外すものがありませんでした（もう載っていません）"
    return msg, memory_state()


def set_idle(sec):
    """使わないモデルを自動で外すまでの秒数を保存する。"""
    try:
        sec = max(30, min(3600, int(float(sec))))
    except (TypeError, ValueError):
        return "秒数は 30〜3600 の数字で入れてください"
    # 起動時に読んだ cfg をそのまま保存しない。その後に daemon が書いた使用モデルを、古い値で上書きしてしまう
    fresh = AppConfig.load()
    fresh.ui_idle_unload_sec = cfg.ui_idle_unload_sec = sec
    fresh.save()
    return f"最後に使ってから {sec} 秒で外すようにしました"


def set_tuning(key: str, value):
    """読み上げの調整値を 1 つ変える (daemon が覚える)。返り値: 結果の文"""
    name, unit = TUNING[key][:2]
    code, r = _daemon(f"/{key}", {key: value})
    if code != 200 or key not in r:
        return DOWN if code == 0 else f"{name}を変えられませんでした。数字を確かめてください"
    return f"{name}を {r[key]:g} {unit}にしました。次の読み上げから効きます"


def _mode_of(health: dict):
    """いまの値に当たる読み方。つまみで別の値にしてある時は None (どちらも選ばれていない表示になる)"""
    return next((m for m, v in MODES.items() if all(health.get(k) == n for k, n in v.items())), None)


def set_mode(name: str):
    """読み方を選ぶ。返り値: (結果の文, 選ばれている読み方, nosplit, firstcut)。後ろの 3 つは、変えた後に読み直した値"""
    done = all(_daemon(f"/{key}", {key: value})[0] == 200 for key, value in MODES[name].items())
    _, h = _daemon("/health", timeout=3)
    if not h.get("ok"):
        return DOWN, None, gr.skip(), gr.skip()
    msg = f"「{name}」にしました。次の読み上げから効きます" if done else "読み方を変えられませんでした。もう一度押してください"
    return msg, _mode_of(h), h["nosplit"], h["firstcut"]


def set_split(key: str, value):
    """つまみで文の分け方を変える。返り値: (結果の文, 選ばれている読み方)"""
    msg = set_tuning(key, value)
    _, h = _daemon("/health", timeout=3)
    return msg, _mode_of(h) if h.get("ok") else gr.skip()


def set_cache(enabled: bool):
    code, r = _daemon("/cache", {"enabled": bool(enabled)})
    if code != 200:
        return DOWN
    return "同じ文は、前に作った音声を使い回します" if r.get("enabled") else "毎回、新しく作ります"


def clear_cache():
    """使い回し用にためた音声を消す。返り値: (結果の文, ボタンの文字)"""
    code, r = _daemon("/cache", {"action": "clear"}, timeout=60)
    if code != 200:
        return DOWN, gr.skip()
    return f"ためた音声を {r.get('cleared', 0)} 件消しました", _clear_label(0)


def _clear_label(n) -> str:
    return f"ためた音声を消す（{n} 件）"


def read_all():
    """タブを開いた時に、いまの値を画面に入れる。返り値は build の outputs の順 (状態・調整値 5 つ・使い回し・消すボタン・待ち秒数・読み方)"""
    _, h = _daemon("/health", timeout=3)
    _, c = _daemon("/cache", timeout=3) if h.get("ok") else (0, {})
    try:
        idle = int(AppConfig.load().ui_idle_unload_sec or 180)
    except Exception:
        idle = 180
    return (memory_state(), *[h[k] if k in h else gr.skip() for k in TUNING],
            bool(c["enabled"]) if "enabled" in c else gr.skip(), _clear_label(c["files"]) if "files" in c else gr.skip(), idle,
            _mode_of(h) if h.get("ok") else gr.skip())


def open_folder(key: str):
    path = Path(getattr(cfg, FOLDERS[key][1]))
    try:
        path.mkdir(parents=True, exist_ok=True)
        _open(str(path))
    except Exception as e:
        return f"フォルダを開けませんでした: {path}（詳しい原因: {type(e).__name__}）"
    return f"開きました: {path}"


# つまみの「元に戻す」ボタンは出さない。戻る先が画面を組んだ時の値 (0) で、もとの設定ではないため
PLAIN = {"buttons": []}


def _on_move(slider, fn, outs, name):
    # release だけにしない。矢印キーで動かした時に、画面の数字だけ変わって保存されない。
    # change は使わない。タブを開いて値を入れただけで保存が走り、pause.txt ができて声ごとの間の上限が効かなくなる
    gr.on([slider.input, slider.release], fn, inputs=[slider], outputs=outs, trigger_mode="always_last",
          show_progress="hidden", api_name=name)


def build():
    """3 段を組み立てる。返り値: タブを開いた時に呼ぶ (関数, outputs)"""
    gr.Markdown("### グラボのメモリ（VRAM）を空ける")
    gr.Markdown("読み上げ用のモデルは、すぐ読めるように、グラボのメモリに置いたままにしています。ゲームやほかの AI ソフトにメモリを回したい時は、"
                "ここで外せます。外したモデルは、次に使う時に自動で読み込み直します。", elem_classes="hint")
    state = gr.Markdown(elem_id="set-mem-state")
    with gr.Row():
        free_btn = gr.Button("ボイス作成・台本の分を外す", variant="primary", elem_id="set-mem-free")
        all_btn = gr.Button("読み上げ用も外す（全部）", elem_id="set-mem-all")
        again_btn = gr.Button("状態を更新", elem_id="set-mem-again")
    gr.Markdown("「ボイス作成・台本の分」は、ボイスデザイン用モデルと、聞き取りチェックの Whisper です。読み上げは、今までどおりすぐ読めます。",
                elem_classes="hint")
    mem_note = note(lines=1, max_lines=4, elem_id="set-mem-note")
    idle = gr.Slider(30, 1800, value=180, step=30, label="使わない時に、自動で外すまで（秒）", elem_id="set-mem-idle", **PLAIN,
                     info="ボイスデザイン用モデルと Whisper に効きます。読み上げ用モデルは、自動では外しません。")

    gr.Markdown("### 読み上げの調整")
    gr.Markdown("AI やほかのアプリから読ませる時の読み方です。「ボイス作成」と「台本」で作る音声には効きません。つまみを動かすと、次の読み上げから効きます。\n\n"
                "使うボイス・話速・自動読み上げ・ボイスの整理は、トレイの NoaTTS を右クリックして開く「読み上げ設定」にあります。", elem_classes="hint")
    mode = gr.Radio(list(MODES), label="読み方", elem_id="set-read-mode", elem_classes="seg",
                    info="「読み間違いを減らす」は、60 字までの文章を、分けずに一息で読みます。「え、本当か？」のような短い出だしが、崩れにくくなります。"
                         "「メモリを節約」は、文ごとに分けて読みます。読む間のグラボのメモリが約 0.7 GB 減ります（約 4.3 → 3.6 GB）が、短い出だしは崩れやすくなります。"
                         "漢字の読み間違いは、どちらでも直りません。下のつまみで別の値にすると、どちらの選択も外れます。")
    sliders = {}
    with gr.Row():
        for key in ("gap", "tailpad", "pause"):
            name, unit, top, step, info = TUNING[key]
            sliders[key] = gr.Slider(0, top, step=step, label=f"{name}（{unit}）", info=info, elem_id=f"set-read-{key}", **PLAIN)
    with gr.Row():
        for key in ("nosplit", "firstcut"):
            name, unit, top, step, info = TUNING[key]
            sliders[key] = gr.Slider(0, top, step=step, label=f"{name}（{unit}）", info=info, elem_id=f"set-read-{key}", **PLAIN)
    with gr.Row():
        cache = gr.Checkbox(label="同じ文は、前に作った音声を使い回す", elem_id="set-read-cache", scale=3,
                            info="同じ声・同じ文・同じ話し方なら、作り直さずにすぐ読みます。ためた音声は cache フォルダに残ります。")
        clear_btn = gr.Button(_clear_label(0), elem_id="set-read-clear", scale=1, min_width=200)
    read_note = note(lines=1, max_lines=3, elem_id="set-read-note")

    gr.Markdown("### フォルダを開く")
    with gr.Row():
        folder_btns = {key: gr.Button(f"{name}（{Path(getattr(cfg, attr)).name}）", elem_id=f"set-dir-{key}")
                       for key, (name, attr) in FOLDERS.items()}
    dir_note = note(lines=1, max_lines=2, elem_id="set-dir-note")

    free_btn.click(lambda: free_memory(False), outputs=[mem_note, state], api_name="free_memory")
    all_btn.click(lambda: free_memory(True), outputs=[mem_note, state], api_name="free_memory_all")
    again_btn.click(memory_state, outputs=[state], api_name="memory_state")
    _on_move(idle, set_idle, [mem_note], "set_idle")
    for key, s in sliders.items():
        if key in ("nosplit", "firstcut"):
            _on_move(s, lambda v, key=key: set_split(key, v), [read_note, mode], f"set_{key}")
        else:
            _on_move(s, lambda v, key=key: set_tuning(key, v), [read_note], f"set_{key}")
    # change にしない。つまみを動かして選択が外れた時にも走ってしまう
    mode.input(set_mode, inputs=[mode], outputs=[read_note, mode, sliders["nosplit"], sliders["firstcut"]], api_name="set_mode")
    cache.input(set_cache, inputs=[cache], outputs=[read_note], api_name="set_cache")
    clear_btn.click(clear_cache, outputs=[read_note, clear_btn], api_name="clear_cache")
    for key, b in folder_btns.items():
        b.click(lambda key=key: open_folder(key), outputs=[dir_note], api_name=f"open_{key}")
    return read_all, [state, *sliders.values(), cache, clear_btn, idle, mode]
