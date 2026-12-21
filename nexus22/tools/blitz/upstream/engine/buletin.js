'use strict';
/* Editor buletin: menata halaman A4, menyimpan editan, mengunduh HTML, dan mencetak ke PDF. */
function severity(text) {
  // Buang nomor versi CVSS dan vektor agar tidak terbaca sebagai skor.
  const clean = text.replace(/,(?=\d)/g, '.').replace(/CVSS:\d\S*/gi, ' ')
    .replace(/(?:\bv|\bversi|\bCVSS)\s*(?:2\.0|3\.0|3\.1|4\.0|[234](?![.\d]))/gi, ' ').replace(/\((?:2\.0|3\.0|3\.1|4\.0)\)/g, ' ').replace(/\/\s*10(?:\.0)?/g, ' ');
  const decimals = clean.match(/(?<![\d.])(?:10|\d)\.\d(?![\d.]*\d)/g) || clean.match(/^\s*(?:10|\d)(?!\d)/) || [];
  const score = Math.max(...decimals.map(Number)); // beberapa CVE: pakai skor tertinggi
  return !(score > 0 && score <= 10) ? null : score >= 9 ? 'KRITIS' : score >= 7 ? 'TINGGI' : score >= 4 ? 'SEDANG' : 'RENDAH';
}
if (typeof module === 'object') module.exports = { severity };
else (() => {
  const main = document.querySelector('main'), key = decodeURIComponent(location.hash.slice(1));
  const status = text => { document.getElementById('status').textContent = text; };
  const bottom = node => node.getBoundingClientRect().bottom;
  let dirty = false, stale = false, timer;

  function split(block, limit) {
    const rest = block.cloneNode(true), moved = new Map();
    rest.dataset.lanjutan = ''; rest.removeAttribute('id');
    const flows = [...block.querySelectorAll('[data-flow]')], targets = [...rest.querySelectorAll('[data-flow]')];
    targets.forEach(node => node.replaceChildren());
    while (bottom(block) > limit) {
      const from = flows.filter(f => f.children.length > 1).sort((a, b) => bottom(b.lastElementChild) - bottom(a.lastElementChild))[0];
      if (!from) break;
      const to = targets[flows.indexOf(from)];
      to.prepend(from.lastElementChild); moved.set(to, true);
    }
    if (!moved.size) return null;
    rest.querySelectorAll('.kolom').forEach(col => { if (!targets.some(t => moved.has(t) && col.contains(t))) col.remove(); });
    return rest;
  }

  function fill(page) {
    const content = page.querySelector('.isi'), limit = bottom(content) + 1, blocks = [...content.children];
    const index = blocks.findIndex(block => bottom(block) > limit);
    if (index < 0) return;
    // Potong isi blok bila wajib, atau bila memindahkannya utuh menyisakan lebih dari sepertiga halaman.
    const space = limit - blocks[index].getBoundingClientRect().top;
    const rest = index === 0 || 'split' in blocks[index].dataset || space > content.clientHeight / 3 ? split(blocks[index], limit) : null;
    if (index === 0 && !rest) page.classList.add('tumbuh'); // satu paragraf lebih panjang dari satu halaman
    const move = blocks.slice(rest || index === 0 ? index + 1 : index);
    if (rest) move.unshift(rest);
    if (!move.length) return;
    const next = page.cloneNode(true);
    next.classList.add('lanjutan'); next.classList.remove('tumbuh');
    next.querySelector('.isi').replaceChildren(...move);
    page.after(next); fill(next);
  }

  function paginate() {
    stale = false;
    const selection = getSelection(), focus = document.activeElement, scroll = scrollY;
    const caret = selection.rangeCount ? [selection.anchorNode, selection.anchorOffset, selection.focusNode, selection.focusOffset] : null;
    let first;
    main.querySelectorAll('.page').forEach(page => { // satukan kembali halaman lanjutan
      page.classList.remove('tumbuh');
      if (!page.classList.contains('lanjutan')) { first = page.querySelector('.isi'); return; }
      [...page.querySelector('.isi').children].forEach(block => {
        if (!('lanjutan' in block.dataset)) { first.append(block); return; }
        block.querySelectorAll('[data-flow]').forEach(flow => first.lastElementChild.querySelector(`[data-flow="${flow.dataset.flow}"]`).append(...flow.childNodes));
      });
      page.remove();
    });
    [...main.children].forEach(fill);
    if (caret && focus.isContentEditable) {
      const host = (caret[0].nodeType === 1 ? caret[0] : caret[0].parentElement)?.closest('[contenteditable]');
      if (host?.isConnected) { host.focus({ preventScroll: true }); selection.setBaseAndExtent(...caret); }
    }
    scrollTo(0, scroll);
  }

  function badge() {
    main.querySelectorAll('[data-cvss]').forEach(cell => {
      const label = severity(cell.textContent), title = cell.previousElementSibling;
      title.querySelector('.chip')?.remove();
      if (!label) return;
      const chip = document.createElement('span');
      chip.className = 'chip ' + label.toLowerCase(); chip.textContent = label; title.append(chip);
    });
  }

  function save() {
    if (!key) { status('Ada perubahan. Klik Unduh HTML untuk menyimpannya.'); return; }
    try {
      localStorage.setItem(key, JSON.stringify({ title: document.title, body: main.innerHTML, edited: true }));
      dirty = false; status('Editan tersimpan di browser ini.');
    } catch (error) { status('Penyimpanan browser gagal. Unduh HTML agar editan tidak hilang.'); }
  }

  if (key) {
    const saved = JSON.parse(localStorage.getItem(key) || 'null');
    if (saved) { document.title = saved.title; main.innerHTML = saved.body; }
    else status('Buletin tidak ditemukan di browser ini. Buat ulang dari Generator.');
  }
  main.addEventListener('input', event => {
    dirty = stale = true;
    const name = event.target.dataset.sync;
    if (name) main.querySelectorAll(`[data-sync="${name}"]`).forEach(node => { if (node !== event.target) node.innerHTML = event.target.innerHTML; });
    if ('cvss' in event.target.dataset) badge();
    clearTimeout(timer);
    timer = setTimeout(() => {
      const content = event.target.closest('.isi');
      if (content && [...content.children].some(block => bottom(block) > bottom(content) + 1)) paginate();
      save();
    }, 400);
  });
  main.addEventListener('focusout', () => setTimeout(() => { if (stale) paginate(); }));
  main.addEventListener('paste', event => { event.preventDefault(); document.execCommand('insertText', false, event.clipboardData.getData('text/plain')); });
  main.addEventListener('drop', event => event.preventDefault());
  addEventListener('beforeunload', event => { if (dirty) event.preventDefault(); });
  addEventListener('beforeprint', paginate);
  document.getElementById('cetak').onclick = () => print();
  document.getElementById('unduh').onclick = () => {
    const link = document.createElement('a');
    link.href = URL.createObjectURL(new Blob(['<!doctype html>\n' + document.documentElement.outerHTML], { type: 'text/html' }));
    link.download = document.title + '.html'; link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 1000);
    dirty = false; status('HTML diunduh.');
  };
  document.fonts.ready.then(() => { badge(); paginate(); document.documentElement.dataset.siap = ''; });
})();
