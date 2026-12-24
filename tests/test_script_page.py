"""台本ページの API を確かめる。GPU・daemon は要らない (エンジンとボイスカードを偽物に差し替える)。"""
import io
import json
import os
import re
import shutil
import sys
import tempfile
import urllib.error
from pathlib import Path
from unittest import mock

import numpy as np
import pandas as pd
import soundfile as sf
from starlette.applications import Starlette
from starlette.responses import PlainTextResponse
from starlette.routing import Route
from starlette.testclient import TestClient

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
import script_page  # noqa: E402
from engine.remote_v5_engine import DaemonUnavailable, RemoteV5Engine  # noqa: E402
from engine.say_error import UserError  # noqa: E402
from script_page import listen, server, synth  # noqa: E402
from voice import voice_trash  # noqa: E402
from voice.voice_manager import VoiceConfig, VoiceManager  # noqa: E402

res = []


def check(name, good, info=""):
    res.append((name, "PASS" if good else "FAIL", str(info)[-160:]))


class FakeEngine:
    down = False

    def __init__(self):
        self.calls = []

    def generate_for_script_row(self, **kw):
        if self.down:
            raise DaemonUnavailable("x")
        self.calls.append(kw)
        return np.sin(np.arange(24000) / 20).astype(np.float32) * 0.3, 24000


tmp = Path(tempfile.mkdtemp())
vm = VoiceManager(str(tmp / "voices"))
tone = np.sin(np.arange(24000) / 20).astype(np.float32)
vm.save_voice(VoiceConfig("soft", "clone", default_caption="優しい声で。"), ref_audio_data=tone)
vm.save_voice(VoiceConfig("made", "design", voice_description="低い声"), sample_audio=tone)
vm.save_voice(VoiceConfig("empty", "clone"))
shutil.copytree(vm.voices_dir / "made", vm.voices_dir / "made2")  # フォルダごとコピーしたカード (中の name は made のまま)
eng = FakeEngine()
for target, key, value in ((synth, "vm", vm), (synth, "TAKES", tmp / "data" / "takes"), (server, "STATE", tmp / "data" / "state.json"),
                           (synth, "get_engine", lambda: eng), (synth, "mark_generating", mock.Mock()), (server.cfg, "output_dir", str(tmp / "out"))):
    mock.patch.object(target, key, value).start()

# Gradio と同じく /{page} を何でも受ける所に足しても、台本ページが先に当たること
host = Starlette(routes=[Route("/{page}", lambda r: PlainTextResponse("gradio")), Route("/{page}/", lambda r: PlainTextResponse("gradio"))])
script_page.attach(host)
c = TestClient(host, base_url="http://127.0.0.1:7860")


def post(path, body, **kw):
    return c.post("/script/api/" + path, json=body, **kw)


def parse(name, raw):
    return c.post("/script/api/parse", content=raw, headers={"X-Name": name}).json()["rows"]


check("画面が出る (/script からも)", "台本 — NoaTTS" in c.get("/script").text)
check("ほかのページは Gradio のまま", c.get("/other").text == "gradio")
check("部品とノアの絵", all(c.get("/script/" + p).status_code == 200 for p in ("app.js", "sheet.js", "samples.js", "app.css", "look.css", "assets/noa_icon.png")))
check("フォルダの外は出さない", all(c.get("/script/" + p).status_code == 404 for p in (
    "..%2fserver.py", "%2e%2e/server.py", "assets/..%2f..%2fconf/settings.json", "take/..%2fstate.wav")))
check("ほかのサイトからは断る", post("state", {}, headers={"Origin": "http://evil.example"}).status_code == 403
      and c.get("/script/api/boot", headers={"Host": "evil.example:7860"}).status_code == 403)
check("拡張機能が Origin を書き換えても、自分のページなら動く", c.get("/script/app.css", headers={"Origin": "https://ext.example", "Sec-Fetch-Site": "same-origin"}).status_code == 200
      and post("state", {}, headers={"Origin": "https://ext.example", "Sec-Fetch-Site": "cross-site"}).status_code == 403)
check("見た目は最初は暗い", c.get("/script/api/look").json() == {"look": "a"})
post("look", {"look": "c"})
check("見た目を覚えて、台本ページにも渡す", c.get("/script/api/look").json()["look"] == "c" == c.get("/script/api/boot").json()["look"])
post("look", {"look": "<x>"})
check("知らない見た目は暗いにする", c.get("/script/api/look").json()["look"] == "a")
from ui import look as studio_look, mascot  # noqa: E402
check("Voice Studio の色が look.css から入る", studio_look.head().count("--bg:#") == 2 and "&lt;b&gt;" in studio_look.status_line("✅ 準備完了", "<b>", 0.5))
zooms = re.findall(r"--z:([\d.]+);--zi:([\d.]+)", studio_look.head())
check("広い画面の拡大率と、一覧や表を等倍に戻す率がそろっている", len(zooms) == 3 and all(abs(float(z) * float(zi) - 1) < 1e-5 for z, zi in zooms))
check("広い画面で、文字だけを別に大きくしていない (拡大と掛け算になる)", not re.search(r"--text-(xs|sm|md|lg|xl|xxl):", studio_look.head() + mascot._APP_CSS + mascot._mascot_head_html()))

boot = c.get("/script/api/boot").json()
check("声の一覧", [(v["name"], v["usable"]) for v in boot["voices"]] == [("empty", False), ("made", True), ("made2", True), ("soft", True)] and boot["state"] is None, boot["voices"])

line = {"voice": "soft", "text": "こんにちは。", "style": "囁く声で。"}
r = post("synth", line).json()
k = eng.calls[-1]
check("カードの既定 → 行の指示", k["clone_caption"] == "優しい声で。囁く声で" and k["ref_audio"].endswith("ref_audio.wav") and k["seed"] == 42, k)
check("テイクが聞ける", c.get(f"/script/take/{r['id']}.wav").content[:4] == b"RIFF" and not r["cached"])
check("同じ条件は作り直さない", post("synth", line).json()["cached"] and len(eng.calls) == 1)
os.utime(vm.voices_dir / "soft" / "ref_audio.wav", (1, 1))
check("声を録り直したら作り直す", not post("synth", line).json()["cached"])
post("synth", {"voice": "made", "text": "やあ。"})
check("デザイン声は sample.wav を参照", eng.calls[-1].get("sample_audio", "").endswith("sample.wav") and "ref_audio" not in eng.calls[-1])
n = len(eng.calls)
r2 = post("synth", {"voice": "made", "parts": [{"text": "しーっ。", "style": "囁く"}, {"text": "うるさい！", "style": "怒鳴る"}]}).json()
check("途中で変わる行は分けて作ってつなぐ", [x["clone_caption"] for x in eng.calls[n:]] == ["囁く", "怒鳴る"] and r2["sec"] > 2.3, r2["sec"])
bad = [post("synth", o).status_code for o in ({"voice": "empty", "text": "あ"}, {"voice": "../soft", "text": "あ"}, {"voice": "soft", "text": "（笑）"})]
check("使えない頼みは断る", bad == [400] * 3, bad)
before = (vm.voices_dir / "made" / "config.json").read_text(encoding="utf-8")
post("synth", {"voice": "made2", "text": "やあ。"})
check("コピーしたカードも選べて、元のカードを書き換えない", "made2" in eng.calls[-1]["sample_audio"]
      and (vm.voices_dir / "made" / "config.json").read_text(encoding="utf-8") == before)
eng.down = True
r3 = post("synth", {"voice": "soft", "text": "別の文。"})
eng.down = False
check("daemon が無い時の知らせ (画面は「繋がりません」で見分ける)", r3.status_code == 400 and "繋がりません" in r3.json()["error"], r3.text)
check("トレイの印は必ず戻る", synth.mark_generating.call_args.args == (False,) and synth._running == 0)

with mock.patch.object(listen, "hear", lambda p: "明日は晴れです") as _:
    got = [post("check", {"take": r["id"], "texts": t}).json() for t in (["明日は、晴れです。"], ["今日は雨だった。"], ["漢字の違う読み", "あしたははれです"])]
check("聞き取りチェック: 合う / 違う / 読みのほうに合う", [g["ng"] for g in got] == ["", "違うかも", ""] and got[0]["heard"] == "明日は晴れです", got)
with mock.patch.object(listen, "hear", mock.Mock(side_effect=UserError("聞き取り用の Whisper を読み込めませんでした"))):
    e = post("check", {"take": r["id"], "texts": ["あ"]})
check("聞き取れない時は理由を返し、トレイの印も戻る", e.status_code == 400 and "Whisper" in e.json()["error"] and synth._running == 0, e.text)
check("無いテイクは断る", post("check", {"take": "0" * 16}).status_code == 404)
JUDGE = [("", "うん。", "無音かも"), ("やあやあやあ", "やあ。", "繰り返しかも"), ("ご視聴ありがとうございました", "うん。", "余計な声かも"), ("大変冷蔵庫の", "たいへん！ 冷蔵庫のケーキが、なくなってる！", "違うかも"),
         ("森の奥に誰も住んでいない小屋がありました", "もりのおくに、だれもすんでいないこやがありました。", ""), ("もうダメお腹痛い", "もうだめ、おなか痛い！", ""), ("え?", "えっ？", ""), ("あ", "……", "")]
bad = [(h, t, listen.differs(h, t)) for h, t, w in JUDGE if listen.differs(h, t) != w]
check("聞き取りの判定 (実際に Whisper が書いた文)", not bad, bad)

check("保存", post("state", {"title": "あ", "rev": 0}).json() == {"rev": 1} and post("state", {"title": "い", "rev": 1}).json() == {"rev": 2})
old = post("state", {"title": "古い窓", "rev": 1})
check("古い窓からの上書きは断る", old.status_code == 409 and c.get("/script/api/boot").json()["state"]["title"] == "い")

table = "ID,キャラ(性格),ファイル名,セリフ,セリフ仮名,感情,Qwen3TTSシステムプロンプト,おすすめ\r\n■ 一章,,,,,,,\r\n1,リコ,001,やあ,,喜,小声で,★\r\n2,,002,007,,,,\r\n"
rows = [parse("a.csv", table.encode(e)) for e in ("utf-8-sig", "cp932")]
check("CSV (UTF-8 / Shift_JIS)", rows[0] == rows[1] and [(x["char"], x["text"], x["star"]) for x in rows[0]] == [("リコ", "やあ", "★"), ("リコ", "007", "")], rows[0])
book = io.BytesIO()
pd.DataFrame([{"役": "リコ", "セリフ": "やあ"}]).to_excel(book, index=False)
check("Excel", parse("a.xlsx", book.getvalue())[0]["text"] == "やあ")
sample = Path(__file__).resolve().parents[1] / "sample_script.csv"
check("同梱の見本", len(parse("s.csv", sample.read_bytes())) > 0)

err = urllib.error.HTTPError("http://x", 500, "e", None, io.BytesIO(json.dumps({"error": "synthesis failed: style row 0: 274 tokens outside [1,256]; truncation is disabled"}).encode()))
with mock.patch("urllib.request.urlopen", side_effect=err):
    try:
        RemoteV5Engine()._synth("あ", style_caption="長い")
        msg = ""
    except UserError as e:
        msg = str(e)
check("長すぎる指示は日本語で伝える", "話し方の指示が長すぎます (274 トークン" in msg, msg)

src = (script_page.server.WEB / "samples.js").read_text(encoding="utf-8")
labels = {t["label"] for g in json.loads((script_page.server.WEB / "palette.json").read_text(encoding="utf-8")) for t in g["chips"]}
unknown = {w for body in re.findall(r"src: `(.*?)`", src, re.S) for w in re.findall(r"（(.*?)）", body)} - labels
root = script_page.server.WEB.parents[1]
bundled = set(re.findall(r"= \['(\w+)', /", src))
check("見本の声は全部同梱で、消せない", bundled and bundled <= voice_trash.BUNDLED_VOICES and all((root / "voices" / v / "config.default.json").is_file() and (root / "voices" / v / "sample.wav").is_file() for v in bundled), bundled)
check("人数ごとの見本は 1〜4 人で、話し方は全部ボタンにある", re.findall(r"n: (\d)", src) == list("1234") and not unknown, unknown)

e = post("export", {"title": "../灯台:夜", "files": [{"file": "a/b", "take": r["id"]}], "table": [["ID"], [1]]}).json()
check("書き出し先は output の中", Path(e["dir"]).parent == tmp / "out" and sf.info(str(Path(e["dir"]) / "ab.wav")).frames > 0 and (Path(e["dir"]) / "台本.csv").is_file(), e)
opened = []
with mock.patch.object(server, "open_folder", opened.append):
    o1 = post("open", {"title": "../灯台:夜"}).json()
    o2 = post("open", {"title": "まだ書き出していない台本"}).json()
    o3 = post("open", {"title": "..\\..\\Windows"}).json()
    o4 = post("open", {"title": "x"}, headers={"Origin": "http://evil.example", "Sec-Fetch-Site": "cross-site"})
check("書き出したフォルダを開く", o1["exported"] and opened[0] == Path(e["dir"]) and o1["dir"] == e["dir"], (o1, opened))
check("まだ書き出していない台本は、親の output を開く", not o2["exported"] and opened[1] == tmp / "out", (o2, opened))
check("開けるのは output とその中だけ", len(opened) == 3 and all(p == tmp / "out" or p.parent == tmp / "out" for p in opened) and not o3["exported"], opened)
check("よそのページからは開かせない", o4.status_code == 403, o4.status_code)

for row in res:
    print(*row, sep=" | ")
print("ALL PASS" if all(row[1] == "PASS" for row in res) else "SOME FAIL")
sys.exit(0 if all(row[1] == "PASS" for row in res) else 1)
