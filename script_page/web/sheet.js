// 「表」の画面。Excel と同じ手つき (範囲を選ぶ・貼る・引っぱって写す) で、「台本」の画面と同じデータを直す。
// 日本語入力の 1 文字目を落とさないよう、見えない入力欄 (#cell) をいつも選んだマスの上に置いてフォーカスしておく。
const COLS = [   // w = 最初の幅。余った分はセリフに回す
  { k: 'char', name: '役', min: 132, w: 'clamp(132px,14.5%,210px)' }, { k: 'file', name: 'ファイル名', min: 112, w: 'clamp(112px,11%,250px)' }, { k: 'text', name: 'セリフ', min: 236, w: 'minmax(236px,1fr)' },
  { k: 'kana', name: '読み', min: 78, w: 'clamp(78px,7.5%,180px)' }, { k: 'style', name: '話し方', min: 122, w: 'clamp(122px,14%,300px)' }, { k: 'star', name: '採用候補', min: 42, w: '42px' },
];
const FIX = [44, 96], LAST = COLS.length - 1, TEXT = 2;
// 貼り付けの 1 行目が見出しかどうか。セリフの中身と取り違えないように、名前がぴったり合う時だけ
const HEAD = { char: /^(キャラ(クター)?([（(].*[）)])?|役名?|話者|名前)$/, file: /^(ファイル名?|file ?(name)?)$/i, text: /^(セリフ|台詞|本文|テキスト)$/, kana: /^(セリフ仮名|仮名|読み(仮名)?|ひらがな)$/, emo: /^感情$/, style: /^((Qwen3TTS)?システムプロンプト|指示|プロンプト|話し方|演技|ト書き)$/, star: /^(おすすめ|推奨|採用(候補)?|★)$/ };
const FORM = { char: 0, file: 1, text: 2, kana: 3, emo: 4, style: 5, star: 6 };   // 今の台本 (Excel) の列の並び。先頭に ID が付くと 1 つずれる
const clamp = (v, a, b) => Math.max(a, Math.min(b, v)), px = v => v + 'px';

export function createSheet(app) {
  const { $, esc, I } = app, box = $('#grid');
  box.innerHTML = `<div class="gwrap"><div class="gr ghead" role="row"><button class="gn" title="全部選ぶ (Ctrl+A)" aria-label="全部選ぶ"></button><div class="gs">音声</div>${COLS.map((c, i) => `<div class="gh" data-c="${i}" role="columnheader" title="${c.name}">${c.k === 'star' ? '★' : c.name}<i class="rz" title="幅を変える。ダブルクリックで元の幅"></i></div>`).join('')}</div>
    <div class="gbody" role="rowgroup"></div><div class="gsel"></div><div class="gcopy" hidden></div><div class="gact"></div><div class="gfill" title="引っぱると写す。ダブルクリックで一番下まで"></div>
    <textarea id="cell" rows="1" spellcheck="false" autocomplete="off"></textarea><ul class="glist" hidden></ul></div>`;
  const wrap = $('.gwrap', box), body = $('.gbody', box), cell = $('#cell'), list = $('.glist', box), heads = app.$$('.gh', box);
  const [eSel, eCopy, eAct, eFill] = ['.gsel', '.gcopy', '.gact', '.gfill'].map(q => $(q, box));
  let rows = [], no = new Map(), dup = new Set(), a = { r: 0, c: TEXT }, b = { r: 0, c: TEXT }, mode = '', drag = null, copied = null, pick = -1, tabFrom = null, shown = '', drawn = [];

  /* ── 中身 ── */
  const total = () => rows.length + (app.canAdd() ? 1 : 0);   // 最後の 1 行は、書くと行が増える空の行
  const range = () => ({ r1: Math.min(a.r, b.r), r2: Math.max(a.r, b.r), c1: Math.min(a.c, b.c), c2: Math.max(a.c, b.c) });
  const whole = R => R.c1 === 0 && R.c2 === LAST;
  const lines = (R = range()) => rows.slice(R.r1, R.r2 + 1);
  const val = (l, k) => !l ? '' : k === 'style' ? app.eff(l).map(app.label).join('、') : k === 'star' ? (l.star ? '★' : '') : k === 'file' ? app.nameOf(l, no.get(l.id)) : l[k] || '';
  // 役の設定で付いている話し方は残し、外したものだけを「この行では外す」に入れる
  const setTags = (l, ts) => { const rs = app.roleOf(l).style; l.style = ts.filter(t => !rs.includes(t)); l.off = rs.filter(t => !ts.includes(t)); };
  function put(l, k, v) {
    v = String(v ?? '').replace(/\s*\n\s*/g, ' ').trim(); if (v === val(l, k)) return;
    if (k === 'char') { l.char = v || app.NARR; app.addRole(l.char); }
    else if (k === 'text') { if (app.bare(v) !== app.bare(l.text)) l.kana = ''; l.text = v; }   // 読みは前の文のものなので一緒に外す
    else if (k === 'style') { const had = app.eff(l); setTags(l, [...new Set(v.split(/[、。,，・／/]+/).map(s => s.trim()).filter(Boolean).flatMap(s => had.find(t => app.label(t) === s) ?? app.toTags(s)))]); }
    else if (k === 'star') l.star = !!v && !/^(0|false|no|×|x|-|なし)$/i.test(v);
    else l[k] = v;
  }
  const same = (from, to, k, d) => k === 'style' ? setTags(to, app.eff(from)) : put(to, k, k === 'file' && d ? series(val(from, k), d) : val(from, k));
  // 「001_リコ」のような名前は、写した分だけ番号を進める
  function series(v, d) { const m = v.match(/^\d+/) || v.match(/\d+(?=\D*$)/); return m ? v.slice(0, m.index) + String(Math.max(0, +m[0] + d)).padStart(m[0].length, '0') + v.slice(m.index + m[0].length) : v; }
  function ensure(r) { while (rows.length <= r) rows.push(app.newLine(app.S.lines.length, rows.at(-1))); return rows[r]; }

  /* ── 描く ── */
  function rowHTML(l, i) {
    const r = app.roleOf(l), st = app.status(l), tags = app.eff(l).map(t => `<span class="tag${l.style.includes(t) ? '' : ' role-tag'}">${esc(app.label(t))}</span>`).join(''), f = val(l, 'file'), d = dup.has(l.id);
    return `<div class="gr${st.playing ? ' playing' : ''}" role="row" data-id="${l.id}" style="--c:${app.tone(r.color)}"><div class="gn${app.flagged(l) ? ' flag' : ''}"${app.flagged(l) ? ' title="直す印"' : ''}>${no.get(l.id) + 1}</div>
      <div class="gs"><button class="play" tabindex="-1" aria-label="${st.playing ? '止める' : '聞く'}" title="${st.has ? '聞く' : '作って聞く'} (F9)">${st.playing ? I.stop : I.play}</button><span class="sec${st.has ? st.warn ? ' warn' : '' : ' todo'}${st.busy ? ' busy' : ''}"${st.heard ? ` title="聞き取り：${esc(st.heard)}"` : ''}>${st.text}</span>${st.take ? `<i class="pbar" data-w="${st.take}"></i>` : ''}</div>
      <div class="gc char"><span>${esc(l.char)}</span><button class="gd" tabindex="-1" title="役を選ぶ" aria-label="役を選ぶ">${I.down}</button><button class="gv${r.voice ? '' : ' none'}" tabindex="-1" title="${esc(l.char)}の声を選ぶ">${esc(r.voice || '声を選ぶ')}</button></div>
      <div class="gc file${l.file ? '' : ' auto'}${d ? ' dup' : ''}" title="${d ? '同じ名前がほかの行にもある。書き出す時に番号を足して分ける' : l.file ? esc(f) : '番号とセリフから自動で付く名前'}">${esc(f)}</div>
      <div class="gc text">${app.inline(l.text, l)}</div><div class="gc kana" title="${esc(l.kana)}">${esc(l.kana)}</div><div class="gc style" title="${esc(val(l, 'style'))}">${tags}</div>
      <div class="gc star"><button class="gstar" tabindex="-1" aria-pressed="${!!l.star}" aria-label="採用候補">${I.star}</button></div></div>`;
  }
  const ghost = () => `<div class="gr new" role="row"><div class="gn">+</div><div class="gs"></div>${COLS.map(c => `<div class="gc ${c.k}">${c.k === 'text' ? (rows.length ? '' : 'ここに書くか、Excel の表をそのまま貼る') : ''}</div>`).join('')}</div>`;
  function draw() {
    rows = app.visible(); no = new Map(app.S.lines.map((l, i) => [l.id, i]));
    const seen = new Map(); dup = new Set();
    for (const l of app.S.lines) { const f = app.safeName(app.nameOf(l, no.get(l.id))), o = seen.get(f); if (o) { dup.add(o); dup.add(l.id); } else seen.set(f, l.id); }
    const h = rows.map(rowHTML); if (app.canAdd()) h.push(ghost()); if (!h.length) h.push('<p class="empty">ここに当てはまる行はないよ。</p>'); if (!app.S.lines.length) h.push(`<div class="empty">${app.starter()}</div>`);
    // 変わった行だけ入れ替える (1000 行でも 1 文字の直しが重くならない)
    const diff = h.length === drawn.length ? h.flatMap((x, i) => x === drawn[i] ? [] : i) : null;
    if (diff && diff.length < 60) for (const i of diff) body.children[i].outerHTML = h[i]; else body.innerHTML = h.join('');
    drawn = h; copied = null; keep(); place();
  }
  function drawRow(id) { const i = rows.findIndex(l => l.id === id), e = body.children[i]; if (!e) return; e.outerHTML = drawn[i] = rowHTML(rows[i], i); const R = range(), on = i >= R.r1 && i <= R.r2; body.children[i].classList.toggle('in', on); if (on) info(R); }
  function keep() { const m = Math.max(0, total() - 1); for (const p of [a, b]) p.r = clamp(p.r, 0, m); }
  const cellAt = (r, c) => body.children[r]?.children[c + FIX.length];
  function rect(R) { const p = cellAt(R.r1, R.c1), q = cellAt(R.r2, R.c2); return p && q && { x: p.offsetLeft, y: p.offsetTop, w: q.offsetLeft + q.offsetWidth - p.offsetLeft, h: q.offsetTop + q.offsetHeight - p.offsetTop }; }
  const lay = (e, s) => { e.hidden = !s; if (s) Object.assign(e.style, { left: px(s.x - 1), top: px(s.y - 1), width: px(s.w + 1), height: px(s.h + 1) }); };
  function place() {
    const R = range(), s = rect(R), t = rect({ r1: a.r, r2: a.r, c1: a.c, c2: a.c });
    lay(eSel, s && (R.r1 !== R.r2 || R.c1 !== R.c2) ? s : null); lay(eAct, t); lay(eCopy, copied && rect(copied));
    eFill.hidden = !s || !!mode || R.r1 >= rows.length; if (s) Object.assign(eFill.style, { left: px(s.x + s.w - 5), top: px(s.y + s.h - 5) });
    if (t) { Object.assign(cell.style, { left: px(t.x - 1), top: px(t.y - 1), minWidth: px(t.w + 1), minHeight: px(t.h + 1), maxWidth: px(COLS[a.c].k === 'text' ? t.w + 1 : Math.max(t.w, 420)) }); cell.dataset.k = COLS[a.c].k; cell.setAttribute('aria-label', `${a.r + 1} 行目の${COLS[a.c].name}${rows[a.r] ? `。${val(rows[a.r], COLS[a.c].k) || '空'}` : '。新しい行'}`); }
    const e = body.children; for (let i = 0; i < e.length; i++) e[i].classList.toggle('in', i >= R.r1 && i <= R.r2);
    heads.forEach((h, i) => h.classList.toggle('in', i >= R.c1 && i <= R.c2)); info(R);
  }
  function info(R) {
    const ls = lines(R), ts = ls.map(app.takeOf), sec = ts.reduce((s, t) => s + (t?.sec || 0), 0), left = ls.filter(app.todo).length, dn = dup.size;
    $('#ginfo').textContent = (!ls.length ? '新しい行' : ls.length === 1 ? `${no.get(ls[0].id) + 1} 行目　${app.spoken(ls[0].text).length} 文字${sec ? `　${sec.toFixed(1)} 秒` : ''}` : `${ls.length} 行を選択　音声 ${sec.toFixed(1)} 秒${left ? `（まだの行 ${left}）` : ''}`) + (dn ? `　・　同じファイル名が ${dn} 行` : '');
  }

  /* ── 選ぶ ── */
  function sync() {
    const ls = lines(), id = rows[a.r]?.id ?? null, key = JSON.stringify([id, ls.length, ls[0]?.id, ls.at(-1)?.id]); if (key === shown) return; shown = key;
    app.select(id, ls.map(l => l.id));
  }
  const focus = () => { if (document.activeElement !== cell) cell.focus({ preventScroll: true }); };
  function go(r, c, ext, still) {
    app.forget(); b = { r: clamp(r, 0, Math.max(0, total() - 1)), c: clamp(c, 0, LAST) }; if (!ext) a = { ...b };
    place(); if (!still) cellAt(b.r, b.c)?.scrollIntoView({ block: 'nearest', inline: 'nearest' }); sync(); focus();
  }
  function selectRows(r1, r2) { a = { r: r1, c: 0 }; b = { r: clamp(r2, 0, Math.max(0, rows.length - 1)), c: LAST }; place(); sync(); focus(); }

  /* ── 直す ── mode: type = 打ち始めて書き直す (矢印で隣へ) / edit = 今の文字を残して直す (矢印は文字の中を動く) */
  function open(m, v, i) {   // i = カーソルを置く所 (無ければ最後)
    if (COLS[a.c].k === 'star') return toggleStar();
    mode = m; copied = null; if (v !== undefined) { cell.value = v; cell.setSelectionRange(i ?? v.length, i ?? v.length); } app.opened(cell.value); cell.classList.add('on'); place(); focus(); suggest();
  }
  function close(ok, all) {
    if (!mode) return; const v = cell.value.trim(), k = COLS[a.c].k, r = a.r, l = rows[r]; mode = ''; cell.value = ''; cell.classList.remove('on'); list.hidden = true;
    const e = ok && !all && l && { text: 1, kana: 1, file: 1 }[k] && cellAt(r, a.c); if (e) e.innerHTML = k === 'text' ? app.inline(v) : esc(v);
    if (ok && all) app.mut(() => { for (const x of lines()) put(x, k, v); app.tidy(); });
    else if (ok && (l ? v !== val(l, k) : v)) app.mut(() => { put(ensure(r), k, v); app.tidy(); }); else place();
  }
  // 候補を効かせる範囲。話し方は「、」で区切った最後の 1 つ、セリフは書きかけの（ の中だけ
  function cut() {
    const v = cell.value, k = COLS[a.c].k, p = k === 'text' ? cell.selectionStart : v.length, s = v.slice(0, p); if (k === 'char') return [0, p];
    return k === 'text' && !/[（(][^（()）]*$/.test(s) ? null : [s.search(/[^、。,，・／/→（(]*$/), p];
  }
  function take(li) {
    const [i, j] = cut(), v = cell.value, t = COLS[a.c].k === 'text', shut = /^[）)]/.test(v.slice(j)), w = li.textContent + (t && !shut ? '）' : ''), n = i + w.length + (t && shut ? 1 : 0);
    cell.value = v.slice(0, i) + w + v.slice(j); cell.setSelectionRange(n, n);
  }
  function suggest() {
    const k = COLS[a.c].k, at = mode && ['char', 'style', 'text'].includes(k) && cut(); pick = -1; if (!at) return list.hidden = true;
    const q = cell.value.slice(...at).trim(), had = cell.value.slice(0, at[0]).split(/[、（(]/), all = mode === 'edit' && q === val(rows[a.r], 'char');
    const xs = k === 'char' ? app.S.cast.filter(r => all || r.name !== q && r.name.includes(q)) : [...app.chips(q), ...(k === 'text' && '戻す'.includes(q) ? ['戻す'] : [])].filter(n => n !== q && !had.includes(n)).map(name => ({ name, color: 'inherit' }));
    list.innerHTML = xs.map(r => `<li style="color:${app.tone(r.color)}">${esc(r.name)}</li>`).join(''); list.hidden = !xs.length; if (!xs.length) return; list.scrollTop = 0;
    const y = cell.offsetTop + cell.offsetHeight + 4, up = y + list.offsetHeight > box.scrollTop + box.clientHeight; Object.assign(list.style, { left: cell.style.left, top: px(up ? cell.offsetTop - list.offsetHeight - 4 : y) });
  }
  const toggleStar = () => { const ls = lines(), v = !ls.every(l => l.star); if (ls.length) app.mut(() => ls.forEach(l => l.star = v)); };
  const drop = () => { a = { r: range().r1, c: TEXT }; b = { ...a }; app.remove(); };   // 続けて押しても次の行まで消えないよう、選択は 1 マスに戻す
  function clear() {
    const R = range(); if (whole(R) && R.r1 < rows.length) return drop();
    app.mut(() => { for (const l of lines(R)) for (let c = R.c1; c <= R.c2; c++) put(l, COLS[c].k, ''); app.tidy(); });
  }
  function fill(to, plain = false) {   // 選んだ範囲を、to 行目まで上か下へ写す
    const R = range(), h = R.r2 - R.r1 + 1; if (R.r1 >= rows.length || (to >= R.r1 && to <= R.r2)) return;
    const [f, t] = to > R.r2 ? [R.r2 + 1, to] : [to, R.r1 - 1];
    app.mut(() => { for (let r = f; r <= t; r++) { const s = R.r1 + (((r - R.r1) % h) + h) % h, x = ensure(r); for (let c = R.c1; c <= R.c2; c++) same(rows[s], x, COLS[c].k, plain ? 0 : r - s); } app.tidy(); });
    a = { r: Math.min(R.r1, f), c: R.c1 }; go(Math.max(R.r2, t), R.c2, true);
  }
  function down() {   // Ctrl+D。1 マスだけなら上のマスを写す
    const R = range(); if (R.r1 === R.r2) { if (!R.r1) return; return app.mut(() => { const x = ensure(R.r1); for (let c = R.c1; c <= R.c2; c++) same(rows[R.r1 - 1], x, COLS[c].k); app.tidy(); }); }
    app.mut(() => { for (let r = R.r1 + 1; r <= R.r2; r++) for (let c = R.c1; c <= R.c2; c++) same(rows[R.r1], ensure(r), COLS[c].k); app.tidy(); });
  }
  function insert(after, copy) {
    if (!app.canAdd()) return app.toast('絞り込み中は行を足せない。「すべて」に戻してね');
    const R = range(), src = lines(R), n = copy ? src.length : 1, at = after ? (rows[R.r2] ? no.get(rows[R.r2].id) + 1 : app.S.lines.length) : no.get(rows[R.r1]?.id) ?? app.S.lines.length, r = after ? R.r2 + 1 : R.r1;
    app.mut(() => { for (let i = 0; i < n; i++) { const l = app.newLine(at + i, src[copy ? i : 0]); if (copy) Object.assign(l, { char: src[i].char, text: src[i].text, kana: src[i].kana, style: [...src[i].style], off: [...src[i].off || []], star: src[i].star }); } });
    if (copy) selectRows(r, r + n - 1); else go(r, TEXT);
  }

  /* ── Excel と行き来する ── */
  const quote = s => /[\t\n]|^"/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
  function toText() {   // 全部選んだ時は見出しも付ける。Excel に貼ると、そのまま開き直せる台本になる
    const R = range(), ks = COLS.slice(R.c1, R.c2 + 1), out = lines(R).map(l => ks.map(c => quote(val(l, c.k))));
    if (whole(R) && rows.length > 1 && out.length === rows.length) out.unshift(ks.map(c => c.name));
    return out.map(r => r.join('\t')).join('\r\n');
  }
  function parse(s) {   // Excel が囲みの " を付けるのは、改行やタブを含むマスだけ。そうでない " は中身の文字
    const out = [[]], re = /(?:"((?:[^"]|"")*)"(?=\t|\n|$)|([^\t\n]*))(\t|\n|$)/y; s = s.replace(/\r\n?/g, '\n').replace(/\n$/, '');
    for (let m; (m = re.exec(s));) { out.at(-1).push(m[1] === undefined ? m[2] : /[\t\n]|""/.test(m[1]) ? m[1].replace(/""/g, '"') : `"${m[1]}"`); if (!m[3]) break; if (m[3] === '\n') out.push([]); if (re.lastIndex >= s.length) { out.at(-1).push(''); break; } }
    return out;
  }
  function headOf(cs) { const m = {}; cs.forEach((c, i) => { for (const k in HEAD) if (!(k in m) && HEAD[k].test(c.trim())) { m[k] = i; break; } }); return 'text' in m && Object.keys(m).length > 1 ? m : null; }
  // 「台本」の画面から、行ごと写す・貼る。表の形でなければ null
  const textOf = ls => ls.map(l => COLS.map(c => quote(c.k === 'file' ? l.file : val(l, c.k))).join('\t')).join('\r\n');
  function addRows(src, at) {
    const t = parse(src).filter(x => x.some(v => v.trim())), w = Math.max(0, ...t.map(x => x.length)), head = t[0] && headOf(t[0]), id = w === 8 && t.every(x => /^\d*$/.test(x[0].trim())); let last = '';
    const form = head || (w === COLS.length ? Object.fromEntries(COLS.map((c, i) => [c.k, i])) : w === 7 || id ? Object.fromEntries(Object.entries(FORM).map(([k, i]) => [k, i + (id ? 1 : 0)])) : null); if (!form) return null;
    return (head ? t.slice(1) : t).map((x, i) => {
      const g = k => k in form ? (x[form[k]] ?? '').trim() : ''; last = g('char') || last; const l = app.newLine(at + i, { char: last || app.NARR });
      for (const k of ['file', 'text', 'kana', 'star']) put(l, k, g(k)); put(l, 'style', [g('emo'), g('style')].filter(Boolean).join('、')); return l;
    });
  }
  function paste(src) {
    const t = parse(src), R = range(), w = Math.max(...t.map(x => x.length)), head = headOf(t[0]), had = app.S.lines.length; if (!src.trim()) return;
    const id = w === 8 && t.every(x => /^\d*$/.test(x[0].trim())), form = head || (R.c1 === 0 && (w === 7 || id) ? Object.fromEntries(Object.entries(FORM).map(([k, i]) => [k, i + (id ? 1 : 0)])) : null);
    const data = (head ? t.slice(1) : t).filter(x => !form || x.some(v => v.trim())), H = R.r2 - R.r1 + 1, W = R.c2 - R.c1 + 1;
    const tile = !form && (H > data.length || W > w) && !(H % data.length) && !(W % w), nr = tile ? H : data.length, nc = form ? COLS.length : tile ? W : w;
    const room = app.canAdd() ? nr : Math.min(nr, rows.length - R.r1); let last = '';
    app.mut(() => {
      for (let i = 0; i < room; i++) {
        const l = ensure(R.r1 + i), x = data[i % data.length];
        if (form) {
          const g = k => k in form ? (x[form[k]] ?? '').trim() : undefined; last = g('char') || last;
          if ('char' in form) put(l, 'char', last); for (const k of ['file', 'text', 'kana', 'star']) if (g(k) !== undefined) put(l, k, g(k));
          if ('style' in form || 'emo' in form) put(l, 'style', [g('emo'), g('style')].filter(Boolean).join('、'));
        } else for (let j = 0; j < nc && R.c1 + j <= LAST; j++) put(l, COLS[R.c1 + j].k, x[j % w] ?? '');
      }
      app.tidy();
    });
    a = { r: R.r1, c: form ? 0 : R.c1 }; go(R.r1 + room - 1, form ? LAST : R.c1 + nc - 1, true);
    const add = app.S.lines.length - had, over = form ? 0 : Math.max(0, R.c1 + nc - 1 - LAST);
    app.toast([`${room} 行に貼った`, add && `（${add} 行を足した）`, nr > room && `。絞り込み中なので、残り ${nr - room} 行は入れていない`, over && `。右にはみ出した ${over} 列は入れていない`].filter(Boolean).join(''));
  }

  /* ── キー ── */
  function key(e) {
    if (e.isComposing || e.keyCode === 229) return; const k = e.key, ctl = e.ctrlKey || e.metaKey, sh = e.shiftKey, arrow = { ArrowDown: [1, 0], ArrowUp: [-1, 0], ArrowLeft: [0, -1], ArrowRight: [0, 1] }[k];
    const done = () => { e.preventDefault(); e.stopPropagation(); };
    const tab = () => { tabFrom ??= a.c; const s = tabFrom; if (!sh && a.c === LAST) go(a.r + 1, 0); else if (sh && !a.c) go(a.r - 1, LAST); else go(a.r, a.c + (sh ? -1 : 1)); tabFrom = s; };
    const enter = () => { const c = tabFrom ?? a.c; tabFrom = null; go(a.r + (sh ? -1 : 1), c); };
    if (mode) {
      if (!list.hidden && arrow && arrow[0]) { const ls = [...list.children]; pick = clamp(pick + arrow[0], -1, ls.length - 1); ls.forEach((x, i) => x.classList.toggle('on', i === pick)); ls[pick]?.scrollIntoView({ block: 'nearest' }); return done(); }
      if (pick >= 0 && (k === 'Enter' || k === 'Tab')) { take(list.children[pick]); if (COLS[a.c].k === 'text') { suggest(); return done(); } }
      if (ctl && e.code === 'KeyE') { close(true); app.leave(); return done(); }
      if (ctl && e.code === 'KeyD') return done();   // ブラウザのブックマークを開かせない
      if (k === 'Escape') { close(false); app.forget(); return done(); }
      if (k === 'Enter' && ctl) { close(true, true); return done(); }
      if (k === 'Enter' && !e.altKey) { close(true); enter(); return done(); }
      if (k === 'Tab') { close(true); tab(); return done(); }
      if (mode === 'type' && arrow && !sh && !ctl) { close(true); tabFrom = null; go(a.r + arrow[0], a.c + arrow[1]); return done(); }
      return;
    }
    if (e.altKey && (k === 'ArrowLeft' || k === 'ArrowRight')) return;   // ブラウザの「戻る・進む」
    const p = sh ? b : a, end = rows.length - 1;
    if (k === 'Escape' && $('#pop').matches(':popover-open')) return;
    if (k === 'ArrowDown' && e.altKey) open('edit', val(rows[a.r], COLS[a.c].k));
    else if (arrow) { tabFrom = null; if (ctl) go(arrow[0] ? arrow[0] > 0 ? end : 0 : p.r, arrow[1] ? arrow[1] > 0 ? LAST : 0 : p.c, sh); else go(p.r + arrow[0], p.c + arrow[1], sh); }
    else if (k === 'Tab') tab(); else if (k === 'Enter') ctl ? app.makeAll() : enter();
    else if (k === 'F2') open('edit', val(rows[a.r], COLS[a.c].k)); else if (k === 'Backspace') open('type', ''); else if (k === 'Delete') clear();
    else if (k === 'Home') go(ctl ? 0 : p.r, 0, sh); else if (k === 'End') go(ctl ? end : p.r, LAST, sh);
    else if (k === 'PageDown' || k === 'PageUp') go(p.r + (k === 'PageDown' ? 1 : -1) * Math.max(1, Math.floor(box.clientHeight / 34) - 2), p.c, sh);
    else if (ctl && e.code === 'KeyA') selectRows(0, end); else if (ctl && e.code === 'KeyD') down(); else if (ctl && e.code === 'KeyE') app.leave();
    else if (ctl && e.code === 'KeyZ') sh ? app.redo() : app.undo(); else if (ctl && e.code === 'KeyY') app.redo();
    else if (k === 'Insert') insert(true); else if (k === 'F9') rows[a.r] && app.toggle(rows[a.r]); else if (k === ' ' && COLS[a.c].k === 'star') toggleStar();
    else if (k === 'Escape') { copied = null; app.halt(); place(); } else return;
    done();
  }
  cell.addEventListener('keydown', key);
  cell.addEventListener('compositionstart', () => { if (!mode && COLS[a.c].k !== 'star') open('type'); });
  cell.addEventListener('input', () => { if (!mode) { if (COLS[a.c].k === 'star') { cell.value = ''; return toggleStar(); } open('type'); } else suggest(); });
  cell.addEventListener('blur', () => { if (document.hasFocus()) close(true); });
  cell.addEventListener('paste', e => { if (mode) return; e.preventDefault(); paste(e.clipboardData.getData('text/plain')); });
  for (const ev of ['copy', 'cut']) cell.addEventListener(ev, e => { if (mode) return; e.preventDefault(); if (!lines().length) return; e.clipboardData.setData('text/plain', toText()); if (ev === 'cut') return clear(); copied = range(); place(); });

  /* ── マウス ── */
  function hit(x, y) {   // 画面の座標 → マス。枠の外は一番近い所
    const B = box.getBoundingClientRect(), hd = heads[0].parentNode.offsetHeight, e = document.elementsFromPoint(clamp(x, B.left + 2, B.left + box.clientWidth - 2), clamp(y, B.top + hd + 1, B.top + box.clientHeight - 2)).map(q => q.closest('.gbody>.gr')).find(Boolean);
    const c = heads.findIndex(h => x < h.getBoundingClientRect().right); return { r: e ? [...body.children].indexOf(e) : y < B.top + hd ? 0 : total() - 1, c: c < 0 ? LAST : c };
  }
  let mx = 0, my = 0, timer;
  function dragging() {
    const h = hit(mx, my), R = range();
    if (drag === 'cell') go(h.r, h.c, true, true); else if (drag === 'row') { b = { r: clamp(h.r, 0, Math.max(0, rows.length - 1)), c: LAST }; place(); sync(); }
    else if (drag.fill && (drag.far ||= Math.hypot(mx - drag.x, my - drag.y) > 5)) { drag.to = clamp(h.r, 0, total() - 1); lay(eCopy, rect({ ...R, r1: Math.min(R.r1, drag.to), r2: Math.max(R.r2, drag.to) })); }
  }
  function start(e, what) {
    drag = what; mx = e.clientX; my = e.clientY; clearInterval(timer);
    timer = setInterval(() => { const B = box.getBoundingClientRect(), dy = my > B.bottom - 10 ? 16 : my < B.top + 26 ? -16 : 0, dx = mx > B.right - 10 ? 16 : mx < B.left + 40 && what !== 'row' ? -16 : 0; if (dx || dy) { box.scrollBy(dx, dy); dragging(); } }, 30);
  }
  addEventListener('pointermove', e => { if (!drag) return; mx = e.clientX; my = e.clientY; dragging(); });
  addEventListener('pointerup', () => { if (!drag) return; const d = drag; drag = null; clearInterval(timer); if (d.fill) { lay(eCopy, null); if (d.to !== undefined) fill(d.to); } });
  box.addEventListener('pointerdown', e => {
    if (e.button || e.target === cell || e.target.closest('.rz')) return; const at = q => e.target.closest(q);
    if (at('.glist')) { const x = at('li'); if (x) { take(x); COLS[a.c].k === 'text' ? suggest() : close(true); } return; }
    if (at('.gfill')) return start(e, { fill: true, x: e.clientX, y: e.clientY });
    const h = at('.gh'), r = at('.gbody>.gr'); if (mode) close(true); tabFrom = null;
    if (h) { a = { r: 0, c: +h.dataset.c }; b = { r: Math.max(0, rows.length - 1), c: a.c }; return place(), sync(), focus(); }
    if (at('.ghead .gn')) return selectRows(0, rows.length - 1);
    if (!r) return; const i = [...body.children].indexOf(r), p = hit(e.clientX, e.clientY);
    if (at('button')) { if (i !== a.r || range().r1 !== range().r2) go(i, p.c); return; }
    if (at('.gn')) { if (i >= rows.length) return go(i, TEXT); if (!e.shiftKey) a = { r: i, c: 0 }; selectRows(e.shiftKey ? a.r : i, i); return start(e, 'row'); }
    go(i, at('.gs') ? a.c : p.c, e.shiftKey); start(e, 'cell');
  });
  // フォーカスは入力欄 (#cell) から動かさない
  box.addEventListener('mousedown', e => { if (e.target !== cell && e.target !== box) e.preventDefault(); });
  box.addEventListener('click', e => {
    const r = e.target.closest('.gbody>.gr'), l = r && byId(+r.dataset.id); if (!l) return;
    if (e.target.closest('.play')) app.toggle(l); else if (e.target.closest('.gd')) app.rolePop(e.target.closest('.gd'), l); else if (e.target.closest('.gv')) app.voicePop(e.target.closest('.gv'), app.roleOf(l)); else if (e.target.closest('.gstar')) app.mut(() => { l.star = !l.star; });
  });
  const byId = id => rows.find(l => l.id === id);
  box.addEventListener('dblclick', e => { if (e.target.closest('.gfill')) return fill(rows.length - 1); if (e.target.closest('.gc') && !e.target.closest('button')) open('edit', val(rows[a.r], COLS[a.c].k), COLS[a.c].k === 'text' ? app.pointAt(cellAt(a.r, a.c), e.clientX, e.clientY) ?? undefined : undefined); });
  box.addEventListener('contextmenu', e => {
    const byKey = e.target === cell, r = byKey || e.target.closest('.gbody>.gr'); if (!r || mode) return; e.preventDefault(); const R = range(), q = cell.getBoundingClientRect(), [x, y] = byKey ? [q.left + 12, q.bottom] : [e.clientX, e.clientY];
    if (!byKey) { const p = hit(x, y), num = e.target.closest('.gn'); if (p.r < R.r1 || p.r > R.r2 || !num && !e.target.closest('.gs') && (p.c < R.c1 || p.c > R.c2)) num && p.r < rows.length ? selectRows(p.r, p.r) : go(p.r, p.c); }
    const ls = lines(), add = app.canAdd(), n = ls.length > 1 ? `選んだ ${ls.length} 行` : 'この行', left = ls.filter(app.todo).length;
    app.menu(x, y, [
      ls.length === 1 && ['聞く', 'F9', () => app.toggle(ls[0])], left > 0 && ls.length > 1 && [`まだの ${left} 行を作る`, '', () => app.makeSome(ls.filter(app.todo))], ls.length > 0 && ['録り直す', '', () => app.retake(1)], ls.length > 0 && [ls.every(app.flagged) ? '直す印を外す' : '直す印を付ける', '', () => app.mut(() => app.setFlag(ls, !ls.every(app.flagged)))], null,
      add && ['上に行を足す', '', () => insert(false)], add && ['下に行を足す', 'Insert', () => insert(true)], add && ls.length > 0 && [`${n}を複製`, '', () => insert(true, true)], ls.length > 0 && [`${n}を消す`, '', drop], null,
      ['上のマスを写す', 'Ctrl+D', down], ls.some(l => l.file) && ['ファイル名を自動に戻す', '', () => app.mut(() => ls.forEach(l => l.file = ''))],
    ].filter(x => x !== false));
  });

  /* ── 列の幅 ── */
  let widths = null; try { widths = JSON.parse(localStorage.getItem('sheet.cols')); } catch { }
  function setCols() {
    const ok = widths?.length === COLS.length, c = [...FIX.map(px), ...COLS.map((c, i) => ok ? px(widths[i]) : c.w)];
    wrap.style.setProperty('--cols', c.join(' ')); wrap.style.setProperty('--gmin', px([...FIX, ...COLS.map((c, i) => ok ? widths[i] : c.min)].reduce((s, v) => s + v, 0)));
  }
  box.addEventListener('pointerdown', e => {
    const z = e.target.closest('.rz'); if (!z) return; const i = +z.parentNode.dataset.c, x = e.clientX; const w = heads.map(h => h.offsetWidth), w0 = w[i]; z.setPointerCapture(e.pointerId);
    z.onpointermove = m => { w[i] = Math.max(40, w0 + m.clientX - x); widths = [...w]; setCols(); place(); }; z.onpointerup = () => { z.onpointermove = z.onpointerup = null; localStorage.setItem('sheet.cols', JSON.stringify(widths)); };
  });
  box.addEventListener('dblclick', e => { if (e.target.closest('.rz')) { widths = null; localStorage.removeItem('sheet.cols'); setCols(); place(); } });
  setCols(); new ResizeObserver(() => box.clientWidth && place()).observe(box);

  return {
    draw, drawRow, focus, key, textOf, addRows, commit: () => close(true), editText() { go(a.r, TEXT); open('edit', val(rows[a.r], 'text')); },
    at(id, reset) { const i = rows.findIndex(l => l.id === id); if (i < 0 && id != null && app.S.lines.length) return app.select(id, [id]); if (reset) a = { r: 0, c: TEXT }; shown = ''; go(Math.max(0, i), a.c); },   // 絞り込みで隠れている行なら、マスは動かさない
    resync() { shown = ''; keep(); const ls = lines(); app.select(rows[a.r]?.id ?? null, ls.map(l => l.id), true); },
    show(id) { if (!mode) body.children[rows.findIndex(l => l.id === id)]?.scrollIntoView({ block: 'nearest', behavior: 'smooth' }); },
    voiceBtn: l => $(`.gr[data-id="${l.id}"] .gv`, box),
  };
}
