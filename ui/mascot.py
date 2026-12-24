"""NoaTTS マスコット「ノア」表示モジュール。

app.py から分離。画面右上に固定表示するマスコット(表情差分+口パク+吹き出し)の
HTML/CSS/JS と、アプリ全体のコンテナCSS。ロジックは持たず、表示用の文字列を
組み立てて返すだけ。セリフと Q&A は noa_lines.py、ヘルプの検索は noa_search.js。app.py が _mascot_head_html()/_mascot_js()/_APP_CSS を使う。
"""
from pathlib import Path

from ui.noa_lines import FAQ, SCRIPT_PAGE, SCRIPTS


def _mascot_head_html() -> str:
    """右上固定のノアと LINE 風吹き出しの見た目。CSS だけを返す。画像とセリフは _mascot_js() が持つ。"""
    return f"""
<style>
#noa-fixed {{
  position: fixed; right: 12px; top: 64px; z-index: 2147483600;
  display: flex; flex-direction: row-reverse; align-items: flex-start;
  pointer-events: none; color-scheme: light;
}}
#noa-img {{
  width: 160px; height: auto; pointer-events: auto;
  filter: drop-shadow(0 4px 10px rgba(0,0,0,.35));
}}
@media (min-width: 3000px) {{ #noa-fixed {{ zoom: 1.35; }} }}
#noa-bubble {{
  pointer-events: auto; max-width: 270px; margin-right: 8px; margin-top: 12px;
  background: #fff; color: #222; border-radius: 16px; padding: 12px 14px;
  font-size: 13.5px; line-height: 1.6; box-shadow: 0 6px 20px rgba(0,0,0,.25);
  position: relative; border: 2px solid #7a5fd8;
}}
#noa-bubble::after {{
  content: ""; position: absolute; right: -10px; top: 26px;
  border: 8px solid transparent; border-left-color: #7a5fd8;
}}
#noa-step {{ font-size: 11px; color: #999; margin-bottom: 3px; }}
#noa-text {{ margin-bottom: 9px; min-height: 38px; white-space: pre-wrap; }}
#noa-menu {{ display: flex; gap: 5px; flex-wrap: wrap; margin-bottom: 7px; }}
#noa-menu button {{
  cursor: pointer; border: 1px solid #c9bdf0; border-radius: 999px;
  padding: 3px 10px; font-size: 11.5px; background: #f3effc; color: #5a4aa8;
}}
#noa-menu button.active {{ background: #7a5fd8; color: #fff; border-color: #7a5fd8; }}
#noa-usage-btn {{ cursor: pointer; border: 1px solid #c9bdf0; border-radius: 999px;
  padding: 3px 10px; font-size: 11.5px; background: #f3effc; color: #5a4aa8; }}
#noa-usage-btn.active {{ background: #7a5fd8; color: #fff; border-color: #7a5fd8; }}
#noa-submenu {{ display: flex; gap: 5px; flex-wrap: wrap; margin-bottom: 7px;
  padding: 5px; background: #f7f4fd; border-radius: 8px; }}
#noa-submenu button {{ cursor: pointer; border: 1px solid #c9bdf0; border-radius: 999px;
  padding: 3px 9px; font-size: 11px; background: #fff; color: #5a4aa8; }}
#noa-submenu button.active {{ background: #d8557a; color: #fff; border-color: #d8557a; }}
#noa-bubble-img {{ width: 100%; max-height: 320px; object-fit: contain;
  border-radius: 8px; margin-bottom: 8px; border: 1px solid #ddd; }}
/* トレイ方向(画面右下隅)を指す指差し */
#noa-tray-pointer {{ position: fixed; right: 6px; bottom: 6px; z-index: 2147483600;
  display: none; flex-direction: column; align-items: flex-end; pointer-events: none;
  animation: noaTrayBob 1s ease-in-out infinite; }}
#noa-tray-pointer .noa-tp-label {{ background: #d8557a; color: #fff; font-size: 13px;
  font-weight: 700; padding: 4px 10px; border-radius: 10px; margin-bottom: 2px;
  box-shadow: 0 2px 8px rgba(0,0,0,.3); white-space: nowrap; }}
#noa-tray-pointer img {{ width: 90px; transform: rotate(-135deg);
  filter: drop-shadow(0 2px 6px rgba(0,0,0,.4)); }}
@keyframes noaTrayBob {{
  0%,100% {{ transform: translate(0,0); }}
  50% {{ transform: translate(4px,4px); }}
}}
#noa-ctrl {{ display: flex; gap: 6px; }}
#noa-ctrl button {{
  cursor: pointer; border: none; border-radius: 8px; padding: 5px 14px;
  font-size: 12px; font-weight: 600; color: #fff;
}}
#noa-next {{ background: linear-gradient(135deg,#d8557a,#7a5fd8); }}
#noa-prev {{ background: #b0a0d8; }}
#noa-close {{ background: #999; }}
#noa-search {{ display: flex; gap: 5px; margin-bottom: 7px; }}
#noa-search-input {{ flex: 1; min-width: 0; background: #fff; color: #222; border: 1px solid #c9bdf0; border-radius: 8px;
  padding: 4px 8px; font-size: 12px; }}
#noa-search-btn {{ cursor: pointer; border: none; background: #7a5fd8; color: #fff;
  border-radius: 8px; padding: 4px 10px; }}
#noa-guide {{ cursor: pointer; border: 1px solid #7a5fd8; border-radius: 8px; margin-bottom: 9px;
  padding: 4px 12px; font-size: 12px; background: #fff; color: #5a4aa8; font-weight: 600; }}
/* 砂のように消える演出 */
@keyframes noaCrumble {{
  0%   {{ opacity: 1; transform: translateY(0) scale(1); filter: blur(0); }}
  100% {{ opacity: 0; transform: translateY(40px) scale(.9); filter: blur(8px); }}
}}
.noa-crumbling {{ animation: noaCrumble 2.5s ease-in forwards; }}
#noa-audio-ctrl {{ display: flex; align-items: center; gap: 8px; margin-top: 8px; }}
#noa-mute {{ cursor: pointer; border: none; background: #f3effc; border-radius: 8px;
  padding: 3px 8px; font-size: 15px; }}
#noa-mute.off {{ background: #e8e8e8; opacity: .6; }}
#noa-vol {{ flex: 1; accent-color: #7a5fd8; cursor: pointer; }}
/* 左側に立つ時 (台本ページで、説明する所が右にある時) */
#noa-fixed.left {{ right: auto; left: 12px; flex-direction: row; }}
#noa-fixed.left #noa-bubble {{ margin: 12px 0 0 8px; }}
#noa-fixed.left #noa-bubble::after {{ right: auto; left: -18px; border-left-color: transparent; border-right-color: #7a5fd8; }}
#noa-fixed.low {{ top: auto; bottom: 104px; align-items: flex-end; }}
#noa-fixed.low #noa-bubble::after {{ top: auto; bottom: 40px; }}
/* チュートリアルの注目マーカー。要素の上に position:fixed で重ねる
   (要素自体は触らないのでGradioのスタイルと干渉しない)。 */
#noa-marker {{ position: fixed; inset: 0; pointer-events: none; z-index: 99999;
  transition: opacity .2s; }}
/* OFFを阻止して泣いて訴えるノア */
#noa-beg {{ position: absolute; z-index: 2147483600; display: none;
  flex-direction: column; align-items: center; width: 200px; pointer-events: none; }}
#noa-beg img {{ width: 110px; height: auto;
  filter: drop-shadow(0 3px 8px rgba(0,0,0,.4)); animation: noaShake .4s infinite; }}
#noa-beg .noa-beg-bubble {{ background: #fff; color: #222; border: 2px solid #d8557a;
  border-radius: 12px; padding: 8px 11px; font-size: 12px; line-height: 1.5;
  box-shadow: 0 6px 18px rgba(0,0,0,.3); margin-top: 4px; }}
@keyframes noaShake {{
  0%,100% {{ transform: translateX(0); }}
  25% {{ transform: translateX(-3px); }} 75% {{ transform: translateX(3px); }}
}}
#noa-marker .noa-marker-ring {{
  position: fixed; border: 3px solid #ff3d7f; border-radius: 8px;
  box-shadow: 0 0 14px 3px rgba(255,61,127,.8), inset 0 0 10px rgba(255,61,127,.5);
  animation: noaRingPulse 1s ease-in-out infinite; box-sizing: border-box;
}}
#noa-marker .noa-marker-hand {{
  position: fixed; width: 70px; height: auto;
  animation: noaHand .8s ease-in-out infinite;
  filter: drop-shadow(0 2px 5px rgba(0,0,0,.4)); }}
@keyframes noaRingPulse {{
  0%,100% {{ box-shadow: 0 0 10px 2px rgba(255,61,127,.7), inset 0 0 8px rgba(255,61,127,.4); }}
  50%     {{ box-shadow: 0 0 22px 6px rgba(255,61,127,1), inset 0 0 14px rgba(255,61,127,.7); }}
}}
@keyframes noaHand {{
  0%,100% {{ transform: translateX(0); }}
  50%     {{ transform: translateX(-7px); }}
}}
</style>
"""


def _mascot_js(page: str = "studio") -> str:
    """ノアを動かす JS の関数。Voice Studio では gr.Blocks の js= に渡す
    (head/HTMLに<script>を埋めると Gradio6 がエスケープして実行されないため)。
    page="script" は台本ページ用で、script_page/server.py が noa.js として返す。"""
    import base64 as _b64
    import os as _os
    import json as _json
    from pathlib import Path as _P
    noa_dir = _P(__file__).parent.parent / "assets" / "noa"
    def _b64img(p):
        if page == "script":  # 台本ページは assets/ をそのまま読める
            return "assets/" + p.relative_to(noa_dir.parent).as_posix() if p.exists() else ""
        return ("data:image/png;base64," + _b64.b64encode(p.read_bytes()).decode("ascii")) if p.exists() else ""
    faces = {n: _b64img(noa_dir / f"face_{n}.png") for n in ["normal","nikkori","majime","komari","okori","naki","odoroki","tere","doya","jito","doya2"]}
    mouths = {n: _b64img(noa_dir / f"mouth_{n}.png") for n in ["A","I","U","E","O"]}
    fallback = _b64img(_P(__file__).parent.parent / "assets" / "mascot.png")
    point_img = _b64img(noa_dir / "point_here.png")
    # 吹き出しに出す説明画像。トレイの見本だけは、本物のアイコンの絵を使う
    scripts = SCRIPTS
    if page == "script":
        scripts = {"script": SCRIPT_PAGE, **{k: SCRIPTS[k] for k in ("settings", "help", "cheer")}}
    names = {x["img"] for lines in scripts.values() for x in lines if x.get("img")}
    tray = {"tray_active.png": "walk/frame_00.png", "tray_idle.png": "idle.png"}
    bubble_imgs = {n: _b64img(noa_dir.parent / tray[n] if n in tray else noa_dir / n) for n in names}
    bubble_imgs_js = _json.dumps(bubble_imgs, ensure_ascii=False)
    faces_js = _json.dumps(faces, ensure_ascii=False)
    mouths_js = _json.dumps(mouths, ensure_ascii=False)
    scripts_js = _json.dumps(scripts, ensure_ascii=False)
    faq_js = _json.dumps(FAQ, ensure_ascii=False)
    search_js = (_P(__file__).parent / "noa_search.js").read_text(encoding="utf-8")
    default_img = faces.get("normal") or fallback
    # 読み上げ係のポートは、スタジオの生成と同じ決め方にする。直書きだと、別ポートで立てた試しの画面のノアが、本番の読み上げを止めて喋る
    tts_port = int(_os.environ.get("NOATTS_HTTP_PORT") or 7870)
    usage = {"script": "台本ページ", "settings": "読み上げ設定"} if page == "script" else {
        "intro": "かんたん紹介", "voiceclone": "ボイスクローン", "voicedesign": "ボイスデザイン", "tuning": "声の調整",
        "script": "台本", "settings": "読み上げ設定", "ai": "AIに喋らせる"}
    usage_html = "".join(f'<button data-mode="{k}">{v}</button>' for k, v in usage.items())
    return f"""
(host) => {{
  const FACES = {faces_js};
  const MOUTHS = {mouths_js};
  const SCRIPTS = {scripts_js};
  const FAQ = {faq_js};
  const BUBBLE_IMGS = {bubble_imgs_js};
  const TRAY_POINT_IMG = "{point_img}";  // トレイ方向を指す指差し画像
  const DEFAULT_IMG = "{default_img}";
  const TTS_URL = "http://127.0.0.1:{tts_port}/say";
  // 台本ページの時だけ、ページの側から {{home, closed, onToggle, leave}} が渡ってくる
  const PAGE = host && host.home ? host : null, HOME_MODE = PAGE ? "script" : "intro";
  // 「閉じる」で引っこむ先の顔 {{home, closed, onToggle}}。台本ページは PAGE そのもの、Voice Studio は init() で上の帯の #noa-home から作る
  let HOME = PAGE;
  let mode = HOME_MODE, idx = 0, mouthTimer = null;
  {search_js}

  // head に書いた <div> はブラウザが無視するため、JSで body に挿入する。
  function injectMascot() {{
    if (document.getElementById("noa-fixed")) return;
    const wrap = document.createElement("div");
    wrap.innerHTML = `
      <div id="noa-fixed">
        <img id="noa-img" src="${{DEFAULT_IMG}}" alt="ノア">
        <div id="noa-bubble">
          <div id="noa-menu">
            <button id="noa-usage-btn">使い方 ▾</button>
            <button data-mode="help">ヘルプ</button>
            <button data-mode="cheer">応援</button>
          </div>
          <div id="noa-submenu" style="display:none;">
            {usage_html}
          </div>
          <div id="noa-search" style="display:none;">
            <input id="noa-search-input" type="text" placeholder="例: 声が出ない、速さを変えたい">
            <button id="noa-search-btn">🔍</button>
          </div>
          <div id="noa-step"></div>
          <img id="noa-bubble-img" style="display:none;">
          <div id="noa-text">…</div>
          <button id="noa-guide" style="display:none;">▶ 案内を見る</button>
          <div id="noa-ctrl">
            <button id="noa-prev">◀ 前へ</button>
            <button id="noa-next">次へ ▶</button>
            <button id="noa-close">閉じる</button>
          </div>
          <div id="noa-audio-ctrl">
            <button id="noa-mute" title="読み上げ ON/OFF">🔊</button>
            <input id="noa-vol" type="range" min="0" max="100" value="100" title="音量">
          </div>
        </div>
      </div>`;
    while (wrap.firstChild) document.body.appendChild(wrap.firstChild);
  }}

  // 画面を移っても、声の ON/OFF と音量を引き継ぐ
  const remember = (k, v) => {{ try {{ localStorage.setItem(k, v); }} catch (e) {{}} }};
  const recall = k => {{ try {{ return localStorage.getItem(k); }} catch (e) {{ return null; }} }};
  let noaMuted = recall("noaMuted") === "1";   // 読み上げ ON/OFF
  let noaVolume = +(recall("noaVolume") ?? 1);    // 音量 0.0〜1.0
  // 隠し演出(消す方法)を一度経たか。経るまでは設定でOFFにできない。
  let noaUnlocked = false;
  try {{ noaUnlocked = localStorage.getItem("noaUnlocked") === "1"; }} catch (e) {{}}
  const TTS_STOP = TTS_URL.replace(/\\/say$/, "/stop");  // 停止エンドポイント
  // 画面の文 → 声に出す文。「Q.」「A.」と飾りの記号は読まない。YOMI は、そのままだと読み間違える言葉
  const YOMI = [[/\\bwav\\b/gi, "ウェーブ"], [/\\bnoa\\b/g, "ノア"], [/\\bdemucs\\b/gi, "デミュックス"], [/\\bdaemon\\b/g, "デーモン"], [/\\bogg\\b/g, "オグ"]];
  const spoken = text => YOMI.reduce((t, [re, y]) => t.replace(re, y), text).replace(/([？！。?!]?)\\nA\\.\\s*/g, (m, end) => end || "。").replace(/^[QA]\\.\\s*/gm, "").replace(/([？！。?!])\\n/g, "$1").replace(/\\n/g, "、")
    .replace(/[▾▶◀★①-⑳]\\s*/g, "").replace(/⇔/g, "と");
  function speak(text) {{
    if (noaMuted) return;  // OFF時は読み上げない
    text = spoken(text);
    try {{
      // 今読んでいる読み上げを止めてから新しいのを送る(次の文に送ったら即切替)
      fetch(TTS_STOP, {{ method: "POST" }}).catch(() => {{}});
      fetch(TTS_URL, {{ method: "POST",
        headers: {{ "Content-Type": "application/json; charset=utf-8" }},
        body: JSON.stringify({{ text: text, volume: noaVolume }}) }}).catch(() => {{}});
    }} catch (e) {{}}
  }}

  // 口パク: 喋ってる風に A〜O をランダム切替。一定時間後に表情へ戻す。
  function lipSync(face, durationMs) {{
    const img = document.getElementById("noa-img");
    const keys = Object.keys(MOUTHS).filter(k => MOUTHS[k]);
    if (!keys.length || !img) return;
    let elapsed = 0;
    clearInterval(mouthTimer);
    mouthTimer = setInterval(() => {{
      const k = keys[Math.floor(Math.random() * keys.length)];
      img.src = MOUTHS[k];
      elapsed += 130;
      if (elapsed >= durationMs) {{
        clearInterval(mouthTimer);
        img.src = FACES[face] || MOUTHS["A"];
      }}
    }}, 130);
  }}

  function show(i) {{
    const list = linesOf(mode);
    const t = document.getElementById("noa-text");
    const s = document.getElementById("noa-step");
    const nextBtn = document.getElementById("noa-next");
    const img = document.getElementById("noa-img");
    if (!t || !list) return;
    const line = list[i];
    t.textContent = line.t;  // 表示は改行そのまま(white-space:pre-wrap)
    s.textContent = (i + 1) + " / " + list.length;
    // 表情を固定表示 (口パクはしない: 全体差し替えで揺れて見えるのを防ぐ)
    if (img && FACES[line.f]) img.src = FACES[line.f];
    // 説明画像(img指定があれば吹き出しに出す)
    const bimg = document.getElementById("noa-bubble-img");
    if (bimg) {{
      if (line.img && BUBBLE_IMGS[line.img]) {{
        bimg.src = BUBBLE_IMGS[line.img]; bimg.style.display = "block";
      }} else {{ bimg.style.display = "none"; }}
    }}
    // トレイ方向(画面右下隅)を指差す
    showTrayPointer(!!line.pointTray);
    showGuideBtn(line.g);
    speak(line.t);
    nextBtn.textContent = (i >= list.length - 1) ? "最初から ↺" : "次へ ▶";
    // チュートリアルの操作案内: 対象要素へスクロール+ハイライト、タブは開く
    highlightTarget(line.click, line.target, line.point, line.sel);
    if (!PAGE && mode === "script") try {{ sessionStorage.setItem("noaFollow", "1"); }} catch (e) {{}}
  }}

  // 応援は、毎回ちがうセリフから始まるように混ぜる。時間帯が決まっているもの (h) は、その時間だけ
  let cheerLines = null;
  function linesOf(m) {{
    if (m !== "cheer") return SCRIPTS[m];
    if (!cheerLines) {{
      const h = new Date().getHours(), now = x => !x.h || (x.h[0] < x.h[1] ? h >= x.h[0] && h < x.h[1] : h >= x.h[0] || h < x.h[1]);
      cheerLines = SCRIPTS.cheer.filter(now).map(x => [Math.random(), x]).sort((a, b) => a[0] - b[0]).map(x => x[1]);
    }}
    return cheerLines;
  }}
  // Q&A の答えから、くわしい案内へ進むボタン
  function showGuideBtn(guide) {{
    const b = document.getElementById("noa-guide");
    if (!b) return;
    b.style.display = guide ? "" : "none";
    const here = !guide || SCRIPTS[guide];
    b.textContent = here ? "▶ 案内を見る" : "▶ ボイス作成の画面で案内を見る";
    b.onclick = () => here ? setMode(guide) : PAGE.leave("../#noa=" + guide);
  }}

  // ハイライトは要素のクラスをいじらず、上に「マーカー(光るリング+指差し)」を
  // position:fixed で重ねる方式。Gradioのスタイルと干渉せず確実に見える。
  let _hlEl = null;       // 追従対象の要素
  let _hlMarker = null;   // マーカーDOM
  let _hlRaf = null;      // 追従更新ループ
  function clearHighlight() {{
    if (_hlRaf) {{ cancelAnimationFrame(_hlRaf); _hlRaf = null; }}
    if (_hlMarker) {{ _hlMarker.remove(); _hlMarker = null; }}
    _hlEl = null;
  }}
  function _ensureMarker() {{
    if (_hlMarker) return _hlMarker;
    const m = document.createElement("div");
    m.id = "noa-marker";
    m.innerHTML = '<div class="noa-marker-ring"></div><img class="noa-marker-hand" src="{point_img}">';
    document.body.appendChild(m);
    _hlMarker = m;
    return m;
  }}
  function _updateMarker() {{
    if (!_hlEl || !_hlMarker) return;
    const r = _hlEl.getBoundingClientRect();
    // 画面外なら隠す
    if (r.bottom < 0 || r.top > window.innerHeight) {{ _hlMarker.style.opacity = "0"; }}
    else {{ _hlMarker.style.opacity = "1"; }}
    // リングは要素より大きく囲む。縦は特に大きめ(文字を横切る線に見えない)
    const PADX = 8, PADY = 16;
    const ring = _hlMarker.querySelector(".noa-marker-ring");
    // 上の帯の顔のように画面の端にある物は、枠が切れないよう画面の内側で止める
    const left = Math.max(2, r.left - PADX), right = Math.min(window.innerWidth - 2, r.right + PADX);
    const top = Math.max(2, r.top - PADY), bottom = Math.min(window.innerHeight - 2, r.bottom + PADY);
    ring.style.left = left + "px";
    ring.style.top = top + "px";
    ring.style.width = Math.max(0, right - left) + "px";
    ring.style.height = Math.max(0, bottom - top) + "px";
    const hand = _hlMarker.querySelector(".noa-marker-hand");
    // 画像は左向きの指なので、要素の「右側」に置くと指先が要素を指す
    // 画面の右端にある時は、はみ出さない所まで寄せる (小さいボタンは指で隠れるので、枠だけにする)
    const x = r.right + PADX + 4, max = window.innerWidth - 74;
    hand.style.left = Math.min(x, max) + "px";
    hand.style.display = x > max && r.height < 80 ? "none" : "";
    hand.style.top = (r.top + r.height/2 - 35) + "px";
    _hlRaf = requestAnimationFrame(_updateMarker);
  }}
  // Gradioのタブを「ラベルテキスト」で探してクリックする。
  // Gradio6のタブは <button> 要素でラベル文字を持つ。elem_idはパネル(中身)に
  // 付くので、タブ切替ボタンはテキスト一致で探す必要がある。
  // ラベルテキストでタブボタンを探す。完全一致を最優先し、ハイライトが
  // 大きな親要素に付かないよう「テキストが一致する最小の button」を選ぶ。
  function findTabButton(label) {{
    let cands = [...document.querySelectorAll('.tab-nav button, [role="tab"], button')];
    // ノアのメニュー内ボタン(同名でも面積0でタブではない)は除外する
    cands = cands.filter(b => !b.closest('#noa-menu, #noa-submenu, #noa-fixed'));
    // 表示されている要素のみ(隠れた幅0/高さ0のダミーを除外)
    const visible = cands.filter(b => b.offsetWidth > 0 && b.offsetHeight > 0);
    // role="tab" を持つ要素を最優先する。Gradioのタブ切替の「本物」は role=tab で、
    // 同名でも role の無いダミー button が混ざるため、それを click しても切り替わらない。
    const isTab = b => b.getAttribute("role") === "tab"
                       || (b.closest && b.closest(".tab-nav, [role=tablist]"));
    const pick = (pool, pred) => {{
      let best = null;
      // 完全一致 → 前方一致 の順で、条件(pred)を満たす最小要素を選ぶ
      for (const phase of [
        b => (b.textContent || "").trim() === label,
        b => (b.textContent || "").trim().startsWith(label),
      ]) {{
        for (const b of pool) {{
          if (!pred(b) || !phase(b)) continue;
          if (!best || (b.offsetWidth * b.offsetHeight) < (best.offsetWidth * best.offsetHeight)) best = b;
        }}
        if (best) return best;
      }}
      return null;
    }};
    // まず role=tab/tablist の中から、無ければ全 visible から
    return pick(visible, isTab) || pick(visible, () => true);
  }}

  // 要素を画面の中央あたりにスクロールし、その上にマーカーを重ねて追従させる。
  function scrollAndHighlight(el) {{
    if (!el) return;
    const rect = el.getBoundingClientRect();
    const absTop = window.pageYOffset + rect.top;
    // 対象の中心が画面の中央に来るようにスクロール
    const target = absTop + rect.height / 2 - window.innerHeight / 2;
    window.scrollTo({{ top: Math.max(0, target), behavior: "smooth" }});
    _ensureMarker();
    _hlEl = el;
    if (_hlRaf) cancelAnimationFrame(_hlRaf);
    _updateMarker();  // 追従ループ開始
  }}

  // clickLabel = 開くタブ (入れ子なら外側から順に配列で) / pointLabel = 光らせるだけのタブ
  let _hlSeq = 0;
  async function highlightTarget(clickLabel, targetId, pointLabel, sels) {{
    const me = ++_hlSeq;
    clearHighlight();
    if (PAGE) {{
      // sels = 台本ページで光らせる要素。先に見つかった、見えているもの
      const el = (sels || []).map(q => [...document.querySelectorAll(q)].find(e => e.checkVisibility())).find(Boolean);
      if (el) {{ el.scrollIntoView({{ block: "nearest" }}); _ensureMarker(); _hlEl = el; _updateMarker(); }}
      standAside(el);
      return;
    }}
    if (pointLabel) {{ scrollAndHighlight(findTabButton(pointLabel)); return; }}
    let last = null;
    for (const label of [].concat(clickLabel || [])) {{
      const tab = findTabButton(label);
      if (!tab) continue;
      last = tab;
      if (tab.getAttribute("aria-selected") === "true") continue;
      try {{ tab.click(); }} catch (e) {{}}
      await new Promise(r => setTimeout(r, 450));  // タブの中身が出るのを待つ
      if (me !== _hlSeq) return;  // 待っている間に次のセリフへ進んだ
    }}
    scrollAndHighlight(targetId ? document.getElementById(targetId) : last && last.isConnected ? last : null);
  }}

  // 台本ページは画面が部品で埋まっているので、説明する所に重ならない隅へ立つ
  function standAside(el) {{
    const box = document.getElementById("noa-fixed"), t = el && el.getBoundingClientRect();
    let best = null;
    for (const c of ["", "left", "left low", "low"]) {{
      box.className = c;
      if (!t) return;
      const over = [...box.children].reduce((sum, k) => {{
        const b = k.getBoundingClientRect();
        return sum + Math.max(0, Math.min(b.right, t.right + 90) - Math.max(b.left, t.left - 8)) * Math.max(0, Math.min(b.bottom, t.bottom + 16) - Math.max(b.top, t.top - 16));
      }}, 0);
      if (!best || over < best[0]) best = [over, c];
      if (!over) return;
    }}
    box.className = best[1];
  }}

  function setMode(m) {{
    // 応援を押し直した時は、次のセリフへ
    idx = m === "cheer" && mode === "cheer" ? (idx + 1) % linesOf(m).length : 0;
    if (m === "cheer" && !idx) cheerLines = null;
    mode = m;
    // メニュー(ヘルプ/応援)とサブメニュー(使い方の案内)のactive管理
    document.querySelectorAll("#noa-menu button[data-mode], #noa-submenu button").forEach(b => {{
      b.classList.toggle("active", b.dataset.mode === m);
    }});
    // 「使い方」系のモードなら使い方ボタンをactiveに
    const usageBtn = document.getElementById("noa-usage-btn");
    if (usageBtn) usageBtn.classList.toggle("active", !["help", "cheer"].includes(m));
    // ヘルプモードのときだけ検索欄を出す
    const sb = document.getElementById("noa-search");
    if (sb) sb.style.display = (m === "help") ? "flex" : "none";
    show(idx);
  }}

  // 検索ワードを処理。隠しワードなら特別演出、それ以外はヘルプを返す。
  // 設定でノアをOFFにしようとした時、ボタンの近くに泣き顔を出して訴える
  // (未unlock時のみ)。一定時間で消える。
  let _begTimer = null;
  function begNotToDelete(cb) {{
    speak("ま、待ってくださいー！ 閉じるボタンを押せば、左上の顔に引っこみますから、消さないでくださいー…");
    let beg = document.getElementById("noa-beg");
    if (!beg) {{
      beg = document.createElement("div");
      beg.id = "noa-beg";
      beg.innerHTML = '<img src="' + (FACES["naki"] || "") + '">' +
        '<div class="noa-beg-bubble">待ってくださいー！ 「閉じる」ボタンを押せば、左上の顔に引っこみますから、消さないでくださいー…</div>';
      document.body.appendChild(beg);
    }}
    // チェックボックス付近に配置
    const rect = cb.getBoundingClientRect();
    beg.style.left = Math.max(8, rect.left - 30) + "px";
    beg.style.top = (rect.top + window.pageYOffset - 150) + "px";
    beg.style.display = "flex";
    if (_begTimer) clearTimeout(_begTimer);
    _begTimer = setTimeout(() => {{ if (beg) beg.style.display = "none"; }}, 7000);
  }}

  // 画面の右下隅(=システムトレイがある方向)に指差し画像を出す。
  // ブラウザ外のトレイ本体は触れないが、その方向を示して誘導する。
  function showTrayPointer(show) {{
    let tp = document.getElementById("noa-tray-pointer");
    if (!show) {{ if (tp) tp.style.display = "none"; return; }}
    if (!tp) {{
      tp = document.createElement("div");
      tp.id = "noa-tray-pointer";
      tp.innerHTML = '<div class="noa-tp-label">トレイはこの先ですよー！</div>' +
        '<img src="' + TRAY_POINT_IMG + '">';
      document.body.appendChild(tp);
    }}
    tp.style.display = "flex";
  }}

  function doSearch(q) {{
    const t = document.getElementById("noa-text");
    const img = document.getElementById("noa-img");
    const s = document.getElementById("noa-step");
    const query = (q || "").trim();
    // 前の案内の光る枠や画像を片づける
    highlightTarget(); showTrayPointer(false); showGuideBtn(null);
    const bimg = document.getElementById("noa-bubble-img");
    if (bimg) bimg.style.display = "none";
    // 隠しワード: ノアを消す系
    if (noaGoodbye(query)) {{
      if (s) s.textContent = "";
      // 読み上げ時間の目安(1文字 ~190ms + 余白)。読み終わる前に次へ行かないよう待つ。
      const speakMs = (txt) => txt.replace(/[、。…！？\\s]/g, "").length * 190 + 1200;
      // 1) 驚き
      if (img && FACES["odoroki"]) img.src = FACES["odoroki"];
      const line1 = "な、なんとっ！？ わたしを消す方法を調べてるんですか…！？";
      if (t) t.textContent = line1;
      speak(line1);
      // 2) 泣き → セリフ → 砂のように消える (1番目を読み終わってから)
      setTimeout(() => {{
        if (img && FACES["naki"]) img.src = FACES["naki"];
        const msg = "ふぐっ…わ、わたしがここで消えても、第二、第三のわたしが…。あ、復活させる場合は、" + (PAGE ? "左上のわたしの顔を押して" : "設定タブでノア表示をオンにして") + "くださいねー…";
        if (t) t.textContent = msg;
        speak(msg);
        // 3) 2番目を読み終わってから、砂のように消える
        setTimeout(() => {{
          const box = document.getElementById("noa-fixed");
          if (box) {{
            box.classList.add("noa-crumbling");
            setTimeout(() => {{
              box.style.display = "none";
              box.classList.remove("noa-crumbling");
              atHome(true);
              if (!PAGE) showHome(false);  // Voice Studio は顔も消す (戻すのは設定タブ)。台本ページは顔が残る
              // 以降は設定で普通にON/OFFできるよう unlock
              noaUnlocked = true;
              try {{ localStorage.setItem("noaUnlocked", "1"); }} catch (e) {{}}
              // 設定のチェックボックスもOFFに同期
              const cb = document.querySelector("#set-noa-visible input[type=checkbox]");
              if (cb && cb.checked) {{ cb.checked = false; }}
            }}, 2500);
          }}
        }}, speakMs(msg));
      }}, speakMs(line1));
      return;
    }}
    // 通常の検索: Q&Aデータベースからキーワードマッチして回答を出す。
    if (!query) {{ setMode("help"); return; }}
    _searchHits = noaSearch(FAQ, query);
    _searchIdx = 0;
    // 検索モードに入る(intro等の連続再生を止める)
    mode = "search"; idx = 0;
    document.getElementById("noa-next").textContent = "次へ ▶";
    if (_searchHits.length) {{ showHit(); return; }}
    if (s) s.textContent = "";
    if (img && FACES["komari"]) img.src = FACES["komari"];
    const msg = "うーん、『" + query + "』の答えは見つからなかったですー。" +
      "『声が出ない』『速さ』『読み間違い』みたいに、短い言葉で聞いてみてくださいっ。" +
      "「ヘルプ」を押すと、よくある質問を順番に見られますよー";
    if (t) t.textContent = msg;
    speak(msg);
  }}

  // 検索結果が複数あるとき、次へ/前へで送る
  let _searchHits = [], _searchIdx = 0;
  function showHit() {{
    const it = _searchHits[_searchIdx], text = "Q." + it.q + "\\nA." + it.a;
    const img = document.getElementById("noa-img");
    if (img) img.src = FACES[it.f || "nikkori"];
    document.getElementById("noa-text").textContent = text;
    document.getElementById("noa-step").textContent = _searchHits.length > 1
      ? "近い質問 " + (_searchIdx + 1) + " / " + _searchHits.length : "";
    showGuideBtn(it.g);
    speak(text);
  }}
  function searchStep(dir) {{
    if (!_searchHits.length) return;
    _searchIdx = (_searchIdx + dir + _searchHits.length) % _searchHits.length;
    showHit();
  }}

  // 「閉じる」で上の帯の顔 (HOME.home) に引っこむ。顔を押すと出てくる。Voice Studio も台本ページも同じ
  function atHome(home) {{
    HOME.home.classList.toggle("out", !home);
    HOME.home.title = home ? "ノアを呼ぶ" : "ノアは外に出ています (押すと戻る)";
    HOME.onToggle(home);
  }}
  // Voice Studio だけ: 設定の「ノアを表示する」を切った時は、顔ごと消す
  function showHome(on) {{ (HOME.home.closest("#top-noa") || HOME.home).style.display = on ? "" : "none"; }}
  function hush() {{
    clearHighlight(); showTrayPointer(false); _hlSeq++;
    fetch(TTS_STOP, {{ method: "POST" }}).catch(() => {{}});
  }}
  function slide(box, back) {{
    if (matchMedia("(prefers-reduced-motion: reduce)").matches) return Promise.resolve();
    const img = document.getElementById("noa-img"), a = img.getBoundingClientRect(), h = HOME.home.getBoundingClientRect();
    const small = {{ transform: `translate(${{h.left + h.width / 2 - a.left - a.width / 2}}px, ${{h.top + h.height / 2 - a.top - a.height / 2}}px) scale(${{h.width / a.width}})` }};
    const frames = [{{ transform: "none" }}, small], fade = [{{ opacity: 1 }}, {{ opacity: 0 }}], o = {{ duration: 320, easing: "ease-in-out", direction: back ? "normal" : "reverse" }};
    document.getElementById("noa-bubble").animate(fade, {{ ...o, duration: back ? 160 : 320 }});
    return img.animate(frames, o).finished;
  }}
  async function goHome() {{
    const box = document.getElementById("noa-fixed");
    hush();
    await slide(box, true);
    box.style.display = "none";
    atHome(true);
  }}
  function comeOut(m) {{
    const box = document.getElementById("noa-fixed");
    box.style.display = "flex"; box.classList.remove("noa-crumbling");
    atHome(false);
    setMode(m || HOME_MODE);
    slide(box, false);
  }}

  function init() {{
    if (!document.body) {{ setTimeout(init, 200); return; }}
    injectMascot();  // body にマスコットを挿入
    const box = document.getElementById("noa-fixed");
    const nextBtn = document.getElementById("noa-next");
    const closeBtn = document.getElementById("noa-close");
    if (!box || !nextBtn) {{ setTimeout(init, 500); return; }}
    if (box.dataset.inited) return;
    if (!HOME) {{
      // Voice Studio: 顔は上の帯 (ui/look.py の NOA_HOME)。閉じたかどうかは、ブラウザに覚える
      const home = document.getElementById("noa-home");
      if (!home) {{ setTimeout(init, 300); return; }}
      HOME = {{ home, closed: recall("noaHome") === "1", onToggle: v => remember("noaHome", v ? "1" : "0") }};
    }}
    box.dataset.inited = "1";

    // data-mode を持つボタン(ヘルプ/応援 + サブメニュー)
    document.querySelectorAll("#noa-menu button[data-mode], #noa-submenu button").forEach(b => {{
      b.onclick = () => setMode(b.dataset.mode);
    }});
    // 「使い方 ▾」でサブメニューを開閉
    const usageBtn = document.getElementById("noa-usage-btn");
    const submenu = document.getElementById("noa-submenu");
    if (usageBtn && submenu) usageBtn.onclick = () => {{
      submenu.style.display = (submenu.style.display === "none") ? "flex" : "none";
    }};
    const prevBtn = document.getElementById("noa-prev");
    nextBtn.onclick = () => {{
      if (mode === "search") {{ searchStep(1); return; }}  // 検索結果を次へ
      idx = (idx + 1) % linesOf(mode).length; show(idx);
    }};
    if (prevBtn) prevBtn.onclick = () => {{
      if (mode === "search") {{ searchStep(-1); return; }}  // 検索結果を前へ
      const n = linesOf(mode).length; idx = (idx - 1 + n) % n; show(idx);
    }};
    closeBtn.onclick = () => goHome();
    HOME.home.onclick = () => box.style.display === "none" ? comeOut() : goHome();
    // 読み上げ ON/OFF トグル
    const muteBtn = document.getElementById("noa-mute");
    const drawMute = () => {{ muteBtn.textContent = noaMuted ? "🔇" : "🔊"; muteBtn.classList.toggle("off", noaMuted); }};
    drawMute();
    if (muteBtn) muteBtn.onclick = () => {{
      noaMuted = !noaMuted;
      drawMute(); remember("noaMuted", noaMuted ? "1" : "0");
      // OFFにした瞬間、再生中の読み上げも止める(フラグだけでは鳴り続けるため)
      if (noaMuted) fetch(TTS_STOP, {{ method: "POST" }}).catch(() => {{}});
    }};
    // 音量スライダー
    const volSlider = document.getElementById("noa-vol");
    volSlider.value = noaVolume * 100;
    volSlider.oninput = () => {{ noaVolume = volSlider.value / 100; remember("noaVolume", noaVolume); }};
    // 検索ボタン / Enter
    const searchBtn = document.getElementById("noa-search-btn");
    const searchInput = document.getElementById("noa-search-input");
    if (searchBtn && searchInput) {{
      const run = () => doSearch(searchInput.value);
      searchBtn.onclick = run;
      searchInput.onkeydown = (e) => {{ if (e.key === "Enter" && !e.isComposing) run(); }};
    }}
    if (PAGE) {{
      // 押したボタンに焦点が残ると、台本ページのキー操作 (スペースで聞く など) が効かなくなる
      box.addEventListener("click", e => {{ const b = e.target.closest("button"); if (b && e.detail) b.blur(); }});
      // Voice Studio の「台本」の案内から来た時は、閉じてあっても出てくる
      let follow = null;
      try {{ follow = sessionStorage.getItem("noaFollow"); sessionStorage.removeItem("noaFollow"); }} catch (e) {{}}
      if (PAGE.closed && !follow) box.style.display = "none"; else comeOut();
      return;
    }}
    // 設定タブの「ノアを表示する」チェックボックスを監視。
    // 未unlock時のOFFは、クリックをcaptureで横取りして阻止(Gradioに届く前)。
    function watchVisibleToggle() {{
      const wrap = document.getElementById("set-noa-visible");
      const cb = wrap && wrap.querySelector('input[type=checkbox]');
      if (!cb) {{ setTimeout(watchVisibleToggle, 800); return; }}
      if (cb.dataset.noaWatched) return;
      cb.dataset.noaWatched = "1";
      const applyVisible = (visible) => {{
        showHome(visible);
        if (visible) comeOut();
        else {{ hush(); box.style.display = "none"; atHome(true); }}
      }};
      // change を監視。OFFにされた時、未unlockなら泣いて訴え + ONに戻す
      // (チェックは即戻すが、Gradio状態を壊さないよう change 後に setTimeout で戻す)
      cb.addEventListener("change", () => {{
        if (!cb.checked && !noaUnlocked) {{
          begNotToDelete(cb);
          // 表示は消さず、チェックを少し遅らせて戻す(Gradioの処理と競合させない)
          setTimeout(() => {{ cb.checked = true; }}, 30);
          return;
        }}
        applyVisible(cb.checked);
      }});
    }}
    watchVisibleToggle();
    // 台本ページから「ボイス作成の画面で案内を見る」で来た時は、閉じてあっても、その案内から始める
    const from = SCRIPTS[(location.hash.match(/^#noa=(\\w+)$/) || [])[1]] && location.hash.slice(5);
    if (from) history.replaceState(null, "", location.pathname + location.search);
    if (HOME.closed && !from) box.style.display = "none"; else comeOut(from);
  }}
  if (document.readyState === "loading")
    document.addEventListener("DOMContentLoaded", init);
  else init();
}}
"""


_APP_CSS = """
/* 本体を程よい最大幅で中央寄せ。フル幅の間延びを防ぐ。
   ノア(右上 position:fixed)と被らないよう右に少し余白を残す。 */
.gradio-container {
  width: 100% !important;
  max-width: max(1280px, 64vw) !important;
  margin-left: auto !important;
  margin-right: auto !important;
}
/* 話し方のボタン (保存した声を調整) */
.sty-box { gap: 6px !important; }
.sty-row { gap: 6px !important; flex-wrap: wrap !important; align-items: center !important; }
.sty-row > * { flex: 0 0 auto !important; min-width: 0 !important; width: auto !important; }
.sty-name { width: 5.5em !important; font-size: var(--text-sm); }
.sty-chip.sty-on { background: #7a5fd8 !important; color: #fff !important; }
"""

# css= に書くと @media の中が効かない (Gradio がセレクタを書き換える) ので、gr.HTML の <style> で入れる
_WIDE_CSS = """<style>
/* 広い画面では文字と余白も大きくする。zoom は使わない (Gradio のドロップダウンの位置がずれるため) */
@media (min-width: 2400px) { :root, .gradio-container {
  --text-xs: 11.5px !important; --text-sm: 14px !important; --text-md: 16px !important; --text-lg: 18px !important; --text-xl: 25px !important; --text-xxl: 30px !important;
  --spacing-lg: 10px !important; --spacing-xl: 12px !important; --input-padding: 12px !important;
} }
@media (min-width: 3000px) { :root, .gradio-container {
  --text-xs: 13px !important; --text-sm: 16px !important; --text-md: 19px !important; --text-lg: 21px !important; --text-xl: 29px !important; --text-xxl: 36px !important;
  --spacing-lg: 12px !important; --spacing-xl: 15px !important; --input-padding: 14px !important; --layout-gap: 22px !important;
} }
</style>"""
