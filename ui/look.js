// 見た目 (a = 暗い / c = 明るい)。台本ページと同じ選び方を使う。
// localStorage は専用の窓 (pywebview) を閉じると消えるので、サーバーにも残す
(() => {
  const root = document.documentElement;
  const paint = v => {
    root.dataset.look = v;
    document.body?.classList.toggle('dark', v === 'a');
    document.querySelectorAll('#look button').forEach(b => b.setAttribute('aria-checked', b.dataset.l === v));
  };
  const set = v => { v = v === 'c' ? 'c' : 'a'; localStorage.setItem('look', v); paint(v); };
  paint(localStorage.getItem('look') === 'c' ? 'c' : 'a');
  fetch('/script/api/look').then(r => r.ok ? r.json() : null).then(o => { if (o) set(o.look); }).catch(() => {});
  document.addEventListener('click', e => {
    const b = e.target.closest?.('#look [data-l]');
    if (!b) return;
    set(b.dataset.l);
    fetch('/script/api/look', { method: 'POST', body: JSON.stringify({ look: b.dataset.l }) }).catch(() => {});
  });
  // Gradio は後から画面を作り、暗い / 明るい も自分で決めるので、できたら合わせ直す
  new MutationObserver((_, me) => {
    if (document.querySelector('#look button')) { me.disconnect(); paint(root.dataset.look); setTimeout(() => paint(root.dataset.look), 500); }
  }).observe(root, { childList: true, subtree: true });
})();
