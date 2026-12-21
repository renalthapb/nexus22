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
const priority = total => total >= 13 ? 'SANGAT TINGGI' : total >= 10 ? 'TINGGI' : 'SEDANG'; // sama dengan generate.py
if (typeof module === 'object') module.exports = { severity, priority };
else (() => {
  const main = document.querySelector('main'), key = decodeURIComponent(location.hash.slice(1));
  const status = text => { document.getElementById('status').textContent = text; };
  const bottom = node => node.getBoundingClientRect().bottom;
  const CADANGAN = 5 / 25.4 * 96; // ruang aman 5 mm di atas footer: pemenggalan baris saat cetak bisa sedikit berbeda dari layar
  let dirty = false, stale = false, timer;

  function merge(rest, block) {
    rest.querySelectorAll('[data-flow]').forEach(flow => block.querySelector(`[data-flow="${flow.dataset.flow}"]`).append(...flow.childNodes));
  }

  // Pilih ukuran teks terbesar yang masih muat satu halaman, lalu bagi sisa ruang sebanding dengan tinggi tiap blok.
  function fit(page) {
    const content = page.querySelector('.isi'), blocks = [...content.children];
    if (!blocks.length) return;
    const sheet = page.classList.contains('sampul'), limit = bottom(content) - CADANGAN;
    let scale = sheet ? 1.4 : 1.2;
    const fits = () => { content.style.setProperty('--skala', scale.toFixed(2)); return bottom(blocks.at(-1)) <= limit; };
    while (!fits() && scale > 0.8) scale -= 0.02;
    const flexible = blocks.filter(block => block.matches('.lentur, .sorotan, .daftar'));
    flexible.map(block => block.offsetHeight).forEach((height, i) => { flexible[i].style.flexGrow = height; });
  }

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
    let rest = index === 0 || 'split' in blocks[index].dataset || space > content.clientHeight / 3 ? split(blocks[index], limit) : null;
    const stuck = bottom(blocks[index]) > limit;
    if (rest && index && stuck) { merge(rest, blocks[index]); rest = null; }
    if (index === 0 && stuck) page.classList.add('tumbuh'); // satu paragraf lebih panjang dari satu halaman
    const move = blocks.slice(rest || index === 0 ? index + 1 : index);
    if (rest) move.unshift(rest);
    if (!move.length) return;
    const next = page.cloneNode(true);
    move.forEach(block => { block.style.flexGrow = 0; });
    next.classList.add('lanjutan'); next.classList.remove('tumbuh');
    next.querySelector('.isi').replaceChildren(...move);
    page.after(next); fill(next);
  }

  function join() { // satukan kembali halaman lanjutan
    let first;
    main.querySelectorAll('.page').forEach(page => {
      page.classList.remove('tumbuh');
      if (!page.classList.contains('lanjutan')) { first = page.querySelector('.isi'); return; }
      [...page.querySelector('.isi').children].forEach(block => {
        if (!('lanjutan' in block.dataset)) { first.append(block); return; }
        merge(block, first.lastElementChild);
      });
      page.remove();
    });
  }

  function resize() { // terapkan ukuran pilihan pengguna, relatif terhadap ukuran bawaan kotak
    main.querySelectorAll('[data-ukuran]').forEach(node => {
      const size = element => parseFloat(getComputedStyle(element).fontSize);
      node.style.fontSize = size(node) / size(node.parentElement) * node.dataset.ukuran / 100 + 'em';
    });
  }

  function rank() { // hitung ulang total dan prioritas, lalu urutkan dan nomori isu berdasarkan skor
    join();
    const pages = [...main.querySelectorAll('.page.isu')], find = (tag, id) => main.querySelector(`${tag}[data-isu="${id}"]`);
    const issues = pages.map(page => {
      const id = page.querySelector('.identitas').dataset.isu;
      const total = [...page.querySelectorAll('[data-skor]')].reduce((sum, node) => sum + parseInt(node.textContent, 10), 0);
      return { page, total, row: find('tr', id), card: find('article', id) };
    }).sort((a, b) => b.total - a.total);
    issues.forEach(({ page, total, row, card }, index) => {
      const k = index + 1, label = priority(total), chip = row.querySelector('.chip');
      page.querySelector('[data-total]').textContent = total + ' / 15';
      chip.textContent = `${label} - ${total}`; chip.className = 'chip ' + label.toLowerCase().replace(' ', '-');
      row.cells[0].textContent = k + '.'; page.querySelector('.identitas').id = 'isu-' + k;
      [page, card].forEach(node => { const number = node.querySelector('.nomor'); number.textContent = '#' + k; number.className = 'g nomor n-' + k; });
      [row, card].forEach(node => { node.querySelector('a').setAttribute('href', '#isu-' + k); node.parentElement.append(node); });
      main.lastElementChild.before(page);
    });
  }

  function paginate() {
    stale = false;
    const selection = getSelection(), focus = document.activeElement, scroll = scrollY;
    const caret = selection.rangeCount ? [selection.anchorNode, selection.anchorOffset, selection.focusNode, selection.focusOffset] : null;
    main.querySelectorAll('[style]').forEach(node => node.removeAttribute('style')); // termasuk gaya sisipan browser saat mengedit
    join(); resize();
    [...main.children].forEach(page => { fit(page); fill(page); });
    const long = [...main.querySelectorAll('.lanjutan.isu')].map(page => { while (page.classList.contains('lanjutan')) page = page.previousElementSibling; return page.querySelector('.nomor').textContent; });
    document.getElementById('peringatan').textContent = long.length ? `Isu ${[...new Set(long)].join(', ')} melebihi 1 halaman. Ringkas teksnya.` : '';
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
    const copy = main.cloneNode(true);
    copy.querySelectorAll('[style]').forEach(node => node.removeAttribute('style'));
    try {
      localStorage.setItem(key, JSON.stringify({ title: document.title, body: copy.innerHTML, edited: true }));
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
  main.addEventListener('click', event => {
    const score = event.target.closest('[data-skor]');
    if (!score) return;
    score.textContent = parseInt(score.textContent, 10) % 3 + 1 + ' / 3';
    rank(); paginate(); save();
    score.scrollIntoView({ block: 'center' }); score.focus({ preventScroll: true }); // isu dapat berpindah urutan
  });
  [['kecil', -5], ['besar', 5]].forEach(([id, step]) => {
    const button = document.getElementById(id);
    button.onmousedown = event => event.preventDefault(); // pertahankan kotak yang sedang dipilih
    button.onclick = () => {
      const node = document.activeElement;
      if (!node.isContentEditable) { status('Klik dulu teks yang ingin diubah ukurannya.'); return; }
      const size = Math.min(200, Math.max(60, (Number(node.dataset.ukuran) || 100) + step));
      node.dataset.ukuran = size; paginate(); save(); status(`Ukuran teks kotak ini: ${size}%.`);
    };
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
  // Tunggu font tertanam: mengukur dengan font pengganti membuat teks melewati footer.
  Promise.all(['400 9pt "Nunito Sans"', '700 9pt "Nunito Sans"', '800 9pt "Nunito Sans"', '9pt "Anton Angka"'].map(font => document.fonts.load(font))).then(() => { badge(); paginate(); document.documentElement.dataset.siap = ''; });
})();
