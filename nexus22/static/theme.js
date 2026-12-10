(() => {
  'use strict';
  const KEY = 'nexus22.theme';
  const allowed = ['light', 'dark', 'system'];
  const media = window.matchMedia('(prefers-color-scheme: dark)');
  function read() {
    try { const value = localStorage.getItem(KEY); return allowed.includes(value) ? value : 'system'; }
    catch { return 'system'; }
  }
  let preference = read();
  const root = document.documentElement;
  let select;
  function apply() {
    root.dataset.nexusTheme = preference === 'system' ? (media.matches ? 'dark' : 'light') : preference;
    root.dataset.nexusPreference = preference;
    if (select) select.value = preference;
  }
  apply(); // Before the first paint; no inline script needed.
  function syncSystem() { if (preference === 'system') apply(); }
  if (media.addEventListener) media.addEventListener('change', syncSystem);
  else media.addListener(syncSystem);
  window.addEventListener('storage', event => {
    if (event.key === KEY || event.key === null) { preference = read(); apply(); }
  });
  function mount() {
    const target = document.querySelector('.mast-inner nav') || document.querySelector('header.top');
    if (!target || document.getElementById('nexus-theme-control')) return;
    const label = document.createElement('label');
    label.className = 'nx-theme-control'; label.id = 'nexus-theme-control';
    const icon = document.createElement('span'); icon.className = 'nx-theme-icon'; icon.setAttribute('aria-hidden', 'true');
    const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    svg.setAttribute('viewBox', '0 0 24 24'); svg.setAttribute('width','19'); svg.setAttribute('height','19');
    svg.setAttribute('fill','none'); svg.setAttribute('stroke','currentColor'); svg.setAttribute('stroke-width','1.7'); svg.setAttribute('stroke-linecap','round');
    const path = document.createElementNS(svg.namespaceURI,'path');
    path.setAttribute('d','M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1.4 1.4m11.2 11.2L19 19M19 5l-1.4 1.4M6.4 17.6 5 19M16 12a4 4 0 1 1-8 0 4 4 0 0 1 8 0Z');
    svg.append(path); icon.append(svg);
    select = document.createElement('select'); select.setAttribute('aria-label','Tema tampilan Nexus22');
    for (const [value, name] of [['light','Light'], ['dark','Dark'], ['system','System']]) {
      const option = document.createElement('option'); option.value = value; option.textContent = name; select.append(option);
    }
    select.addEventListener('change', () => {
      preference = allowed.includes(select.value) ? select.value : 'system';
      try { localStorage.setItem(KEY, preference); } catch { /* session only */ }
      apply();
    });
    label.append(icon, select); target.append(label); apply();
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', mount, {once:true}); else mount();
})();
