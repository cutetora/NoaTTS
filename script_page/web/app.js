// 台本ページ。状態 S を書き換える → 描き直す → 自動保存、の一方向だけ。見せ方は「台本」(このファイル) と「表」(sheet.js) の 2 つで、データは同じ。
import { createSheet } from './sheet.js';
import { SAMPLES, castOf } from './samples.js';
const $ = (q, r = document) => r.querySelector(q), $$ = (q, r = document) => [...r.querySelectorAll(q)];
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
const icon = (d, w = 14, x = '') => `<svg viewBox="0 0 16 16" width="${w}" height="${w}" aria-hidden="true"><path d="${d}" ${x}/></svg>`;
const LINE = 'fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"';
const I = {
  play: icon('M4 2.4v11.2L13.4 8z'), stop: icon('M4 4h8v8H4z'), flag: icon('M4 2h9l-2.2 3L13 8H5.4v6H4z', 15), star: icon('M8 1.5l2 4.2 4.5.6-3.3 3.1.9 4.6L8 11.7 3.9 14l.9-4.6L1.5 6.3 6 5.7z', 13),
  x: icon('M4.5 4.5l7 7m0-7l-7 7', 13, LINE), down: icon('M4 6.5l4 4 4-4', 13, LINE),
};
const COLORS = ['#7ac6e0', '#8fd0a0', '#f3b562', '#ea9cc4', '#b7a4f2', '#f0978b', '#6fd0c4', '#d3c58a'];
const NARR = 'ナレーション';
// 見た目 (a = 暗い / c = 明るい)。色は look.css、役の色だけは台本のデータにあるので、ここで読み替える
const TONES = { a: ['#74b3cb', '#8abb93', '#dba75f', '#d294b2', '#a39bd4', '#d48f82', '#70b8ad', '#bfb27e', '#b4b4b2'], c: ['#12688c', '#24704a', '#8d5208', '#a83a74', '#5c4cb5', '#a94335', '#0d7067', '#6a5d18', '#5d5873'] };
let look = 'a';
const tone = c => { const i = c === '#c9bfd6' ? 8 : COLORS.indexOf(c); return TONES[look]?.[i] ?? c; };

async function api(path, body, head) {
  const r = await fetch('.' + path, body === undefined ? {} : { method: 'POST', headers: head || { 'Content-Type': 'application/json' }, body: head ? body : JSON.stringify(body) })
    .catch(() => { throw new Error('Voice Studio に繋がりません。トレイの NoaTTS が動いているか見てね'); });
  const j = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(j.error || 'うまくいきませんでした。もう一度試してね');
  return j;
}

let S, VOICES = [], PAL = [], CHIP = {}, DAEMON = { ok: true };
let sel = new Set(), cur = null, anchor = null, target = 'line', filter = 'all', find = '', editing = null, sheet, blank = false, mark = null, wrote = '';   // blank = 表の、まだ無い行を選んでいる / mark = セリフの途中の、話し方を付ける所
const sheetOn = () => S.view === 'sheet';
const boot = await api('/api/boot');
VOICES = boot.voices; PAL = boot.palette;
for (const c of PAL) for (const t of c.chips) CHIP[t.id] = { ...t, cat: c.order };
S = Object.assign({ title: '新しい台本', lines: [], cast: [], takes: {}, recent: [], known: {}, auto: true, check: false, ms: 800, n: 1, view: 'script' }, boot.state);

/* ── 話し方 ── tag は ボタンの id か、自分で書いた言葉 ("c:" で始まる) */
const label = t => t.startsWith('c:') ? t.slice(2) : CHIP[t]?.label ?? t;
const rank = t => t.startsWith('c:') ? 9 : CHIP[t]?.cat ?? 8;
// 「囁く」と気持ちは別々の文で渡すと囁きが消えるので、その時だけ 1 文にまとめる (make_palette.py の ADV)
const sentence = tags => {
  const adv = tags.includes('whisper') ? tags.filter(t => CHIP[t]?.adv) : [], out = [];
  for (const t of tags) if (!adv.includes(t)) out.push(t === 'whisper' && adv.length ? `耳元で${adv.map(a => CHIP[a].adv).join('、')}囁くように、息だけのひそひそ声で話している` : t.startsWith('c:') ? t.slice(2) : CHIP[t]?.say ?? '');
  return out.filter(Boolean).map(s => s.replace(/。$/, '') + '。').join('');
};
const role = n => S.cast.find(r => r.name === n);
const roleOf = l => role(l.char) || { name: l.char, voice: '', style: [], color: '#c9bfd6' };
// 役の設定 + この行の設定。並びは決まった順にそろえる (付けた順で結果が変わらないように)
const byRank = (a, b) => rank(a) - rank(b) || (a < b ? -1 : 1);
const eff = (l, own = l.style) => [...new Set([...roleOf(l).style.filter(t => !l.off?.includes(t)), ...own])].sort(byRank);
const reading = l => (l.kana || l.text).trim();

/* ── セリフの途中で変える ── 文の中の（怒鳴る）から先は、その話し方になる。（戻す）で行の話し方に戻る。ほかの（…）は読まないだけ */
const PAREN = /[（(]([^（()）]*)[）)]/g, BACK = /^(戻す|戻る|元に戻す|普通|普通に|ここまで)$/, MANNER = /(ながら|ように|みたいに|っぽく|げに|そうに|声で|口調で|調子で|トーンで|感じで)$/;
const BREAK = /[、。，．,.！？!?…‥―─・♪\s]+/g, memo = new Map(), alike = (a, b) => JSON.stringify(a) === JSON.stringify(b);
// 話し方の配列 / 'back' / null = 話し方ではない。→ で始まる時は、知らない言葉でも書いたまま話し方にする
function cue(w) {
  w = w.trim(); if (memo.has(w)) return memo.get(w);
  const ps = words(w.replace(/^→/, '')), ok = p => { const c = chipOf(p); return p.length <= 20 && MANNER.test(p) || c && (c.label === p || c.kw?.includes(p) || p.length <= 10 && /[てでにとくりいうる声息]$/.test(p)); };
  const v = BACK.test(w) ? 'back' : !ps.length ? null : w[0] === '→' ? ps.map(p => named(p)?.id ?? 'c:' + p) : ps.every(ok) ? toTags(w) : null;
  memo.set(w, v); return v;
}
const marks = s => /[（(]/.test(s) ? [...s.matchAll(PAREN)].map(m => ({ at: m.index, end: m.index + m[0].length, raw: m[0], tags: cue(m[1]) })) : [];
const cues = s => marks(s).filter(m => m.tags), without = (s, ms) => ms.reduceRight((t, m) => t.slice(0, m.at) + t.slice(m.end), s);
const bare = s => without(s, cues(s)), spoken = s => without(s, marks(s)).trim();   // bare = 印だけ除いた文 / spoken = 声になる文
const cueText = ts => { if (ts === 'back') return '（戻す）'; const w = ts.map(t => label(t).replace(/[（()）]/g, '')).join('、'); return `（${alike(cue(w), ts) ? '' : '→'}${w}）`; };
const styleAt = (s, i) => { let t = null; for (const q of cues(s)) if (q.end <= i) t = q.tags === 'back' ? null : q.tags; return t; };   // i 文字目で効いている印。null = 行の話し方のまま
const touch = (s, i) => cues(s).find(q => q.at <= i && i <= q.end);
// 読みを書いた行は、印の場所を読みのほうへ写す。「。」や「、」の数で合わせるので、区切りに置いた印だけ写せる (無理なら null)
function carry(l) {
  const n = s => [...s.trim().matchAll(BREAK)].length, end = s => s.trim().replace(/[、。，．,.！？!?…‥―─・♪\s]+$/, ''), ends = [0, ...[...l.kana.matchAll(BREAK)].map(m => m.index + m[0].length)], to = [];
  if (n(end(bare(l.text))) !== n(end(l.kana))) return null;
  for (const q of cues(l.text)) { const b = bare(l.text.slice(0, q.at)), i = ends[n(b)]; if (i === undefined || b.trim() && end(b) === b.trim()) return null; to.push([i, q.raw]); }
  return to.reduceRight((s, [i, raw]) => s.slice(0, i) + raw + s.slice(i), l.kana);
}
// 読む順の [文, 話し方]。途中で変わらない行は 1 つだけ
function parts(l) {
  const whole = [{ text: reading(l), tags: eff(l) }]; if (!cues(l.text).length && !cues(l.kana).length) return whole;
  const s = !l.kana ? l.text : cues(l.kana).length ? l.kana : carry(l), out = []; if (!s) return whole; let at = 0, own = null, lead = '';
  for (const q of [...cues(s), { at: s.length }]) {
    const text = lead + s.slice(at, q.at).trim(), tags = eff(l, own ?? undefined), p = out.at(-1); lead = '';
    if (!/[\p{L}\p{N}]/u.test(spoken(text))) p ? p.text += text : lead = text;   // 「……」だけの切れ端は、隣に付ける
    else if (p && alike(p.tags, tags)) p.text += text; else out.push({ text, tags });
    at = q.end; own = q.tags === 'back' ? null : q.tags;
  }
  return out.length ? out : whole;
}
const sig = l => { const v = roleOf(l).voice, ps = parts(l); return JSON.stringify(ps.length > 1 ? [v, ps.map(p => [p.text, sentence(p.tags)])] : [v, ps[0].text, sentence(ps[0].tags)]); };
const takes = l => S.takes[l.id] || (S.takes[l.id] = []);
function takeOf(l) { const s = sig(l), t = takes(l).filter(x => x.sig === s); return t.find(x => x.id === l.pick) || t.at(-1) || null; }
const byId = id => S.lines.find(l => l.id === id);
const now = () => blank ? null : byId(cur) || S.lines[0];
const speakable = l => !!roleOf(l).voice && !!spoken(reading(l));
const todo = l => speakable(l) && !takeOf(l);
// 聞き取り。t.heard = 聞こえた言葉 (まだなら undefined) / t.ng = セリフと大きく違う時の短い言葉 / t.fine = 人が聞いて「これでいい」とした
const bad = t => t && !t.fine && t.ng || '', flagged = l => !!(l.flag || bad(takeOf(l)));
const waiting = l => todo(l) || S.check && speakable(l) && takeOf(l).heard === undefined;
const setFlag = (ls, v) => ls.forEach(l => { l.flag = v; const t = takeOf(l); if (!v && t?.ng) t.fine = true; });
const plain = s => s.replace(/[^\p{L}\p{N}]|ー/gu, '').replace(/[ァ-ヶ]/g, c => String.fromCharCode(c.charCodeAt() - 96));
const heardOf = t => t?.heard !== undefined && (bad(t) || S.check && plain(t.heard) !== plain(spoken(t.raw ?? t.text))) ? t.heard || '（何も聞こえない）' : '';

/* ── 元に戻す ── テイクは消さないので S.takes は対象外 */
const past = [], next = [];
const snap = () => JSON.stringify({ title: S.title, lines: S.lines, cast: S.cast });
function mut(fn, quiet) { const b = snap(); fn(); if (snap() !== b) { past.push(b); next.length = 0; if (past.length > 200) past.shift(); } if (!quiet) draw(); save(); }
function travel(from, to, msg) { const b = from.pop(); if (!b) return toast(from === past ? 'これより前には戻せないよ' : 'やり直せるものはないよ'); to.push(snap()); Object.assign(S, JSON.parse(b)); if (!sheetOn() && !byId(cur)) pickLine(S.lines[0]?.id); draw(); save(); toast(msg); }
const undo = () => travel(past, next, '元に戻した'), redo = () => travel(next, past, 'やり直した');
let saveT = 0, saving = Promise.resolve(), saved = true;
// 前の保存が終わってから次を送る。S.rev (保存の番号) が古いまま送ると、サーバーに断られるため
const flush = () => { if (saveT) { clearTimeout(saveT); saveT = 0; saving = saving.then(() => api('/api/state', S)).then(r => { S.rev = r.rev; saved = true; }, e => { saved = false; toast(e.message === 'Failed to fetch' ? '保存できませんでした。Voice Studio が止まっているかも' : e.message); }); } return saving; };
const save = () => { clearTimeout(saveT); saveT = setTimeout(flush, 400); };
const saveNow = async () => { settle(); save(); await flush(); if (saved) toast('保存した。ふだんは自動で保存しているよ'); };
addEventListener('beforeunload', e => { if (saveT) flush(); if (busy || jobs.length) e.preventDefault(); });

/* ── 作る ── 1 本ずつ順番に。daemon の側も 1 本ずつしか作れない */
const jobs = []; let busy = null, batch = null, ears = false;   // ears = 聞き取りの準備ができている
function make(l, { seed = -1, first = false, check = false } = {}) {
  const s = sig(l), has = seed < 0 && (jobs.find(j => j.sig === s && j.id === l.id && j.seed < 0) || (busy?.sig === s && busy.id === l.id && busy));
  if (has) { has.check ||= check; if (first && jobs.includes(has)) { jobs.splice(jobs.indexOf(has), 1); jobs.unshift(has); } return has.done; }
  const j = { id: l.id, sig: s, seed, check, voice: roleOf(l).voice, text: reading(l), tags: eff(l), parts: parts(l), more: { ...(l.kana && { raw: l.text }), ...(cues(l.text + l.kana).length && { steps: parts(l).map(p => p.tags) }) } };
  j.done = new Promise((ok, ng) => { j.ok = ok; j.ng = ng; }); j.done.catch(() => {});
  first ? jobs.unshift(j) : jobs.push(j); work(); return j.done;
}
const reroll = () => Math.floor(Math.random() * 2 ** 31);
async function record(j, seed) {
  const ps = j.parts.map(p => ({ text: p.text, style: sentence(p.tags) })), r = await api('/api/synth', { voice: j.voice, seed, ...(ps.length > 1 ? { parts: ps } : ps[0]) });
  if (!r.cached) S.ms = Math.round(S.ms * .8 + r.ms * .2);
  const l = byId(j.id), t = { id: r.id, sig: j.sig, sec: r.sec, peaks: r.peaks, warn: r.warn, seed: r.seed, voice: j.voice, text: j.text, tags: j.tags, ...j.more };
  if (l) { const a = takes(l), i = a.findIndex(x => x.id === t.id && x.sig === t.sig); if (i >= 0) { const { heard, ng, fine } = a.splice(i, 1)[0]; Object.assign(t, { heard, ng, fine }); } a.push(t); if (sig(l) === j.sig) { l.pick = t.id; l.flag = false; } }
  return t;
}
// 聞き取って、セリフと違えば seed を変えて 3 本目まで作り直す。前からある音声 (j.take) は選んだものかもしれないので、印を付けるだけ
async function verify(j, t) {
  const first = t, alive = () => { const l = byId(j.id); return l && sig(l) === j.sig && l; };
  for (let n = 1; alive(); n++) {
    j.checking = true; drawRow(j.id); drawDock();
    try { if (t.heard === undefined) Object.assign(t, await api('/api/check', { take: t.id, texts: [spoken(t.raw ?? t.text), spoken(t.text)] })); ears = true; }
    catch (e) { S.check = false; for (const k of jobs.splice(0)) if (!k.take) { k.check = false; jobs.push(k); } return toast(`聞き取りチェックを切った。${e.message}`); }
    if (!t.ng || j.take || !batch) return;
    if (n === 3) { const l = alive(); if (l) l.pick = first.id; return; }   // 3 本とも違うなら、ほかの行と同じ seed の 1 本目に戻す
    j.checking = false; drawRow(j.id); t = await record(j, reroll());
  }
}
async function work() {
  if (busy) return;
  while ((busy = jobs.shift())) {
    const j = busy; drawRow(j.id); drawDock();
    try {
      const t = j.take || await record(j, j.seed); DAEMON.ok = true; j.ok(t);   // 聞くのを待たせないよう、確かめる前に渡す
      if (j.check) await verify(j, t);
      if (batch) batch.done++;
    } catch (e) { j.ng(e); toast(e.message); if (/繋がりません/.test(e.message)) { DAEMON.ok = false; jobs.splice(0).forEach(k => k.ng(e)); batch = null; } }
    busy = null; drawRow(j.id); if (j.id === cur) drawSide(); drawTabs(); drawCast(); drawDock(); save();
  }
  if (!batch || jobs.length) return;
  const n = batch.check && S.check ? batch.ls.filter(l => bad(takeOf(l))).length : null; batch = null; drawDock();
  if (n !== null) toast(n ? `セリフと違うかもしれない行が ${n} 行。上の「直す」で見られるよ` : '聞き取った中に、セリフと大きく違う行はなかった');
}
const ready = l => { const t = takeOf(l); return t ? Promise.resolve(t) : make(l, { first: true }); };
function makeSome(ls) {
  ls = ls.filter(waiting); if (!ls.length || batch) return; batch = { all: ls.length, done: 0, ls, check: S.check };
  for (const l of ls) if (todo(l)) make(l, { check: S.check }); else jobs.push({ id: l.id, sig: sig(l), take: takeOf(l), check: true, ok() { }, ng() { } });
  work(); drawDock();
}
function makeAll() {
  if (batch) { jobs.length = 0; batch = null; return drawDock(); }
  const ls = scope().filter(waiting); if (!ls.length) return exportAll();
  makeSome(ls);
}
async function retake(n = 1) {
  const ls = picked().filter(speakable); if (!ls.length) return;
  let first; for (const l of ls) for (let i = 0; i < n; i++) { const p = make(l, { seed: reroll(), first: ls.length === 1 && n === 1 }); if (l.id === cur && !first) first = p; }
  try { await first; const l = now(); if (n === 1 && l && l.id === cur) play(l); } catch { }
}

/* ── 聞く ── */
const au = new Audio(), blobs = new Map(); let on = null, run = false, runT, seq = 0;
async function urlOf(id) { if (!blobs.has(id)) blobs.set(id, fetch(`./take/${id}.wav`).then(r => r.blob()).then(b => URL.createObjectURL(b))); return blobs.get(id); }
async function play(l, { at = 0, keep = false, take = null } = {}) {
  if (!keep) run = false;
  if (!roleOf(l).voice) { const r = roleOf(l), b = sheetOn() ? sheet.voiceBtn(l) : $$('.role').find(e => e.dataset.r === l.char)?.querySelector('.vbtn'); toast(`「${l.char}」の声を選んでね`); return b && voicePop(b, r); }
  clearTimeout(runT); const me = ++seq; stopAudio();
  try {
    const t = take || await ready(l); const u = await urlOf(t.id); if (me !== seq) return;
    au.src = u; on = { id: l.id, take: t.id, sec: t.sec }; if (at) au.currentTime = at * t.sec;
    await au.play(); drawRow(l.id); drawTakes(); drawDock(); requestAnimationFrame(tick);
    if (run) { let k = S.lines.indexOf(l); for (let i = 0; i < 2;) { const m = S.lines[++k]; if (!m) break; if (todo(m)) make(m); i++; } }
  } catch (e) { if (e.name !== 'AbortError') { run = false; drawDock(); } }
}
function stopAudio() { if (on) { const id = on.id; on = null; au.pause(); drawRow(id); drawTakes(); drawDock(); } }
const halt = () => { run = false; seq++; clearTimeout(runT); stopAudio(); drawDock(); };
const toggle = l => on?.id === l.id && !run ? halt() : play(l);
function runFrom(l) { run = true; sheetOn() ? sheet.show(l.id) : pickLine(l.id, { keep: true }); play(l, { keep: true }); drawDock(); }
function toggleRun() { if (run) return halt(); let l = now() || S.lines[0]; if (!l) return; if (l === S.lines.at(-1)) l = S.lines[0]; runFrom(l); }
au.onended = () => {
  const l = byId(on?.id); const was = run; stopAudio(); if (!was || !l) return; run = true;
  const next = S.lines.slice(S.lines.indexOf(l) + 1).find(speakable);
  if (!next) { run = false; const n = S.lines.filter(flagged).length; toast(n ? `最後まで聞いた。直す印は ${n} 行` : '最後まで聞いた'); return drawDock(); }
  drawDock(); runT = setTimeout(() => run && runFrom(next), 350);
};
function tick() { if (!on) return; const p = Math.min(1, au.currentTime / on.sec); const v = (p * 100).toFixed(1) + '%'; $$(`[data-w="${on.take}"]`).forEach(e => e.style.setProperty('--p', v)); drawStrip(p); requestAnimationFrame(tick); }

/* ── 選ぶ ── */
const match = l => (!find || (l.text + l.char).includes(find)) && ({ all: 1, todo: !takeOf(l), flag: flagged(l), star: l.star })[filter];
const visible = () => S.lines.filter(match);
const scope = () => filter === 'all' && !find ? S.lines : visible();
const picked = () => aim() === 'role' ? [now()] : S.lines.filter(l => sel.has(l.id));
function pickLine(id, { add, range, keep } = {}) {
  if (sheetOn() && id != null) return sheet.at(id);
  if (id == null) { cur = null; sel.clear(); return draw(); }
  const old = [cur, ...sel];
  if (range) { const v = visible(), a = Math.max(0, v.findIndex(l => l.id === (anchor ?? cur))), b = v.findIndex(l => l.id === id); sel = new Set(v.slice(Math.min(a, b), Math.max(a, b) + 1).map(l => l.id)); }
  else if (add) sel.has(id) && sel.size > 1 ? sel.delete(id) : sel.add(id);
  else sel = new Set([id]);
  cur = sel.has(id) ? id : [...sel][0]; target = 'line'; mark = null; if (!range) anchor = cur;
  for (const i of new Set([...old, ...sel])) drawRow(i);
  drawCast(); drawSide(); drawDock(); $(`.row[data-id="${cur}"]`)?.scrollIntoView({ block: 'nearest', behavior: keep ? 'smooth' : 'auto' });
}
// 表のほうで選んだマスを、こちらの「選んだ行」に写す
function select(id, ids, quiet) { if (!quiet || id !== cur) { target = 'line'; mark = null; } cur = id; anchor = id; blank = id == null && !!S.lines.length; sel = new Set(ids); if (!quiet) { drawCast(); drawSide(); drawDock(); } }
function step(d, range) { const v = visible(); const i = v.findIndex(l => l.id === cur), l = v[Math.max(0, Math.min(v.length - 1, i + d))]; if (l) pickLine(l.id, { range }); }

/* ── 付ける所 ── セリフを直している間のカーソル (か選んだ文字) を覚えておき、話し方のボタンをそこに効かせる */
const flat = s => s.replace(/\s*\n\s*/g, ' '), editor = () => editing != null ? $('.edit') : $('#cell.on[data-k=text]');
const here = () => { const l = now(), e = editor(); return mark && l?.id === mark.id && (e ? flat(e.value).trim() : l.text) === mark.text ? mark : null; };
const aim = () => target === 'here' && !here() ? 'line' : target;
function forget() { if (!mark) return; const { id } = mark, was = target; mark = null; if (was === 'here') { target = 'line'; drawSide(); drawRow(id); } }
document.addEventListener('selectionchange', () => {
  const t = document.activeElement, l = now(); if (!l || !t?.matches('.edit,#cell.on[data-k=text]')) return;
  const text = flat(t.value).trim(), at = n => Math.min(text.length, flat(t.value.slice(0, n)).trimStart().length), typed = t.value !== wrote; wrote = t.value;
  let i = at(t.selectionStart), j = at(t.selectionEnd); const one = i === j;
  for (const m of marks(text)) { if (m.at < i && i < m.end) i = one ? m.end : m.at; if (m.at < j && j < m.end) j = m.end; }   // （…）の中には割り込まない
  const a = spoken(text.slice(0, i)), b = spoken(text.slice(j));
  mark = (one ? touch(text, i) || a && b : spoken(text.slice(i, j)) && (a || b)) ? { id: l.id, text, i, j } : null;
  target = mark && !typed ? 'here' : 'line'; drawSide();   // 打っている途中は行全体のまま。カーソルを置き直した時だけ、そこに効かせる
});
// fn: 今の中身 → 新しい中身。空にすると印ごと消える
function setHere(l, fn) {
  const s = l.text, { i, j } = mark, q = i === j && touch(s, i), was = styleAt(s, j) ?? 'back', ts = fn(q ? q.tags : []), p = q || touch(s, i), head = s.slice(0, p ? p.at : i), mid = q ? '' : bare(s.slice(i, j)); let tail = s.slice(q ? q.end : j), n = 0;
  if (!q && i < j && spoken(tail) && cues(tail)[0]?.at !== 0) tail = cueText(was) + tail;
  if (q && !ts.length) { const r = cues(tail)[0]; if (r && alike(r.tags, styleAt(head, head.length) ?? 'back')) { tail = without(tail, [r]); n = r.at; } }   // 終わりの印も要らなくなる。次に付ける時のために、範囲だけ覚えておく
  const c = ts.length ? cueText(ts) : '', at = head.length + c.length; l.text = head + c + mid + tail; mark = { id: l.id, text: l.text, i: at, j: at + n };
}
function aimAt(k) {
  if (k === 'here' && !here()) { toast('変えたい所にカーソルを置くか、文字を選んでから、話し方を押してね'); return sheetOn() ? sheet.editText() : edit(now()); }
  target = k; drawSide(); if (mark) drawRow(cur);
}
// 画面の場所 → 元の文の何文字目か。印は、見えている字 (怒鳴る) と元の字 (（怒鳴る）) の長さが違う
function offsetAt(box, node, k) {
  if (!box?.contains(node)) return null; const len = e => e.nodeType === 3 ? e.length : +(e.dataset.n ?? e.textContent.length); let n = 0, c = 0;
  for (const e of box.childNodes) { if (node === box ? c++ === k : e.contains(node)) return n + (node === box ? 0 : e.dataset?.n ? k && len(e) : k); n += len(e); }
  return n;
}
function pointAt(box, x, y) { const p = document.caretPositionFromPoint?.(x, y), r = p ? null : document.caretRangeFromPoint?.(x, y); return p ? offsetAt(box, p.offsetNode, p.offset) : r ? offsetAt(box, r.startContainer, r.startOffset) : null; }
// 印を小さな札にしたセリフ。l を渡すと、付ける所の目印も出す
function inline(s, l, press) {
  const h = l && target === 'here' && l.id === cur ? here() : null, q = h && h.i === h.j && touch(s, h.i); if (!h && !/[（(]/.test(s)) return esc(s);
  const bars = !h || q ? [] : h.i < h.j ? [h.i, h.j] : [h.i]; let at = 0, out = '';
  const txt = (a, b) => { let r = '', p = a; while (bars.length && bars[0] >= p && bars[0] <= b) { const n = bars.shift(); r += esc(s.slice(p, n)) + '<i class="at"></i>'; p = n; } return r + esc(s.slice(p, b)); };
  for (const m of [...marks(s), { at: s.length }]) {
    out += txt(at, m.at); at = m.end; if (!m.raw) break; if (!m.tags) { out += `<i title="読まない">${esc(m.raw)}</i>`; continue; }
    const x = `class="cue${m.tags === 'back' ? ' back' : ''}${q?.at === m.at ? ' on' : ''}" data-n="${m.raw.length}"`, w = esc(m.tags === 'back' ? '戻す' : m.tags.map(label).join('・')), t = m.tags === 'back' ? 'ここから行の話し方に戻る' : 'ここから先の話し方';
    out += press ? `<button ${x} data-at="${m.at}" title="${t}。押すと外れる">${w}</button>` : `<span ${x} title="${t}">${w}</span>`;
  }
  return out;
}

/* ── 話し方を付け外しする ── */
let autoT;
// 数字キーの割り当てが動かないように、並べ替えない。9 個を超えたら一番長く使っていない場所に入れる
function keepRecent(t) {
  S.used ||= {}; S.used[t] = Date.now(); if (S.recent.includes(t)) return;
  if (S.recent.length < 9) return S.recent.push(t);
  S.recent[S.recent.reduce((a, x, i) => (S.used[x] || 0) < (S.used[S.recent[a]] || 0) ? i : a, 0)] = t;
}
function tag(t, force) {   // force: true = 必ず付ける / 'off' = 必ず外す
  t = t.trim(); if (!t || t === 'c:') return;
  mut(() => {
    const k = aim();
    if (k === 'here') setHere(now(), ts => ts === 'back' ? [t] : !ts.includes(t) ? [...ts, t].sort(byRank) : force === true ? ts : ts.filter(x => x !== t));
    else if (k === 'role') { const r = roleOf(now()); r.style = r.style.includes(t) ? r.style.filter(x => x !== t) : [...r.style, t]; }
    else {
      const ls = picked(), has = ls.every(l => eff(l).includes(t));
      for (const l of ls) {
        l.off ||= [];
        if (force === 'off' || has && !force) { l.style = l.style.filter(x => x !== t); if (roleOf(l).style.includes(t)) l.off.push(t); }
        else { l.off = l.off.filter(x => x !== t); if (!eff(l).includes(t)) l.style.push(t); }
      }
    }
    keepRecent(t);
  });
  hear();
}
// 付け外しが落ち着いたら、その行を作って鳴らす (v5 は 1 行 1 秒ほどなので、選びながら聞ける)
function hear() { clearTimeout(autoT); if (!S.auto || !DAEMON.ok) return; autoT = setTimeout(() => { const ls = picked().filter(speakable); ls.forEach(l => l.id !== cur && todo(l) && make(l)); const l = now(); if (l && speakable(l)) play(l); }, 420); }
function choose(l, t) {
  if (t.voice !== roleOf(l).voice) return play(l, { take: t });
  mut(() => { const rs = roleOf(l).style, raw = t.raw ?? t.text; l.style = t.tags.filter(x => !rs.includes(x)); l.off = rs.filter(x => !t.tags.includes(x)); if (bare(raw) === bare(l.text)) l.text = raw; if (reading(l) !== t.text) l.kana = t.text === l.text ? '' : t.text; l.pick = t.id; });
  play(l);
}

/* ── 描く ── */
let px = 19; const measurePx = () => { const r = $('.row'); if (r) px = +getComputedStyle(r).getPropertyValue('--px') || 19; };
function wave(t, w, h = 32) {
  const n = Math.max(8, Math.min(t.peaks.length, Math.round(w / 3.4))), k = t.peaks.length / n; let d = '';
  for (let i = 0; i < n; i++) { let m = 0; for (let j = Math.floor(i * k); j < Math.max(Math.floor((i + 1) * k), Math.floor(i * k) + 1); j++) m = Math.max(m, t.peaks[j] || 0); const a = Math.max(1, m / 99 * (h / 2 - 1)); d += `M${i * 10} ${(h / 2 - a).toFixed(1)}h6v${(2 * a).toFixed(1)}h-6z`; }
  const s = c => `<svg class="${c}" viewBox="0 0 ${n * 10} ${h}" preserveAspectRatio="none" aria-hidden="true"><path d="${d}"/></svg>`;
  return s('') + s('on');
}
const guess = l => Math.max(.8, spoken(reading(l)).length * .13 + .3);
function status(l) { const t = takeOf(l), b = busy?.id === l.id || jobs.some(j => j.id === l.id); return { t, busy: b, playing: on?.id === l.id, has: !!t, warn: !!(bad(t) || t?.warn), heard: heardOf(t), take: t?.id, text: b ? busy?.id === l.id && busy.checking ? '確かめ中' : '作成中' : t ? (bad(t) || t.warn || t.sec.toFixed(1) + '秒') : !roleOf(l).voice ? '声なし' : takes(l).length ? '変更あり' : '未作成' }; }
function rowHTML(l) {
  const r = roleOf(l), { t, busy: b, playing: pl, text: st, warn, heard } = status(l), old = !t && takes(l).at(-1), sec = t?.sec ?? old?.sec ?? guess(l);
  const tags = eff(l).map(x => l.style.includes(x) ? `<button class="tag" data-t="${esc(x)}" title="押すと外れる">${esc(label(x))}</button>` : `<span class="tag role-tag" title="役の設定">${esc(label(x))}</span>`).join('');
  const kana = l.kana ? `<i>（読み：${esc(l.kana)}）</i>` : '', said = heard ? `<div class="heard${bad(t) ? ' warn' : ''}" title="Whisper が聞き取った言葉">聞き取り：${esc(heard)}</div>` : '';
  return `<li class="row${l.id === cur ? ' cur' : ''}${pl ? ' playing' : ''}${t ? '' : ' todo'}" data-id="${l.id}" style="--c:${tone(r.color)};--sec:${sec}" role="option" aria-selected="${sel.has(l.id)}">
  <button class="mark" aria-pressed="${flagged(l)}" title="直す印 (F)" aria-label="直す印">${I.flag}</button><span class="no">${S.lines.indexOf(l) + 1}</span><button class="who" title="役を変える">${esc(l.char)}</button>
  <div class="say">${tags}${l.star ? `<span class="star" title="採用候補">${I.star}</span>` : ''}<span class="txt">${inline(l.text, l, true) || '<i>（空の行）</i>'}</span>${kana}${said}</div>
  <button class="play" aria-label="${pl ? '止める' : '聞く'}" title="${t ? '聞く' : '作って聞く'} (スペース)">${pl ? I.stop : I.play}</button>
  <div class="cell">${t || old || b ? `<div class="wave${t ? '' : old ? ' old' : ''}${b ? ' busy' : ''}" ${t ? `data-w="${t.id}"` : ''}>${t || old ? wave(t || old, sec * px) : ''}</div>` : ''}<span class="sec${t ? (warn ? ' warn' : '') : ' todo'}">${st}</span></div></li>`;
}
function drawRow(id) { if (wait()) return; if (sheetOn()) return sheet.drawRow(id); const e = $(`.row[data-id="${id}"]`), l = byId(id); if (e && l && editing !== id) e.outerHTML = rowHTML(l); }
const starter = () => `<p>「貼り付けて作る」に台本を貼るか、ファイルを開いてね。</p><p>はじめてなら、声の入った見本をどうぞ。</p><div class="starts">${SAMPLES.map((s, i) => `<button class="pill" data-sample="${i}"><b>${s.n} 人</b>${esc(s.name)}</button>`).join('')}</div>`;
function drawRows() {
  if (sheetOn()) { sheet.draw(); return sheet.resync(); }
  const v = visible();
  $('#rows').innerHTML = (v.map(rowHTML).join('') || `<li class="empty">${S.lines.length ? 'ここに当てはまる行はないよ。' : starter()}</li>`) + (filter === 'all' && !find ? '<li><button class="addrow">行を足す</button></li>' : '');
  measurePx();
}
function drawTabs() {
  if (wait()) return;
  const n = { all: S.lines.length, todo: S.lines.filter(l => !takeOf(l)).length, flag: S.lines.filter(flagged).length, star: S.lines.filter(l => l.star).length };
  $('#tabs').innerHTML = [['all', 'すべて'], ['todo', 'まだの行'], ['flag', '直す'], ['star', '採用候補']].map(([k, t]) => `<button role="tab" data-f="${k}" aria-selected="${filter === k}">${t}<b>${n[k]}</b></button>`).join('');
  const sec = S.lines.reduce((a, l) => a + (takeOf(l)?.sec || 0), 0);
  $('#count').textContent = `${S.lines.length} 行・${S.cast.length} 役・できた分 ${Math.floor(sec / 60) ? Math.floor(sec / 60) + ' 分 ' : ''}${Math.round(sec % 60)} 秒　自動で保存`;
  $('#undo').disabled = !past.length; $('#redo').disabled = !next.length; $('#clear').disabled = !S.lines.length && !S.cast.length;
}
function drawCast() {
  if (wait()) return;
  const c = now()?.char;
  $('#cast').innerHTML = S.cast.map(r => { const ls = S.lines.filter(l => l.char === r.name), ok = ls.filter(takeOf).length;
    return `<li class="role" data-r="${esc(r.name)}" style="--c:${tone(r.color)}" aria-current="${r.name === c}"><div class="n" title="ダブルクリックで名前を変える">${esc(r.name)}<span>${ok} / ${ls.length}</span></div>
    <div class="v"><button class="vbtn${r.voice ? '' : ' none'}" title="声を選ぶ">${esc(r.voice || '声を選ぶ')}${I.down}</button>${r.voice ? `<button class="ico" data-smp="${esc(r.voice)}" title="声の見本を聞く" aria-label="${esc(r.voice)} の見本を聞く">${I.play}</button>` : ''}</div>
    ${r.style.length ? `<div class="d">${r.style.map(t => `<button class="tag" data-t="${esc(t)}" title="押すと外れる">${esc(label(t))}</button>`).join('')}</div>` : ''}</li>`; }).join('');
}
function drawSide() {
  if (wait()) return;
  const l = now(), r = l && roleOf(l), many = l && sel.size > 1, k = aim(), h = l && !many && here(), q = h && h.i === h.j && touch(h.text, h.i), each = many && k !== 'role' ? S.lines.filter(x => sel.has(x.id)).map(x => eff(x)) : []; $('.side').inert = !l; $('.side').classList.toggle('off', !l);
  const all = !l ? [] : k === 'here' ? (q && q.tags !== 'back' ? q.tags : []) : k === 'role' ? r.style : each.length ? each[0].filter(t => each.every(x => x.includes(t))) : eff(l), some = [...new Set(each.flat())].filter(t => !all.includes(t)), e = [...all, ...some];   // some = 選んだ行の一部だけに付いている
  $('#target').innerHTML = !l ? '' : [['line', many ? `選んだ ${sel.size} 行` : 'この行'], !many && ['here', !h ? '途中から' : h.i < h.j ? '選んだ所' : 'ここから先', 'セリフの途中で話し方を変える'], ['role', `${l.char.length > 8 ? 'この役' : l.char}の全行`]].filter(Boolean).map(([v, t, n]) => `<button role="radio" data-k="${v}" aria-checked="${k === v}"${n ? ` title="${n}"` : ''}>${esc(t)}</button>`).join('');
  const f = document.activeElement?.id === 'free' ? $('#free').value : null;
  $('#now').innerHTML = e.map(t => `<button class="on1${some.includes(t) ? ' some' : ''}" data-t="${esc(t)}" title="${some.includes(t) ? '一部の行に付いている。' : ''}押すと外れる"><span>${esc(label(t))}</span>${I.x}</button>`).join('') + (k !== 'here' ? '' : q?.tags === 'back' ? `<button class="on1" data-back title="押すと外れる"><span>行の話し方に戻す</span>${I.x}</button>` : !q && h.i === h.j && styleAt(h.text, h.i) ? '<button class="on1 some" data-back>行の話し方に戻す</button>' : '') + `<input id="free" placeholder="${!l ? '行に書くと、ここで付けられる' : e.length ? '言葉で足す' : k === 'here' ? h.i < h.j ? '選んだ所の話し方を選ぶ' : 'ここから先の話し方を選ぶ' : '下から選ぶ、または言葉で書く'}" aria-label="話し方を言葉で足す" autocomplete="off">`;
  if (f !== null) { $('#free').value = f; $('#free').focus(); }
  const chip = (t, i) => { const c = CHIP[t]; return `<button class="chip l${c?.lv ?? 2}" data-t="${esc(t)}" aria-pressed="${all.includes(t) || some.includes(t) && 'mixed'}" title="${esc(c ? `v5 に渡す文: ${c.say}` : label(t))}">${i ? `<kbd>${i}</kbd>` : ''}${esc(label(t))}</button>`; };
  $('#recent').innerHTML = S.recent.length ? `<div class="cat"><h3>最近</h3><div>${S.recent.map((t, i) => chip(t, i + 1)).join('')}</div></div>` : '';
  $('#palette').innerHTML = PAL.map(c => `<div class="cat"><h3>${esc(c.name)}</h3><div>${c.chips.map(t => chip(t.id)).join('')}</div></div>`).join('');
  drawTakes();
  if (!$('#read').contains(document.activeElement)) $('#read').innerHTML = !l ? '' : `<label>読み<input data-k="kana" value="${esc(l.kana)}" placeholder="読み間違えた時だけ、かなで書く"></label><label>ファイル名<input data-k="file" value="${esc(l.file)}" placeholder="${esc(nameOf(l))}"></label>` + (l.kana && cues(l.text).length && !cues(l.kana).length && !carry(l) ? `<p class="note">途中の印を読みのどこに置くか決められない。読みにも ${esc(cues(l.text)[0].raw)} を書いてね。</p>` : '');
}
function drawTakes() {
  if (wait()) return;
  const l = now(); if (!l) return $('#takes').innerHTML = ''; const c = takeOf(l), a = [...takes(l)].reverse(), v = roleOf(l).voice;
  $('#takes').innerHTML = `<ul>${a.slice(0, 8).map(t => { const pl = on?.take === t.id && on.id === l.id; return `<li class="take" data-take="${t.id}" data-s="${esc(t.sig)}" aria-current="${t === c}" style="--c:${tone(roleOf(l).color)}"><button class="play" aria-label="聞く">${pl ? I.stop : I.play}</button><div class="wave" data-w="${t.id}">${wave(t, 300, 28)}</div><b>${t === c ? '使用中　' : ''}${t.sec.toFixed(1)}秒</b><small>${esc(t.voice !== v ? `前の声 ${t.voice}` : [(t.steps || [t.tags]).map(s => s.map(label).join('・') || '指示なし').join(' → '), bare(t.text) !== bare(reading(l)) ? `「${bare(t.text)}」` : '', t.ng ? `聞き取り：${t.heard || '（何も聞こえない）'}` : ''].filter(Boolean).join('　'))}</small></li>`; }).join('')}</ul>
  <div class="btns"><button class="pill" id="re1" title="同じ指示でもう 1 本 (R)">録り直す</button><button class="pill" id="re3" title="同じ指示で 3 本 (Shift+R)">3 本作って選ぶ</button></div>`;
}
function drawDock() {
  const ls = scope(), p = ls.filter(todo).length, w = ls.filter(waiting).length, mk = $('#make'), st = $('#state'); st.className = ''; $('#check').checked = S.check;
  $('#run').innerHTML = (run || on ? I.stop : I.play) + `<span>${run ? '止める' : on ? '止める' : '通し再生'}</span>`;
  mk.disabled = false; mk.className = 'make';
  if (!DAEMON.ok) { mk.disabled = true; mk.textContent = '読み上げが止まってる'; st.className = 'bad'; st.textContent = 'トレイの NoaTTS を起動してね'; }
  else if (batch) { mk.classList.add('stop'); mk.textContent = '作るのを止める'; st.textContent = busy?.checking && !ears ? '聞き取りを準備中' : `${batch.done} / ${batch.all} 行できた`; }
  else if (p) { mk.textContent = `残り ${p} 行を作る`; st.textContent = `だいたい ${Math.max(1, Math.round((p * S.ms + (S.check ? w * 250 : 0)) / 1000))} 秒`; }
  else if (w) { mk.textContent = `${w} 行を確かめる`; st.textContent = 'セリフと違わないか聞き取る'; }
  else { mk.classList.add('done'); const nv = S.lines.filter(l => !roleOf(l).voice).length; mk.textContent = !S.lines.length ? '台本がまだない' : nv ? '声を選ぶと作れる' : '全部できた。書き出す'; mk.disabled = !!nv || !S.lines.length; st.textContent = nv ? `声が決まっていない行が ${nv} 行` : '変えた行だけ作り直せるよ'; }
  drawStrip();
}
function drawStrip(prog) {
  const cv = $('#line'), d = devicePixelRatio || 1, W = cv.clientWidth, H = cv.clientHeight, g = cv.getContext('2d'); if (!W) return;
  if (cv.width !== Math.round(W * d) || cv.height !== Math.round(H * d)) { cv.width = Math.round(W * d); cv.height = Math.round(H * d); }
  g.setTransform(d, 0, 0, d, 0, 0); g.clearRect(0, 0, W, H);
  const ls = S.lines, secs = ls.map(l => takeOf(l)?.sec ?? guess(l)), gap = ls.length > 80 ? 1 : 4, k = (W - 12 - gap * (ls.length - 1)) / Math.max(1, secs.reduce((a, b) => a + b, 0)); let x = 6; segs = [];
  ls.forEach((l, i) => {
    const w = Math.max(1, secs[i] * k), t = takeOf(l), c = look === 'c' ? roleOf(l).color : tone(roleOf(l).color), here = l.id === cur; segs.push([x, w, l.id]);
    g.fillStyle = c; g.globalAlpha = here ? .24 : t ? .09 : 0; g.beginPath(); g.roundRect(x, 6, w, H - 12, 5); g.fill();
    if (!t) { g.globalAlpha = here ? .95 : .5; g.strokeStyle = c; g.lineWidth = 1; g.setLineDash([3, 3]); g.beginPath(); g.roundRect(x + .5, 6.5, Math.max(1, w - 1), H - 13, 5); g.stroke(); g.setLineDash([]); }
    else { const n = Math.max(1, Math.floor((w - 6) / 3)), pr = on?.id === l.id ? prog ?? 0 : -1;
      for (let j = 0; j < n; j++) { const a = Math.floor(j / n * t.peaks.length), b = Math.max(a + 1, Math.floor((j + 1) / n * t.peaks.length)); let m = 0; for (let q = a; q < b; q++) m = Math.max(m, t.peaks[q]); const h = Math.max(1.5, m / 99 * (H - 24)); g.globalAlpha = pr >= 0 ? (j / n < pr ? 1 : .4) : .72; g.fillRect(x + 3 + j * 3, (H - h) / 2, 2, h); } }
    if (flagged(l)) { g.globalAlpha = 1; g.fillStyle = getComputedStyle(cv).getPropertyValue('--warn'); g.beginPath(); g.arc(x + w / 2, 6, 3, 0, 7); g.fill(); }
    x += w + gap;
  });
  g.globalAlpha = 1; const s = segs.find(q => q[2] === busy?.id), noa = $('#noa'); noa.hidden = !s; if (s) noa.style.left = s[0] + s[1] / 2 + 'px';
}
let segs = [], fr = 0; setInterval(() => { const n = $('#noa'); if (!n.hidden) n.src = `assets/run/frame_0${fr = (fr + 1) % 8}.png`; }, 90);
// ボタンを押している間は描き直さない。押した要素が消えるとクリックが空振りするので、離してからまとめて描く
let held = false, late = false; const wait = () => held && (late = true);
addEventListener('pointerdown', e => { held = !!e.target.closest?.('button'); }, true); addEventListener('click', () => { held = false; }, true);
for (const t of ['pointerup', 'pointercancel', 'blur']) addEventListener(t, () => setTimeout(() => { held = false; if (late) draw(); }));
function draw() { if (wait()) return; late = false; $('#title').value = S.title; if (sheetOn()) drawRows(); drawTabs(); drawCast(); if (!sheetOn()) drawRows(); drawSide(); drawDock(); $('#auto').checked = S.auto; }
function setView(v) {
  if (v === S.view) return; halt(); const id = cur; S.view = v; blank = false; showView(); draw(); save();
  if (sheetOn()) return sheet.at(id); if (S.lines.length) pickLine((byId(id) || S.lines.at(-1)).id); $('.row.cur')?.scrollIntoView({ block: 'center' }); $('#rows').focus({ preventScroll: true });
}
function setLook(v) { look = S.look = v; localStorage.setItem('look', v); document.documentElement.dataset.look = v; $$('#look button').forEach(b => b.setAttribute('aria-checked', b.dataset.l === v)); measurePx(); }
$('#look').onclick = e => { const b = e.target.closest('[data-l]'); if (b) { setLook(b.dataset.l); draw(); save(); api('/api/look', { look }).catch(() => {}); } };
function showView() { document.body.classList.toggle('sheet', sheetOn()); $$('#view button').forEach(b => b.setAttribute('aria-checked', b.dataset.v === S.view)); }
let toastT; function toast(m) { const t = $('#toast'); t.textContent = m; t.classList.add('show'); clearTimeout(toastT); toastT = setTimeout(() => t.classList.remove('show'), Math.max(2600, m.length * 90)); }

/* ── 台本を読み込む ── */
const words = s => s.split(/[、。,，・／/\n]+/).map(x => x.trim()).filter(Boolean), named = s => Object.values(CHIP).find(c => c.label === s);
const chipOf = s => s.length <= 12 ? named(s) || Object.values(CHIP).find(c => c.kw?.some(k => k.length === 1 ? s === k : s.includes(k))) : undefined;
const chips = q => Object.values(CHIP).filter(c => !q || c.label.includes(q) || c.kw?.some(k => k.includes(q) || (k.length > 1 && q.includes(k)))).map(c => c.label);
const toTags = (...src) => [...new Set(words(src.join('、')).map(s => chipOf(s)?.id ?? 'c:' + s))];
function parseText(src) {
  const out = []; let last = '';
  for (let s of src.split(/\r?\n/)) {
    s = s.trim(); if (!s || /^[■◆#＃【\-=―]/.test(s)) continue;
    let char = '', dir = '', text = s, m;
    if ((m = s.match(/^([^「」：:\t（(。、！？!?]{1,14})\s*(?:[（(]([^）)]*)[）)])?\s*[「『](.*?)[」』]?$/))) [, char, dir, text] = m;
    else if ((m = s.match(/^([^「」：:\t（(。、！？!?]{1,14})\s*(?:[（(]([^）)]*)[）)])?\s*[：:\t]\s*(.+)$/))) [, char, dir, text] = m;
    else if ((m = s.match(/^[「『](.*?)[」』]?$/))) { char = last || '？'; text = m[1]; }
    else char = NARR;
    if ((m = text.match(/^[（(]([^）)]{1,20})[）)]\s*(.+)$/))) { dir = [dir, m[1]].filter(Boolean).join('、'); text = m[2]; }
    char = char.trim(); if (char !== NARR) last = char;
    if (text.trim()) out.push({ char, text: text.trim(), style: dir || '' });
  }
  return out;
}
// 名前を決めていない行は、番号とセリフから付ける。行を足したり動かしたりすると番号も付いてくる
const nameOf = (l, i = S.lines.indexOf(l)) => l.file || `${String(i + 1).padStart(3, '0')}_${l.char}_${bare(l.text).replace(/[^\p{L}\p{N}]/gu, '').slice(0, 8)}`;
const safeName = s => s.replace(/[^\p{L}\p{N}_-]/gu, '');   // server.py の書き出しと同じ絞り方
function newLine(at, like) { const l = { id: S.n++, char: like?.char || NARR, text: '', kana: '', file: '', style: [], off: [], star: false, flag: false }; S.lines.splice(at, 0, l); addRole(l.char); return l; }
const tidy = () => { S.cast = S.cast.filter(r => r.voice || S.lines.some(x => x.char === r.name)); };
function load(rows, title, voices = {}) {
  halt(); clearTimeout(autoT); jobs.length = 0; batch = null;   // 前の台本の残りは作らない
  mut(() => {
    S.title = title; S.cast = [];
    S.lines = rows.map(r => { const l = { id: S.n++, char: r.char || NARR, text: r.text, kana: r.kana || '', style: toTags(r.emo || '', r.style || ''), off: [], star: !!r.star, flag: false, file: r.file || '' }; return l; });
    for (const l of S.lines) { const r = addRole(l.char); r.voice = voices[r.name] || r.voice; }
    cur = S.lines[0]?.id ?? null; sel = new Set(cur ? [cur] : []); filter = 'all'; find = ''; $('#find').value = '';
  });
  if (sheetOn()) sheet.at(cur, true);
  toast(`${rows.length ? `${rows.length} 行を読み込んだ` : '台本を空にした'}。前の台本には「元に戻す」で戻れる`);
}
function addRole(n) { if (role(n)) return role(n); const used = S.cast.map(r => r.color), r = { name: n, voice: VOICES.some(v => v.name === S.known[n]) ? S.known[n] : '', style: [], color: n === NARR ? '#c9bfd6' : COLORS.find(c => !used.includes(c)) || COLORS[S.cast.length % 8] }; S.cast.push(r); return r; }

// 今の台本が消える前に確かめる。空なら聞かない
function sure(title, yes, go) {
  if (!S.lines.length) return go();
  dlg(`<h2>${esc(title)}</h2><p>今の台本「${esc(S.title)}」の ${S.lines.length} 行が画面から消える。すぐなら「元に戻す」（Ctrl+Z）で戻せるけど、このページを閉じると戻せない。残したい時は、先に「書き出す」を。</p><div class="foot"><p></p><button class="pill" data-close>やめる</button><button class="make" id="yes">${esc(yes)}</button></div>`);
  $('#yes').onclick = () => { $('#dlg').close(); go(); }; $('#yes').focus();
}
const clearAll = () => sure('台本をクリアする', 'クリアする', () => load([], '新しい台本'));
const sampleTitle = s => `見本（${s.n} 人）${s.name}`;
const loadSample = s => sure(`${s.n} 人の見本を入れる`, '見本を入れる', () => { load(parseText(s.src), sampleTitle(s), castOf(s, VOICES, S.known)); toast(S.cast.every(r => r.voice) ? '見本を入れた。声は「配役」で替えられるよ' : '見本を入れた。「配役」で、足りない声を選んでね'); });

const EX = `リコ（不安そうに）「ごめんください……だれか、いませんか？」
灯台守「こんな晩に客とはな。」
嵐の音が、ひときわ高くなる。
ポポ（ひそひそ声で）「しーっ。（怒って）声が大きい！」
リコ：ランプが、しゃべった……！`;
function pasteDlg() {
  dlg(`<h2>貼り付けて作る</h2><p>「名前「セリフ」」「名前：セリフ」のどちらでも。名前のない文はナレーション、（）の中は話し方になる（セリフの途中に書けば、そこから変わる）。</p>
  <div class="exs"><span>見本を入れる</span>${SAMPLES.map((s, i) => `<button class="pill" data-ex="${i}" title="${esc(s.name)}">${s.n} 人</button>`).join('')}</div>
  <div class="two"><textarea id="src" aria-label="台本の文章" placeholder="${esc(EX)}"></textarea><div id="pv" aria-live="polite"></div></div>
  <div class="foot"><p id="pn"></p><button class="pill" id="blank">白紙から始める</button><button class="pill" data-close>やめる</button><button class="make" id="ok" disabled>台本にする</button></div>`);
  const src = $('#src'), up = () => {
    const r = parseText(src.value), cs = [...new Set(r.map(x => x.char))];
    $('#pv').innerHTML = r.map(x => { const i = cs.indexOf(x.char); return `<div class="pv" style="--c:${tone(x.char === NARR ? '#c9bfd6' : COLORS[i % 8])}"><b>${esc(x.char)}</b><span>${toTags(x.style).map(t => `<span class="tag">${esc(label(t))}</span>`).join('')}${inline(x.text)}</span></div>`; }).join('');
    $('#pn').textContent = r.length ? `${r.length} 行・${cs.length} 役` : ''; $('#ok').disabled = !r.length;
  };
  src.oninput = up; src.focus(); let ex = null; $('.exs').onclick = e => { const b = e.target.closest('[data-ex]'); if (b) { ex = SAMPLES[b.dataset.ex]; src.value = ex.src; up(); src.focus(); } }; $('#blank').onclick = () => { load([], '新しい台本'); $('#dlg').close(); };
  $('#ok').onclick = () => { load(parseText(src.value), ex?.src === src.value ? sampleTitle(ex) : '貼り付けた台本', ex ? castOf(ex, VOICES, S.known) : {}); $('#dlg').close(); };
}
async function exportAll() {
  const ls = S.lines.filter(takeOf); if (!ls.length) return toast('まだ音声がないよ');
  // 同じ名前の行があると、書き出しで片方が消える。2 つ目からは番号を足す
  const name = new Map(), used = new Set(); S.lines.forEach((l, i) => { const b = nameOf(l, i); let f = b, n = 2; while (used.has(safeName(f))) f = `${b}_${n++}`; used.add(safeName(f)); name.set(l, f); });
  const table = [['ID', 'キャラ(性格)', 'ファイル名', 'セリフ', 'セリフ仮名', '感情', 'Qwen3TTSシステムプロンプト', 'おすすめ'], ...S.lines.map((l, i) => [i + 1, l.char, name.get(l), l.text, l.kana, '', eff(l).map(label).join('、'), l.star ? '★' : ''])];
  try { const r = await api('/api/export', { title: S.title, files: ls.map(l => ({ file: name.get(l), take: takeOf(l).id })), table }); const rest = S.lines.length - ls.length;
    // 場所は長くて、消える知らせでは見逃す。閉じるまで残る小窓で見せる
    dlg(`<h2>書き出した</h2><p>音声 ${r.n} 本と 台本.csv を、このフォルダに入れた。${rest ? `まだ作っていない ${rest} 行は入っていない。` : ''}</p><p class="where">${esc(r.dir)}</p><div class="foot"><p></p><button class="pill" data-close>閉じる</button><button class="make" id="yes">フォルダを開く</button></div>`);
    $('#yes').onclick = () => { $('#dlg').close(); openFolder(); }; $('#yes').focus();
  } catch (e) { toast(e.message); }
}
async function openFolder() {
  try { const r = await api('/api/open', { title: S.title }); toast(r.exported ? `フォルダを開いた → ${r.dir}` : `この台本はまだ書き出していないので、書き出し先のフォルダを開いた → ${r.dir}`); } catch (e) { toast(e.message); }
}

/* ── 小さな窓 ── */
function dlg(html) { const d = $('#dlg'); d.innerHTML = html; d.showModal(); $$('[data-close]', d).forEach(b => b.onclick = () => d.close()); d.onclick = e => e.target === d && d.close(); d.onclose = refocus; }
function pop(at, html) { const p = $('#pop'); p.onclick = p.onkeydown = null; p.innerHTML = html; p.showPopover(); const a = at.getBoundingClientRect(), b = p.getBoundingClientRect(); p.style.left = Math.max(8, Math.min(a.left, innerWidth - b.width - 8)) + 'px'; p.style.top = (a.bottom + b.height + 10 > innerHeight ? Math.max(8, a.top - b.height - 6) : a.bottom + 6) + 'px'; return p; }
function menu(x, y, items) {
  items = items.filter((it, i) => it || (i && items[i - 1] && items.slice(i).some(Boolean)));
  const p = pop({ getBoundingClientRect: () => ({ left: x, top: y, bottom: y }) }, `<ul class="menu" tabindex="-1">${items.map((it, i) => it ? `<li><button data-i="${i}">${esc(it[0])}<kbd>${it[1]}</kbd></button></li>` : '<li class="sep"></li>').join('')}</ul>`);
  p.onclick = e => { const b = e.target.closest('[data-i]'); if (b) { p.hidePopover(); items[+b.dataset.i][2](); refocus(); } };
  p.onkeydown = e => { const d = { ArrowDown: 1, ArrowUp: -1 }[e.key], bs = $$('button', p); if (d) { e.preventDefault(); e.stopPropagation(); bs.at((bs.indexOf(document.activeElement) + d) % bs.length).focus(); } }; $('ul', p).focus();
}
// 表では、文字がいつでも選んだマスに入るように、ほかを押した後でフォーカスを戻す
const back = () => sheetOn() ? sheet.focus() : $('#rows').focus({ preventScroll: true });
const refocus = () => { const e = document.activeElement; if (sheetOn() && (!e || e === document.body || !e.checkVisibility())) sheet.focus(); };   // 閉じたばかりの窓の中のボタンは、まだ選ばれたままになっている
function voicePop(at, r) {
  const rows = q => VOICES.filter(v => !q || (v.name + v.about).toLowerCase().includes(q.toLowerCase())).map(v => `<li class="${v.name === r.voice ? 'this' : ''}${v.usable ? '' : ' off'}"><button class="ico" data-smp="${esc(v.name)}" aria-label="見本を聞く">${I.play}</button><button data-v="${esc(v.name)}" ${v.usable ? '' : 'disabled'}>${esc(v.name)}<small>${esc(v.usable ? v.about || { clone: 'クローンの声', design: 'デザインの声' }[v.type] || '' : '見本の音声が無いので使えない')}</small></button></li>`).join('');
  const p = pop(at, `<input placeholder="${VOICES.length} の声から探す" aria-label="声を探す"><ul>${rows('')}</ul>`), i = $('input', p); i.focus(); i.oninput = () => $('ul', p).innerHTML = rows(i.value.trim());
  $('.this', p)?.scrollIntoView({ block: 'center' });
  p.onclick = e => { const b = e.target.closest('[data-v]'); if (!b) return; mut(() => { r.voice = b.dataset.v; S.known[r.name] = r.voice; }); p.hidePopover(); const l = S.lines.find(x => x.char === r.name); if (l) { if (now()?.char !== r.name) pickLine(l.id); hear(); } };
}
// 役を選ぶ一覧。l があればその行 (選んだ行) の役を変え、無ければ配役に足す。名前を考えなくて済むように、声からも選べる
function rolePop(at, l) {
  const rows = q => {
    const hit = s => !q || s.toLowerCase().includes(q.toLowerCase()), head = t => `<li class="hd">${t}</li>`, item = (n, c, sub) => `<li class="${n === l?.char ? 'this' : ''}"><span></span><button data-n="${esc(n)}" style="color:${c}">${esc(n)}${sub ? `<small>${esc(sub)}</small>` : ''}</button></li>`;
    const cast = l ? S.cast.filter(r => hit(r.name)) : [], old = Object.keys(S.known).filter(n => !role(n) && hit(n) && VOICES.some(v => v.name === S.known[n])), vs = VOICES.filter(v => v.usable && hit(v.name + v.about));
    return (q && !role(q) ? `<li><span></span><button data-n="${esc(q)}">「${esc(q)}」という名前で足す</button></li>` : '') + (cast.length ? head('この台本の役') + cast.map(r => item(r.name, tone(r.color), r.voice)).join('') : '') + (old.length ? head('前に使った役') + old.map(n => item(n, 'inherit', S.known[n])).join('') : '')
      + (vs.length ? head('声を選んで新しい役にする') + vs.map(v => `<li><button class="ico" data-smp="${esc(v.name)}" aria-label="見本を聞く">${I.play}</button><button data-new="${esc(v.name)}">${esc(v.name)}<small>${esc(v.about || '')}</small></button></li>`).join('') : '');
  };
  const p = pop(at, `<input placeholder="下から選ぶ（名前で探す・自分で付けることもできる）" aria-label="役を探す"><ul>${rows('')}</ul>`), i = $('input', p); i.focus(); i.oninput = () => { $('ul', p).innerHTML = rows(i.value.trim()); };
  const set = (n, voice) => {
    mut(() => { const isNew = !role(n), r = addRole(n); if (isNew && voice) r.voice = voice; if (l) { (sel.has(l.id) ? picked() : [l]).forEach(x => x.char = n); tidy(); } });
    p.hidePopover(); if (!l) toast(`「${n}」を足した。名前はダブルクリックで変えられる`);
  };
  const fresh = v => { let n = v, k = 2; while (role(n)) n = `${v}_${k++}`; return n; };
  i.onkeydown = e => { const q = i.value.trim(); if (e.key === 'Enter' && !e.isComposing && q) set(q, VOICES.find(v => v.name === q && v.usable)?.name); };
  p.onclick = e => { const b = e.target.closest('[data-n],[data-new]'); if (b) b.dataset.new ? set(fresh(b.dataset.new), b.dataset.new) : set(b.dataset.n); };
}
function renamePop(at, r) {
  const p = pop(at, `<input value="${esc(r.name)}" aria-label="役の名前"><button class="pill">この名前にする</button>`), i = $('input', p); i.focus(); i.select();
  const ok = () => { const n = i.value.trim(), o = r.name; if (!n || n === o) return p.hidePopover(); if (role(n)) return toast(`「${n}」はもうあるよ`); mut(() => { r.name = n; if (r.voice) S.known[n] = r.voice; S.lines.forEach(l => { if (l.char === o) l.char = n; }); }); p.hidePopover(); };
  i.onkeydown = e => { if (e.key === 'Enter' && !e.isComposing) ok(); }; $('button', p).onclick = ok;
}
const smp = new Audio(); function sample(v) { halt(); const u = './api/sample?voice=' + encodeURIComponent(v); if (!smp.paused && smp.dataset.v === v) return smp.pause(); smp.dataset.v = v; smp.src = u; smp.play().catch(() => toast('見本を鳴らせなかった')); }
function edit(l, i, j = i) {
  const e = $(`.row[data-id="${l.id}"] .say`); if (!e || editing) return; editing = l.id; halt();
  e.innerHTML = `<textarea class="edit" rows="1" aria-label="セリフ">${esc(l.text)}</textarea>`; const t = $('textarea', e), n = t.value.length; wrote = t.value; t.focus(); t.setSelectionRange(i ?? n, j ?? n);
  const end = (ok, to) => {   // to = ボタンなどを押して離れた時の行き先。その時だけ、付ける所を覚えておく
    if (editing !== l.id) return; editing = null; if (to === undefined) { mark = null; target = 'line'; } const v = flat(t.value).trim();
    if (ok && v !== l.text) mut(() => { if (bare(v) !== bare(l.text)) l.kana = ''; l.text = v; }); else { drawRow(l.id); drawSide(); }
    const q = to?.matches('input') && (to.id ? '#' + to.id : `#read [data-k=${to.dataset.k}]`); q ? setTimeout(() => $(q)?.focus()) : $('#rows').focus({ preventScroll: true });   // 右の面は描き直しで入れ替わるので、押した欄を探し直す
  };
  t.onblur = e => end(true, e.relatedTarget); t.onkeydown = k => { k.stopPropagation(); if (k.key === 'Enter' && !k.isComposing && !k.shiftKey) { k.preventDefault(); end(true); hear(); } if (k.key === 'Escape') end(false); };
}
function insert() { const i = S.lines.findIndex(l => l.id === cur); let l; mut(() => { l = newLine(i + 1, S.lines[i]); }); pickLine(l.id); edit(l); }
function remove() { const ids = new Set(sel), i = S.lines.findIndex(l => ids.has(l.id)); mut(() => { S.lines = S.lines.filter(l => !ids.has(l.id)); }, true); const l = S.lines[Math.min(i, S.lines.length - 1)]; cur = l?.id ?? null; sel = new Set(cur ? [cur] : []); draw(); toast(`${ids.size} 行を消した。Ctrl+Z で戻せる`); }
// 選んだ行を写す・貼る。形は表の画面 (Excel) と同じなので、行き来できる
const chosen = () => S.lines.filter(l => sel.has(l.id)), after = () => S.lines.findLastIndex(l => sel.has(l.id)) + 1;
function putRows(make) { let ls = []; mut(() => { ls = make(after()); tidy(); }, true); if (!ls.length) { draw(); return 0; } filter = 'all'; find = $('#find').value = ''; cur = anchor = ls[0].id; sel = new Set(ls.map(l => l.id)); target = 'line'; mark = null; draw(); $(`.row[data-id="${ls.at(-1).id}"]`)?.scrollIntoView({ block: 'nearest' }); return ls.length; }
function double() { const src = chosen(); if (src.length) toast(`${putRows(at => src.map((s, i) => Object.assign(newLine(at + i, s), { text: s.text, kana: s.kana, style: [...s.style], off: [...s.off || []], star: s.star })))} 行を複製した`); }
function pasteRows(src) { const n = putRows(at => sheet.addRows(src, at) || parseText(src).map((r, i) => Object.assign(newLine(at + i, r), { text: r.text, style: toTags(r.style) }))); toast(n ? `${n} 行を貼った` : '貼れる文章がないよ'); }
function move(d) { const i = S.lines.findIndex(l => l.id === cur), j = i + d; if (j < 0 || j >= S.lines.length) return; mut(() => { [S.lines[i], S.lines[j]] = [S.lines[j], S.lines[i]]; }); $(`.row[data-id="${cur}"]`)?.scrollIntoView({ block: 'nearest' }); }
const COMMON = [['Ctrl + Z', '元に戻す'], ['Ctrl + Y、Ctrl + Shift + Z', 'やり直す'], ['Ctrl + F', 'セリフを探す'], ['Ctrl + O', 'ファイルを開く'], ['Ctrl + S', '今すぐ保存（ふだんは自動）'], ['Alt + ← →', '前のページへ戻る・進む']];
const KEYS = [['スペース', '聞く・止める（まだなら作る）'], ['Shift + スペース', 'ここから通し再生'], ['↑ ↓', '行を移る（Shift でまとめて選ぶ）'], ['1 〜 9', '最近使った話し方を付け外し'], ['R', '録り直す（Shift で 3 本）'], ['← →', '前後のテイクに替える'], ['セリフの文字をなぞる', 'そこだけ話し方を変える（カーソルを置くだけなら、そこから先）'], ['F', '直す印（通し再生中もそのまま）'], ['S', '採用候補の星'], ['Enter', 'セリフを直す'], ['Insert', '下に行を足す'], ['Ctrl + C / X / V', '行をコピー・切り取り・貼り付け（台本の文章や Excel の行も貼れる）'], ['Ctrl + D', '行を複製する'], ['Alt + ↑ ↓', '行を入れ替える'], ['Delete', '行を消す'], ['Ctrl + Enter', '残りをまとめて作る'], ['Home / End', '最初・最後の行へ（PageUp / PageDown で 1 画面ずつ）'], ['Ctrl + E', '表に切り替える'], ...COMMON];
const SHEET_KEYS = [['↑ ↓ ← →', 'マスを移る（Shift で範囲を広げる、Ctrl で端まで）'], ['文字を打つ', '書き直す'], ['F2、ダブルクリック', '今の文字を残して直す'], ['セリフで（ を打つ', 'そこから先の話し方を選ぶ'], ['Enter / Tab', '決めて下へ / 右へ'], ['Esc', '直すのをやめる'], ['Ctrl + C / X / V', 'コピー・切り取り・貼り付け（Excel とそのまま行き来できる）'], ['Ctrl + D', '一番上のマスを下へ写す'], ['右下の■を引く', '引いた所まで写す（ダブルクリックで一番下まで）'], ['打って Ctrl + Enter', '選んだマス全部に同じものを入れる'], ['Delete', '中身を消す（行番号で選んだ時は行ごと）'], ['Insert、右クリック', '行を足す・複製する・消す'], ['F9', '選んだ行を聞く・止める'], ['Ctrl + E', '台本に切り替える'], ...COMMON];
const helpDlg = () => dlg(`<h2>キー操作</h2><p>${sheetOn() ? '表の画面のキー。Excel と同じものはそのまま使える。' : '文字を打っている間は、文字を直すキーとして働く。日本語入力がオンのままでも使える。'}</p><div class="keys">${(sheetOn() ? SHEET_KEYS : KEYS).map(([k, t]) => `<div><kbd>${k}</kbd><span>${t}</span></div>`).join('')}</div><div class="foot"><p></p><button class="make" data-close>閉じる</button></div>`);

/* ── 操作を受ける ── */
document.addEventListener('click', e => {
  const b = e.target.closest('button'); if (e.detail && b && !b.closest('dialog,.pop')) { b.blur(); setTimeout(refocus); }   // 押したボタンに残るとスペースがそちらに効く
  const s = e.target.closest('[data-smp]'); if (s) { e.stopPropagation(); sample(s.dataset.smp); }
}, true);
$('#rows').addEventListener('click', e => {
  if (e.target.closest('.addrow')) { cur = S.lines.at(-1)?.id ?? null; return insert(); }
  const r = e.target.closest('.row'); if (!r || e.target.closest('.edit')) return; const l = byId(+r.dataset.id), at = q => e.target.closest(q);
  if (at('.mark')) return mut(() => setFlag([l], !flagged(l)));
  if (e.ctrlKey || e.metaKey || e.shiftKey) return pickLine(l.id, { add: !e.shiftKey, range: e.shiftKey });
  const t = at('.tag')?.dataset.t, who = at('.who'), wv = at('.wave'), pl = at('.play'), cu = at('.cue'), g = getSelection(), box = $('.txt', r);
  const from = e.detail === 1 && !g.isCollapsed ? offsetAt(box, g.anchorNode, g.anchorOffset) : null, to = from === null ? null : offsetAt(box, g.focusNode, g.focusOffset);
  if (!sel.has(l.id) || (sel.size > 1 && !t)) pickLine(l.id); else if (cur !== l.id) pickLine(l.id);
  if (cu) { mark = { id: l.id, text: l.text, i: +cu.dataset.at, j: +cu.dataset.at }; target = 'here'; mut(() => setHere(l, () => [])); return hear(); }
  if (to !== null && from !== to) return edit(l, Math.min(from, to), Math.max(from, to));   // なぞった文字を、そのまま「選んだ所」にする
  if (t) tag(t); else if (who) rolePop($(`.row[data-id="${l.id}"] .who`), l); else if (pl) toggle(l);
  else if (wv) { const q = wv.getBoundingClientRect(); play(l, { at: takeOf(l) ? (e.clientX - q.left) / q.width : 0 }); } else if (run) runFrom(l);
});
$('#rows').addEventListener('dblclick', e => { const r = e.target.closest('.row'); if (r && e.target.closest('.say') && !e.target.closest('.tag,.cue')) { const i = pointAt($('.txt', r), e.clientX, e.clientY); getSelection().removeAllRanges(); edit(byId(+r.dataset.id), i ?? undefined); } });
$('#cast').addEventListener('click', e => {
  const r = role(e.target.closest('.role')?.dataset.r); if (!r || e.target.closest('[data-smp]')) return;
  if (e.target.closest('.vbtn')) return voicePop(e.target.closest('.vbtn'), r);
  if (now()?.char !== r.name) { const l = S.lines.find(x => x.char === r.name); if (!l) return; pickLine(l.id); } target = 'role'; const t = e.target.closest('.tag')?.dataset.t; t ? tag(t) : drawSide();
});
$('#addrole').onclick = e => rolePop(e.currentTarget);
$('#cast').addEventListener('dblclick', e => { const n = e.target.closest('.n'), r = role(n?.closest('.role')?.dataset.r); if (r) renamePop(n, r); });
$('.side').addEventListener('click', e => {
  const k = e.target.closest('[data-k]'); if (k?.role === 'radio') return aimAt(k.dataset.k);
  if (e.target.closest('[data-back]')) { mut(() => setHere(now(), ts => ts === 'back' ? [] : 'back')); return hear(); }
  const t = e.target.closest('[data-t]'); if (t) return tag(t.dataset.t, t.matches('.some') && 'off');
  if (e.target.closest('#re1')) return retake(1); if (e.target.closest('#re3')) return retake(3);
  const tk = e.target.closest('.take'); if (tk) { const l = now(), x = takes(l).find(q => q.id === tk.dataset.take && q.sig === tk.dataset.s); if (on?.take === x.id && e.target.closest('.play')) return halt(); choose(l, x); }
});
$('.side').addEventListener('keydown', e => { if (e.target.id === 'free') { e.stopPropagation(); if (e.key === 'Enter' && !e.isComposing) { const v = e.target.value.trim(); e.target.value = ''; if (v) tag(named(v)?.id ?? 'c:' + v, true); $('#free').focus(); } if (e.key === 'Backspace' && !e.target.value && !e.isComposing) { const k = aim(), q = k === 'here' && touch(mark.text, mark.i)?.tags, a = k === 'here' ? Array.isArray(q) ? q : [] : k === 'role' ? roleOf(now()).style : eff(now()); if (a.length) { tag(a.at(-1)); $('#free').focus(); } } if (e.key === 'Escape') back(); } });
$('#read').addEventListener('change', e => { const l = now(), k = e.target.dataset.k; mut(() => { l[k] = e.target.value.trim(); }); if (k === 'kana') hear(); });
$('#auto').onchange = e => { S.auto = e.target.checked; e.target.blur(); save(); };
$('#check').onchange = e => { S.check = e.target.checked; e.target.blur(); draw(); save(); if (S.check) toast('まとめて作る時に、声を聞き取ってセリフと比べるよ。はじめてなら約 1.6GB のダウンロードで数分かかる'); };
$('#tabs').onclick = e => { const f = e.target.closest('[data-f]')?.dataset.f; if (f) { filter = f; draw(); } };
$('#find').oninput = e => { find = e.target.value.trim(); drawRows(); drawDock(); }; $('#find').onkeydown = e => { if (e.key === 'Enter' && !e.isComposing) back(); };
$('#title').onchange = e => mut(() => { S.title = e.target.value.trim() || '新しい台本'; });
$('#view').onclick = e => { const v = e.target.closest('[data-v]')?.dataset.v; if (v) setView(v); }; $('#pop').addEventListener('toggle', e => e.newState === 'closed' && refocus());
$('#undo').onclick = undo; $('#redo').onclick = redo; $('#clear').onclick = clearAll;
$('#samples').onclick = e => { const b = e.currentTarget.getBoundingClientRect(); menu(b.left, b.bottom + 6, SAMPLES.map(s => [`${s.n} 人　${s.name}`, '', () => loadSample(s)])); };
document.addEventListener('click', e => { const b = e.target.closest('[data-sample]'); if (b) loadSample(SAMPLES[b.dataset.sample]); });
 $('#studio').onclick = async () => { await flush(); location.href = '../'; }; $('#paste').onclick = pasteDlg; $('#export').onclick = exportAll; $('#folder').onclick = openFolder; $('#help').onclick = helpDlg; $('#make').onclick = makeAll; $('#run').onclick = () => on || run ? halt() : toggleRun();
$('#open').onclick = () => $('#file').click();
const openFile = async f => { try { const r = await api('/api/parse', f, { 'X-Name': encodeURIComponent(f.name) }); load(r.rows, f.name.replace(/\.[^.]+$/, '')); } catch (x) { toast(x.message); } };
$('#file').onchange = e => { const f = e.target.files[0]; e.target.value = ''; if (f) openFile(f); };
addEventListener('dragover', e => e.preventDefault()); addEventListener('drop', e => { e.preventDefault(); const f = e.dataTransfer.files[0]; if (f) openFile(f); });
$('#line').onclick = e => { const x = e.offsetX, s = segs.find(q => x >= q[0] - 2 && x <= q[0] + q[1] + 2); if (s) runFrom(byId(s[2])); };
new ResizeObserver(() => { const o = px; measurePx(); if (o !== px) drawRows(); drawStrip(); }).observe($('#strip'));
// どこにいても効くキー。文字を打っている欄の Ctrl+Z / Y だけは、その欄の文字を戻すのでブラウザに任せる
let typed = null; document.addEventListener('input', e => { typed = e.target; }, true); for (const ev of ['focusin', 'change']) document.addEventListener(ev, () => { typed = null; }, true);
const settle = () => { if (sheetOn()) sheet.commit(); if (document.activeElement.matches('.edit,#title,#read input')) document.activeElement.blur(); };   // 書きかけを決める
document.addEventListener('keydown', e => {
  const c = e.code, t = e.target; if (!(e.ctrlKey || e.metaKey) || e.altKey || e.isComposing || !/^Key[SOFZY]$/.test(c)) return;
  const text = t.matches('input,textarea'), hist = c === 'KeyZ' || c === 'KeyY'; if (hist && (!text || t.matches('#cell,.edit') || t === typed)) return;
  e.preventDefault(); e.stopPropagation(); if (c === 'KeyS') return saveNow(); if ($('#dlg').open) return;
  $('#pop').hidePopover();
  if (hist) c === 'KeyY' || e.shiftKey ? redo() : undo(); else { settle(); if (c === 'KeyO') $('#file').click(); else { $('#find').focus(); $('#find').select(); } }
}, true);
for (const ev of ['copy', 'cut', 'paste']) document.addEventListener(ev, e => {
  if (sheetOn() || $('#dlg').open || e.target.closest?.('input,textarea,.pop,#noa-fixed') || ev !== 'paste' && (!sel.size || String(getSelection()))) return;
  e.preventDefault(); if (ev === 'paste') return pasteRows(e.clipboardData.getData('text/plain'));
  const n = chosen().length; e.clipboardData.setData('text/plain', sheet.textOf(chosen())); ev === 'cut' ? remove() : toast(`${n} 行をコピーした`);
});
document.addEventListener('keydown', e => {
  if (e.target.matches('input,textarea') || $('#dlg').open) return;
  const c = e.code, ctl = e.ctrlKey || e.metaKey; let did = true;
  if (e.target.matches('button') && (c === 'Space' || c === 'Enter')) return;
  if (sheetOn()) { if (c !== 'Tab') { sheet.focus(); sheet.key(e); } return; }
  if (ctl && c === 'KeyZ') e.shiftKey ? redo() : undo(); else if (ctl && c === 'KeyY') redo(); else if (ctl && c === 'KeyE') setView('sheet'); else if (ctl && c === 'Enter') makeAll(); else if (ctl && c === 'KeyA') { sel = new Set(visible().map(l => l.id)); target = 'line'; mark = null; draw(); }
  else if (ctl && c === 'KeyD') double();
  else if (c === 'Home' || c === 'End') step(c === 'Home' ? -Infinity : Infinity, e.shiftKey);
  else if (ctl) did = false;
  else if (c === 'PageUp' || c === 'PageDown') step((c === 'PageUp' ? -1 : 1) * Math.max(1, Math.floor($('#rows').clientHeight / ($('.row')?.offsetHeight || 40)) - 1), e.shiftKey);
  else if (c === 'Space') e.shiftKey ? toggleRun() : run ? halt() : now() && toggle(now());
  else if (c === 'ArrowDown' || c === 'ArrowUp') { const d = c === 'ArrowDown' ? 1 : -1; e.altKey ? move(d) : step(d, e.shiftKey); }
  else if (e.altKey) did = false;   // Alt+← → はブラウザの「戻る・進む」
  else if (c === 'ArrowLeft' || c === 'ArrowRight') { const l = now(), a = takes(l).filter(t => t.voice === roleOf(l).voice), i = a.indexOf(takeOf(l)), t = a[i < 0 ? a.length - 1 : i + (c === 'ArrowRight' ? 1 : -1)]; if (t) choose(l, t); }
  else if (/^(Digit|Numpad)[1-9]$/.test(c)) { const t = S.recent[+c.at(-1) - 1]; if (t) tag(t); }
  else if (c === 'KeyR') retake(e.shiftKey ? 3 : 1); else if (c === 'KeyF') mut(() => { const ls = picked(); setFlag(ls, !ls.every(flagged)); });
  else if (c === 'KeyS') mut(() => { const ls = picked(), v = !ls.every(l => l.star); ls.forEach(l => l.star = v); });
  else if (c === 'Enter' || c === 'F2') edit(now()); else if (c === 'Insert') insert(); else if (c === 'Delete') remove(); else if (c === 'Slash') $('#find').focus(); else if (c === 'Escape') { halt(); pickLine(cur); } else did = false;
  if (did) e.preventDefault();
});
const checkDaemon = async () => { if (busy) return; const d = await api('/api/daemon').catch(() => ({ ok: false })); if (d.ok !== DAEMON.ok) { DAEMON = d; drawDock(); } };
setInterval(checkDaemon, 4000); checkDaemon();

cur = S.cur && byId(S.cur) ? S.cur : S.lines[0]?.id ?? null; sel = new Set(cur ? [cur] : []);
S.lines.forEach((l, i) => { addRole(l.char); if (l.file === nameOf({ ...l, file: '' }, i)) l.file = ''; });   // 前の版は自動の名前も書き込んでいた
sheet = createSheet({ tone, $, $$, esc, I, NARR, get S() { return S; }, visible, canAdd: () => filter === 'all' && !find, eff, label, chips, toTags, bare, spoken, inline, pointAt, forget, opened: v => { wrote = v; }, roleOf, addRole, takeOf, todo, flagged, setFlag, status, nameOf, safeName, newLine, tidy, mut, undo, redo, select, toggle, halt, retake, remove, makeAll, makeSome, voicePop, rolePop, menu, toast, starter, leave: () => setView('script') });
setLook(boot.look === 'c' ? 'c' : 'a'); showView(); draw(); if (sheetOn()) sheet.at(cur);
// ノアの案内。閉じたかどうかは見た目と同じく台本のデータにも残す (pywebview の窓は localStorage が消えるため)
import('./noa.js').then(m => m.default({ home: $('#noa-home'), closed: !!S.noaHome, onToggle: v => { if (!!S.noaHome !== v) { S.noaHome = v; save(); } }, leave: async url => { await flush(); location.href = url; } })).catch(e => console.warn('ノアの案内を出せません', e));
