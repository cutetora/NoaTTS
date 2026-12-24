"""ノアの案内と Q&A が、いまの画面と合っているかのテスト。

画面の名前やボタンを変えて案内が古くなると、ここで落ちる。GPU もブラウザも使わない。
検索と「話し方」のボタンの JS は node で動かす (node が無い環境ではその部分だけスキップ)。
実行: python tests/test_noa_guide.py
"""
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_ROOT))

from engine import style_palette
from ui import mascot
from ui.noa_lines import FAQ, SCRIPT_PAGE, SCRIPTS

ng = 0


def ok(name, cond, info=""):
    global ng
    ng += not cond
    print("PASS" if cond else "FAIL", name, "" if cond else info)


UI = [_ROOT / "app.py", _ROOT / "tray.py", _ROOT / "tts_api_window.py", _ROOT / "engine/models_catalog.py", _ROOT / "engine/v5_setup.py", _ROOT / "engine/voice_check.py",
      *(p for p in (_ROOT / "ui").rglob("*.py") if p.name != "noa_lines.py"),
      *(p for p in (_ROOT / "script_page/web").iterdir() if p.suffix in (".html", ".js"))]
src = "\n".join(p.read_text(encoding="utf-8") for p in UI if p.exists())
FOLDERS = {"voices", "output", "logs", "conf"}   # 画面ではなくフォルダの名前

steps = [(f"{k}[{i}]", s) for k, v in {**SCRIPTS, "台本ページ": SCRIPT_PAGE}.items() for i, s in enumerate(v)]
texts = [(n, s["t"]) for n, s in steps] + [(f"FAQ「{x['q']}」", x["q"] + x["a"]) for x in FAQ]

# ── 1. 書いてあるものが実在するか ──
gone = [(n, w) for n, t in texts for w in re.findall(r"「([^」]+)」", re.sub(r"『[^』]*』", "", t)) if w not in src and w not in FOLDERS]
ok("「」の名前は全部、画面にある", not gone, gone)
ids = set(re.findall(r'elem_id="([^"]+)"', src))
ok("光らせる場所が全部ある", not (d := [(n, s["target"]) for n, s in steps if s.get("target") and s["target"] not in ids]), d)
tabs = set(re.findall(r'gr\.Tab(?:Item)?\(\s*"([^"]+)"', src))
want = {(n, t) for n, s in steps for k in ("click", "point") if s.get(k) for t in ([s[k]] if isinstance(s[k], str) else s[k])}
ok("開くタブが全部ある", not (d := [x for x in want if x[1] not in tabs]), (d, tabs))
ai = (_ROOT / "assets/ai_prompt.txt").read_text(encoding="utf-8").strip()
ok("AI に貼る文が、README 3 つと同じ", not (d := [n for n in ("README.md", "README.en.md", "README.zh.md") if ai not in (_ROOT / n).read_text(encoding="utf-8")]), d)
# ポートを変えて立てている時 (試しの読み上げ係に向けてテストを回す時) は、画面に出す文もそのポートになる
shown = ai.replace("127.0.0.1:7870", f"127.0.0.1:{os.environ.get('NOATTS_HTTP_PORT') or 7870}")
import tray  # noqa: E402
import tts_api_window  # noqa: E402
from html import unescape  # noqa: E402
got, notes = [], []
tray.copy_text, tray._notify = got.append, lambda msg, title: notes.append(title)
menu = next(i for i in tray.build_menu().items if "AI連携" in i.text)
menu.submenu.items[0](None)
ok("トレイから AI に貼る文をコピーできる", got == [shown] and notes == ["AI に貼る文をコピーしました"], notes)
opened = []
tray._spawn_tts_window = lambda *a: opened.append(a)
menu.submenu.items[1](None)
ok("トレイの「使い方を見る」は、窓の AI連携 を開く", opened == [("--ai",)], opened)
page = tts_api_window._render_html(True)
ok("読み上げ設定の窓にも同じ文がある", shown in unescape(page) and "FOCUS_AI=true" in page and "FOCUS_AI=true" not in tts_api_window._render_html())

from voice.random_desc import BOY, GIRL, PARTS, make  # noqa: E402
for who in (GIRL, BOY):
    made = {make(who) for _ in range(200)}
    ok(f"{who}の説明は、毎回ちがう", len(made) > 100 and not any("おまかせ" in d for d in made), len(made))
    ages = [a for w in PARTS if w != who for a in PARTS[w]["年ごろ"]]
    ok(f"{who}に、もう片方の年ごろが混ざらない", not (d := [m for m in made if any(f"感じの{a}、" in m for a in ages)]), d[:2])
ok("おまかせの少年は、高めにしない", not (d := [m for m in (make(BOY, age="少年") for _ in range(200)) if m.startswith("高め")]), d[:2])
ok("両方とも同じ順の欄", list(PARTS[GIRL]) == list(PARTS[BOY]))
d = make(GIRL, "低め", "甘い", "少女", None)
ok("選んだ所はそのまま使う", d.startswith("低めの声で甘い感じの少女、"), d)
one = ("低め", "甘い", "少女", "クールで淡々とした")
ok("全部選んでも止まらない", make(GIRL, *one, avoid=make(GIRL, *one)) == make(GIRL, *one))
faces = {p.stem[5:] for p in (_ROOT / "assets/noa").glob("face_*.png")}
ok("表情が全部ある", not (d := [n for n, s in steps + [(x["q"], x) for x in FAQ] if s.get("f", "normal") not in faces]), d)
js = mascot._mascot_js()
imgs = json.loads(re.search(r"const BUBBLE_IMGS = (\{.*?\});", js, re.S).group(1))
ok("説明の画像が全部入っている", not (d := [(n, s["img"]) for n, s in steps if s.get("img") and not imgs.get(s["img"])]), d)
modes = set(re.findall(r'data-mode="(\w+)"', js))
ok("案内のボタンと台本がそろっている", set(SCRIPTS) <= modes and modes <= set(SCRIPTS) | {"help"}, modes ^ set(SCRIPTS))
ok("Q&A から始める案内が全部ある", not (d := [x["q"] for x in FAQ if x.get("g") and x["g"] not in SCRIPTS]), d)
ok("Q&A の質問が重なっていない", len({x["q"] for x in FAQ}) == len(FAQ))
ok("いつでも出せる応援が 15 本以上ある", sum(not s.get("h") for s in SCRIPTS["cheer"]) >= 15)
web = "\n".join((_ROOT / "script_page/web" / f).read_text(encoding="utf-8") for f in ("index.html", "app.js", "sheet.js"))
has = lambda q: all(re.search(rf'id="{x[1:]}"' if x[0] == "#" else rf'class="[^"]*\b{x[1:]}\b', web) for x in re.findall(r"[#.][\w-]+", q))
ok("台本ページで光らせる場所が全部ある", not (d := [(n, q) for n, s in steps for q in s.get("sel", []) if not has(q)]), d)
page_js = mascot._mascot_js("script")
page_modes = set(re.findall(r'data-mode="(\w+)"', page_js))
ok("台本ページの案内のボタンと台本がそろっている", page_modes - {"help"} == set(json.loads(re.search(r"const SCRIPTS = (\{.*?\});\n", page_js).group(1))) - {"help"}, page_modes)
ok("台本ページには画像を埋め込まない", "base64" not in page_js and len(page_js) < 200_000, len(page_js))
ok("Voice Studio にも、台本ページと同じ顔がある", 'id="noa-home"' in src and 'elem_id="top-noa"' in src and 'id="noa-home"' in (_ROOT / "script_page/web/index.html").read_text(encoding="utf-8"))
ok("浮いた顔は、もう無い", "noa-reopen" not in js + page_js + mascot._mascot_head_html())
was = os.environ.get("NOATTS_HTTP_PORT")
os.environ["NOATTS_HTTP_PORT"] = "7999"
ok("ノアの声は、スタジオと同じポートの読み上げ係へ送る", all('"http://127.0.0.1:7999/say"' in mascot._mascot_js(p) for p in ("studio", "script")))
os.environ.pop("NOATTS_HTTP_PORT") if was is None else os.environ.update(NOATTS_HTTP_PORT=was)
ok("ポートを指定しなければ 7870 番", was is not None or '"http://127.0.0.1:7870/say"' in mascot._mascot_js())
ok("使えない話を案内しない", not (d := [n for n, t in texts if re.search(r"トレイアイコン設定|絵文字ボタン|v3で", t)]), d)

# ── 2. 検索・読み上げ・話し方のボタン (node) ──
if not shutil.which("node"):
    print("SKIP: node が無いので、検索と話し方のボタンは確かめていません")
else:
    ASK = {  # 入れる言葉 → 1 番目に出てほしい質問の一部
        "声が出ない": "声が出ない", "音が鳴らない": "声が出ない", "速さを変えたい": "話す速さ", "読み間違い": "読みを間違える",
        "漢字を間違える": "読みを間違える", "どこに保存": "どこに保存", "保存先": "どこに保存", "感情をつけたい": "感情を込める",
        "絵文字": "絵文字で感情", "声を消したい": "いらない声", "ボイスを削除": "いらない声", "間違えて消した": "元に戻したい",
        "アンインストール": "アンインストール", "アプリを削除": "アンインストール", "vram": "VRAMが足りない", "ＶＲＡＭ不足": "VRAMが足りない",
        "重い": "VRAMが足りない", "遅い": "生成が遅い", "mp3": "mp3で保存", "エクセル": "エクセルやCSV", "英語": "英語や中国語",
        "歌って": "歌わせる", "商用利用": "商用利用", "ささやき": "ささやき", "途中で話し方を変える": "途中で話し方",
        "似てない": "似ない", "シード": "シードって何", "声が毎回変わる": "声が変わる", "api": "ほかのアプリから", "起動しない": "起動しない",
        "更新したい": "新しいバージョン", "辞書": "読み辞書", "トレイがない": "トレイのアイコンが見つからない", "オフライン": "ネットがなくても",
        "ノアの声を変える": "ノアの声", "ノアを小さく": "ノアを小さく", "ゲームしながら": "ゲームや画像生成", "イントネーション": "イントネーション",
        "台本を貼り付け": "台本", "キャラごとに声": "台本", "ボイスデザイン": "お手本の音声がない", "笑い声": "笑い声",
        "サンプル台本": "見本の台本", "台本をクリア": "台本を全部消したい", "操作の取り消し": "まちがえた操作", "やり直したい": "まちがえた操作"}
    BYE = {"ノアを消す": 1, "お前を消す方法": 1, "ノア 削除": 1, "声を消したい": 0, "アプリを削除": 0, "NoaTTSを削除": 0, "noaの声を消したい": 0, "消す": 0}
    ask_js = (_ROOT / "ui/noa_search.js").read_text(encoding="utf-8") + "\nconst window = globalThis, document = {getElementById: () => null};\n" \
        + style_palette.js() + "\n" + re.search(r"const YOMI = .*?const spoken = .*?;\n", js, re.S).group(0) + f"""
const FAQ = {json.dumps(FAQ, ensure_ascii=False)};
const T = noaStyle.toggle, W = {json.dumps(style_palette.say("whisper"), ensure_ascii=False)};
console.log(JSON.stringify({{
  ask: {json.dumps(list(ASK), ensure_ascii=False)}.map(q => noaSearch(FAQ, q).map(x => x.q)),
  self: FAQ.map(x => [x.q, noaSearch(FAQ, x.q).map(h => h.q)]),
  none: noaSearch(FAQ, "あいうえお").length + noaSearch(FAQ, "zzz").length,
  bye: {json.dumps(list(BYE), ensure_ascii=False)}.map(noaGoodbye),
  spoken: [spoken("Q.声が出ない\\nA.まず見てください。\\nつぎ"), spoken("Q.速さは？\\nA.「使い方 ▾」です"), spoken("AとQの話\\nQ&A"), spoken("wavをnoaで。NoaTTS")],
  style: {{ add: T("", "whisper"), off: T(T("", "whisper"), "whisper"), own: T(T("自分で書いた文。", "whisper"), "whisper"),
    two: [...noaStyle.active(T(T("", "cry"), "slow"))], mix: T(T("", "whisper"), "cry"), mixOff: T(T(T("", "whisper"), "cry"), "cry") }}
}}));"""
    r = subprocess.run(["node", "-"], input=ask_js.encode("utf-8"), capture_output=True, timeout=60)
    if r.returncode:
        ok("JS が動く", False, r.stderr.decode("utf-8", "replace")[-800:])
    else:
        o = json.loads(r.stdout.decode("utf-8"))
        bad = [(q, h) for (q, w), h in zip(ASK.items(), o["ask"]) if not h or w not in h[0]]
        ok(f"{len(ASK)} 通りの聞き方で、1 番目に合った答えが出る", not bad, "\n  " + "\n  ".join(map(str, bad)))
        ok("質問文をそのまま入れると、その答えが 1 番目に出る", not (d := [(q, h) for q, h in o["self"] if not h or h[0] != q]), d)
        ok("関係のない言葉では出さない", o["none"] == 0, o["none"])
        ok("「ノアを消す」だけが隠しワード", [bool(x) for x in o["bye"]] == [bool(x) for x in BYE.values()], dict(zip(BYE, o["bye"])))
        ok("Q と A を読まない", o["spoken"][0] == "声が出ない。まず見てください。つぎ" and o["spoken"][1] == "速さは？「使い方 」です"
           and o["spoken"][2:] == ["AとQの話、Q&A", "ウェーブをノアで。NoaTTS"], o["spoken"])
        s = o["style"]
        ok("話し方のボタンは付け外しできる", s["add"] and s["off"] == "" and s["own"] == "自分で書いた文。" and sorted(s["two"]) == ["cry", "slow"], s)
        ok("囁くと気持ちは 1 文に混ざる", s["mix"].count("。") == 1 and "囁く" in s["mix"] and s["mixOff"] == s["add"], s)

print("ALL PASS" if not ng else f"{ng} 件 FAIL")
sys.exit(bool(ng))
