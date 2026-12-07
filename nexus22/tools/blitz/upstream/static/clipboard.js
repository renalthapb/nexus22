'use strict';

(() => {
  function requestId() {
    // randomUUID() is restricted to secure contexts in some browsers. getRandomValues()
    // remains available on more origins; Math.random is a last-resort compatibility path.
    if (window.crypto && typeof window.crypto.randomUUID === 'function') {
      try {
        return window.crypto.randomUUID();
      } catch (error) {
        // Fall through to the UUID v4 compatibility generator.
      }
    }

    const bytes = new Uint8Array(16);
    let filled = false;
    if (window.crypto && typeof window.crypto.getRandomValues === 'function') {
      try {
        window.crypto.getRandomValues(bytes);
        filled = true;
      } catch (error) {
        // Some restricted browser contexts expose but reject Web Crypto methods.
      }
    }
    if (!filled) {
      for (let i = 0; i < bytes.length; i += 1) {
        bytes[i] = Math.floor(Math.random() * 256);
      }
    }

    // RFC 4122 UUID v4: the backend canonicalizes this with uuid.UUID().
    bytes[6] = (bytes[6] & 0x0f) | 0x40;
    bytes[8] = (bytes[8] & 0x3f) | 0x80;
    const hex = Array.from(bytes, value => value.toString(16).padStart(2, '0')).join('');
    return `${hex.slice(0, 8)}-${hex.slice(8, 12)}-${hex.slice(12, 16)}-${hex.slice(16, 20)}-${hex.slice(20)}`;
  }

  function legacyCopy(text) {
    const active = document.activeElement;
    const field = document.createElement('textarea');
    field.value = String(text);
    field.setAttribute('readonly', '');
    field.setAttribute('aria-hidden', 'true');
    field.className = 'clipboard-copy-buffer';
    document.body.append(field);

    let copied = false;
    try {
      field.focus({ preventScroll: true });
      field.select();
      field.setSelectionRange(0, field.value.length);
      copied = typeof document.execCommand === 'function' && document.execCommand('copy') === true;
    } catch (error) {
      copied = false;
    } finally {
      field.remove();
      if (active && typeof active.focus === 'function') {
        try { active.focus({ preventScroll: true }); } catch (error) { /* no-op */ }
      }
    }
    return copied;
  }

  async function copy(text) {
    const value = String(text ?? '');
    if (!value) return { ok: false, reason: 'empty' };

    // Run synchronously during the click gesture. This also works in many HTTP/LAN
    // contexts where navigator.clipboard is unavailable because the origin is not secure.
    if (legacyCopy(value)) return { ok: true, method: 'execCommand' };

    // Clipboard API is preferred when available (normally HTTPS or localhost).
    if (navigator.clipboard && typeof navigator.clipboard.writeText === 'function') {
      try {
        await navigator.clipboard.writeText(value);
        return { ok: true, method: 'clipboard' };
      } catch (error) {
        return { ok: false, reason: 'permission-denied', error };
      }
    }
    return { ok: false, reason: 'unavailable' };
  }

  function showManual(text, options = {}) {
    const value = String(text ?? '');
    const previous = document.getElementById('clipboardFallback');
    if (previous) previous.remove();

    const overlay = document.createElement('div');
    overlay.id = 'clipboardFallback';
    overlay.className = 'clipboard-overlay';
    overlay.setAttribute('role', 'presentation');

    const dialog = document.createElement('section');
    dialog.className = 'clipboard-dialog';
    dialog.setAttribute('role', 'dialog');
    dialog.setAttribute('aria-modal', 'true');
    dialog.setAttribute('aria-labelledby', 'clipboardFallbackTitle');

    const title = document.createElement('h2');
    title.id = 'clipboardFallbackTitle';
    title.textContent = options.title || 'Salin teks secara manual';

    const description = document.createElement('p');
    description.className = 'clipboard-description';
    description.textContent = options.description ||
      'Browser tidak memberikan akses penyalinan otomatis. Klik Pilih semua teks, lalu tekan Ctrl+C (Windows/Linux) atau Cmd+C (macOS).';

    const field = document.createElement('textarea');
    field.className = 'clipboard-manual-text';
    field.value = value;
    field.readOnly = true;
    field.spellcheck = false;
    field.setAttribute('aria-label', 'Teks yang akan disalin');

    const status = document.createElement('p');
    status.className = 'clipboard-status';
    status.setAttribute('aria-live', 'polite');
    status.textContent = 'Teks siap dipilih.';

    const actions = document.createElement('div');
    actions.className = 'clipboard-actions';

    const selectButton = document.createElement('button');
    selectButton.type = 'button';
    selectButton.className = 'btn';
    selectButton.textContent = 'Pilih semua teks';

    const retryButton = document.createElement('button');
    retryButton.type = 'button';
    retryButton.className = 'btn';
    retryButton.textContent = 'Coba salin otomatis lagi';

    const closeButton = document.createElement('button');
    closeButton.type = 'button';
    closeButton.className = 'btn';
    closeButton.textContent = 'Tutup';

    const confirmButton = document.createElement('button');
    confirmButton.type = 'button';
    confirmButton.className = 'btn primary';
    confirmButton.textContent = options.confirmLabel || 'Saya sudah menyalin';
    confirmButton.hidden = typeof options.onConfirm !== 'function';

    const active = document.activeElement;
    let closed = false;
    const selectAll = () => {
      field.focus({ preventScroll: true });
      field.select();
      field.setSelectionRange(0, field.value.length);
      status.textContent = 'Seluruh teks telah dipilih. Tekan Ctrl+C atau Cmd+C untuk menyalin.';
    };
    const close = () => {
      if (closed) return;
      closed = true;
      document.removeEventListener('keydown', onKeyDown);
      overlay.remove();
      if (active && typeof active.focus === 'function') {
        try { active.focus({ preventScroll: true }); } catch (error) { /* no-op */ }
      }
    };
    const confirm = async () => {
      close();
      if (typeof options.onConfirm === 'function') await options.onConfirm();
    };
    const onKeyDown = event => {
      if (event.key === 'Escape') close();
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'a' && document.activeElement === field) {
        event.preventDefault();
        selectAll();
      }
    };

    selectButton.addEventListener('click', selectAll);
    retryButton.addEventListener('click', async () => {
      retryButton.disabled = true;
      const result = await copy(value);
      retryButton.disabled = false;
      if (result.ok) {
        status.textContent = 'Penyalinan otomatis berhasil.';
        await confirm();
      } else {
        selectAll();
        status.textContent = 'Penyalinan otomatis masih tidak tersedia. Gunakan Ctrl+C atau Cmd+C.';
      }
    });
    closeButton.addEventListener('click', close);
    confirmButton.addEventListener('click', confirm);

    actions.append(selectButton, retryButton, closeButton);
    if (typeof options.onConfirm === 'function') actions.append(confirmButton);
    dialog.append(title, description, field, status, actions);
    overlay.append(dialog);
    document.body.append(overlay);
    document.addEventListener('keydown', onKeyDown);
    selectAll();
    return { close, selectAll };
  }

  window.CBClipboard = { copy, showManual, requestId };
})();
