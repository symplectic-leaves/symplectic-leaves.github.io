/* Photographs: one season at a time, and a large view with the arrow keys */
(() => {
  const all = [...document.querySelectorAll('.photos a')], shown = () => all.filter((a) => !a.hidden);
  document.querySelectorAll('.filter button').forEach((b) => b.addEventListener('click', () => {
    document.querySelectorAll('.filter button').forEach((x) => x.setAttribute('aria-pressed', x === b));
    all.forEach((a) => { a.hidden = !!b.dataset.s && a.dataset.season !== b.dataset.s; });
  }));
  const d = document.createElement('dialog'); d.setAttribute('aria-label', 'Photograph');
  d.innerHTML = '<figure><img alt=""><figcaption></figcaption></figure><button class="prev" aria-label="Previous">‹</button><button class="next" aria-label="Next">›</button><button class="close">Close</button>';
  document.body.append(d); let i = 0;
  const show = (k) => { const l = shown(); i = (k + l.length) % l.length; const a = l[i], im = d.querySelector('img'); im.src = a.href; im.alt = a.firstChild.alt; d.querySelector('figcaption').textContent = a.dataset.note; };
  all.forEach((a) => a.addEventListener('click', (e) => { if (e.metaKey || e.ctrlKey || e.shiftKey) return; e.preventDefault(); show(shown().indexOf(a)); d.showModal(); }));
  d.querySelector('.prev').onclick = () => show(i - 1); d.querySelector('.next').onclick = () => show(i + 1); d.querySelector('.close').onclick = () => d.close();
  d.addEventListener('click', (e) => { if (e.target.tagName === 'FIGURE') d.close(); });
  d.addEventListener('keydown', (e) => { if (e.key === 'ArrowLeft') show(i - 1); if (e.key === 'ArrowRight') show(i + 1); });
})();
