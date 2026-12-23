// ヘルプの検索。mascot.py が画面の JS に埋め込む (tests/test_noa_guide.py は node でこのまま動かす)
// 全角半角・大文字小文字・カタカナひらがなの違いをそろえる
function noaNorm(s) {
  return s.normalize("NFKC").toLowerCase().replace(/[\u30a1-\u30f6]/g, c => String.fromCharCode(c.charCodeAt(0) - 0x60)).replace(/\s+/g, "");
}
// 合う質問を、合う度合いの順に最大 4 件返す。長い言葉・ほかの質問にない言葉ほど重く数える
function noaSearch(faq, query) {
  const q = noaNorm(query), df = {};
  for (const it of faq) for (const k of new Set(it.kw.map(noaNorm))) df[k] = (df[k] || 0) + 1;
  const pair = s => new Set([...s].slice(1).map((c, i) => s[i] + c)), qs = q.replace(/[?!。、・「」]/g, ""), qp = pair(qs);
  // どの質問にも出てくる言い回しは、近さに数えない
  for (const x of ["って", "した", "たい", "する", "して", "には", "ない", "ます", "なが", "がら"]) if (qp.size > 1) qp.delete(x);
  const hit = faq.map(it => {
    const hits = [...new Set(it.kw.map(noaNorm))].filter(k => q.includes(k));
    // 質問文との近さは、キーワードが並んだ時の順番決めに使う
    const nq = noaNorm(it.q).replace(/[?!。、・「」]/g, ""), p = pair(nq), near = qp.size ? [...qp].filter(x => p.has(x)).length / qp.size : 0;
    const words = hits.filter(k => !hits.some(o => o !== k && o.includes(k))).reduce((a, k) => a + k.length / Math.sqrt(df[k]), 0);
    return { it, score: (words ? words + near * 3 : near >= .5 ? near * 3 : 0) + (qs.length > 1 && nq.includes(qs) ? 3 + 6 * qs.length / nq.length : 0) };
  }).filter(h => h.score > 0).sort((a, b) => b.score - a.score);
  return hit.filter(h => h.score >= hit[0].score * .45).slice(0, 4).map(h => h.it);
}
// ノア自身を消そうとしている時だけ (「声を消したい」「アプリを削除」では反応しない)
const noaGoodbye = query => /(のあ|noa(?!tts)|お前|おまえ|ますこっと)(を|の|は|が)?(けす|消す|消し|消去|削除)/.test(noaNorm(query));
