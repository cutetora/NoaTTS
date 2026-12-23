"""話し方のボタン (囁く・静かな怒り など) と、押すと入る「声の様子を書いた文」。

元は台本ページと同じ script_page/web/palette.json。score は 3 つの声で測った変化の大きさ、lv はその 3 段階。
台本ページ以外 (Voice Studio のボイス調整・読み上げ設定の窓) では、声が変わりにくい lv 1 は出さない。
"""
import json
from functools import lru_cache

from config import BASE_DIR

_PATH = BASE_DIR / "script_page" / "web" / "palette.json"


@lru_cache(maxsize=1)
def _all() -> list[dict]:
    return json.loads(_PATH.read_text(encoding="utf-8"))


def groups(min_lv: int = 2) -> list[dict]:
    """[{"name": 分類, "chips": [{"id", "label", "say", ...}]}]"""
    return [{**g, "chips": [c for c in g["chips"] if c["lv"] >= min_lv]} for g in _all()]


def say(chip_id: str) -> str:
    return next(c["say"] for g in _all() for c in g["chips"] if c["id"] == chip_id)


# 話し方の欄 (ただの文字列) から、入っているボタンを読み取って付け外しする。自分で書いた文は残す。
# 「囁く」と気持ちは別々の文で渡すと囁きが消えるので、台本ページ (app.js の sentence) と同じ形の 1 文にまとめる。
_JS = r"""
window.noaStyle = (() => {
  const CHIPS = __CHIPS__, MIX = /耳元で([^。]+?)囁くように、息だけのひそひそ声で話している。?/g;
  const core = c => c.say.replace(/。$/, '');
  function parse(text) {
    const on = new Set(); let rest = text || '';
    rest = rest.replace(MIX, (all, advs) => {
      const cs = advs.split('、').map(a => CHIPS.find(c => c.adv === a)); if (cs.some(c => !c)) return all;
      on.add('whisper'); cs.forEach(c => on.add(c.id)); return '';
    });
    for (const c of [...CHIPS].sort((a, b) => b.say.length - a.say.length)) {
      const s = core(c); if (!rest.includes(s)) continue;
      on.add(c.id); rest = rest.split(s + '。').join('').split(s).join('');
    }
    return { on, rest: rest.trim() };
  }
  function build({ on, rest }) {
    const cs = CHIPS.filter(c => on.has(c.id)), mix = on.has('whisper') ? cs.filter(c => c.adv) : [];
    const out = cs.filter(c => !mix.includes(c)).map(c => c.id === 'whisper' && mix.length
      ? `耳元で${mix.map(m => m.adv).join('、')}囁くように、息だけのひそひそ声で話している。` : core(c) + '。');
    return (rest && out.length && !/[。！？!?]$/.test(rest) ? rest + '。' : rest) + out.join('');
  }
  return {
    active: text => parse(text).on,
    toggle: (text, id) => { const p = parse(text); p.on.has(id) ? p.on.delete(id) : p.on.add(id); return build(p); },
    mark: text => { const on = parse(text).on; document.querySelectorAll('[id^="sty-"]').forEach(b => b.classList.toggle('sty-on', on.has(b.id.slice(4)))); },
  };
})();
"""


def js() -> str:
    """window.noaStyle を作る JS。toggle(欄の文, id) は付け外しした後の文を返し、mark(欄の文) は id が sty-<id> のボタンに印を付ける。"""
    chips = [{k: c[k] for k in ("id", "say", "adv") if k in c} for g in _all() for c in g["chips"]]
    return _JS.replace("__CHIPS__", json.dumps(chips, ensure_ascii=False))
