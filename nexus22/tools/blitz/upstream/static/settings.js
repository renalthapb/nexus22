'use strict';

(function attachSettings(root, factory) {
  const api = factory();
  if (typeof module === 'object' && module.exports) module.exports = api;
  if (root) {
    root.CBSettings = api;
    if (typeof document !== 'undefined') {
      const controller = api.init(document);
      if (controller) root.CBSettings.load = controller.load;
    }
  }
})(typeof window !== 'undefined' ? window : globalThis, function createSettings() {
  const DATE_TOKEN = /yyyy|MM|mm|dd/g;
  const ALLOWED_FIELDS = new Set(['date', 'yyyy', 'mm', 'dd', 'edition']);
  const INVALID_FILENAME = /[<>:"/\\|?*\x00-\x1f]/g;

  function validateDateFormat(pattern) {
    if (typeof pattern !== 'string') throw new Error('Format tanggal harus berupa teks.');
    const value = pattern.trim();
    const tokens = value.match(DATE_TOKEN) || [];
    const normalized = tokens.map(token => token === 'MM' || token === 'mm' ? 'mm' : token).sort();
    if (normalized.join('|') !== 'dd|mm|yyyy') {
      throw new Error('Format tanggal harus memuat yyyy, MM/mm, dan dd masing-masing satu kali.');
    }
    const remainder = value.replace(DATE_TOKEN, '');
    if (!/^[-_. ]*$/.test(remainder)) {
      throw new Error('Pemisah format tanggal hanya boleh berupa -, _, titik, atau spasi.');
    }
    if (value.length > 32) throw new Error('Format tanggal terlalu panjang.');
    return value;
  }

  function parseISODate(isoDate) {
    if (typeof isoDate !== 'string' || !/^\d{4}-\d{2}-\d{2}$/.test(isoDate)) {
      throw new Error('Tanggal preview tidak valid.');
    }
    const [year, month, day] = isoDate.split('-').map(Number);
    const value = new Date(Date.UTC(year, month - 1, day));
    if (value.getUTCFullYear() !== year || value.getUTCMonth() !== month - 1 || value.getUTCDate() !== day) {
      throw new Error('Tanggal preview tidak valid.');
    }
    return { year, month, day };
  }

  function formatDate(isoDate, pattern) {
    const { year, month, day } = parseISODate(isoDate);
    const value = validateDateFormat(pattern);
    const replacements = {
      yyyy: String(year).padStart(4, '0'),
      MM: String(month).padStart(2, '0'),
      mm: String(month).padStart(2, '0'),
      dd: String(day).padStart(2, '0'),
    };
    return value.replace(DATE_TOKEN, token => replacements[token]);
  }

  function previewFilename(template, kind, edition, isoDate, dateFormat) {
    const extension = kind === 'docx' ? '.docx' : kind === 'md' || kind === 'markdown' ? '.md' : '';
    if (!extension) throw new Error('Jenis keluaran harus DOCX atau Markdown.');
    if (typeof template !== 'string' || !template.trim() || template.length > 160) {
      throw new Error('Template nama berkas harus berisi 1–160 karakter.');
    }
    const value = template.trim();
    if (!value.toLowerCase().endsWith(extension) || INVALID_FILENAME.test(value) || value.endsWith('.') || value.endsWith(' ')) {
      INVALID_FILENAME.lastIndex = 0;
      throw new Error(`Template nama berkas harus berupa nama file yang aman dan diakhiri ${extension}.`);
    }
    INVALID_FILENAME.lastIndex = 0;
    const fields = [];
    const fieldPattern = /\{([^{}]+)\}/g;
    let match;
    while ((match = fieldPattern.exec(value))) fields.push(match[1]);
    const stripped = value.replace(fieldPattern, '');
    if (/[{}]/.test(stripped)) throw new Error('Kurung placeholder pada template nama berkas tidak valid.');
    const unknown = [...new Set(fields.filter(field => !ALLOWED_FIELDS.has(field)))];
    if (unknown.length) throw new Error('Placeholder tidak dikenal: ' + unknown.join(', ') + '.');
    if (!fields.includes('date') && !['yyyy', 'mm', 'dd'].every(field => fields.includes(field))) {
      throw new Error('Template nama berkas harus menggunakan {date} atau seluruh placeholder {yyyy}, {mm}, dan {dd}.');
    }
    const parts = parseISODate(isoDate);
    const dateText = formatDate(isoDate, dateFormat);
    const safeEdition = String(edition || '').trim().replace(/[^A-Za-z0-9_-]+/g, '-').replace(/^[-_]+|[-_]+$/g, '').slice(0, 40) || 'Draft';
    const output = {
      date: dateText,
      yyyy: String(parts.year).padStart(4, '0'),
      mm: String(parts.month).padStart(2, '0'),
      dd: String(parts.day).padStart(2, '0'),
      edition: safeEdition,
    };
    let filename = value.replace(fieldPattern, (_, field) => output[field]);
    filename = filename.replace(INVALID_FILENAME, '-').trim().replace(/[. ]+$/, '');
    const stem = filename.slice(0, -extension.length).replace(/[. ]+$/, '');
    if (/^(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])$/i.test(stem)) filename = '_' + filename;
    return filename;
  }

  function init(documentRef) {
    const doc = documentRef;
    const byId = id => doc.getElementById(id);
    const view = byId('settingsView');
    if (!view || view.dataset.initialized === '1') return;
    view.dataset.initialized = '1';

    let loaded = false;
    let busy = false;
    let runtime = { model: '', configured: false };
    let previewDate = null;
    const defaults = {
      docx_filename_template: 'Cyber-Blitz_{date}_{edition}.docx',
      markdown_filename_template: 'Cyber-Blitz_Edisi-{edition}_{date}.md',
      date_format: 'yyyy-MM-dd',
      gemini_temperature: 0.2,
      gemini_top_p: 0.9,
    };
    const status = (message, kind = '') => {
      const node = byId('settingsStatus');
      node.textContent = message;
      node.className = 'feed-notice ' + kind;
    };
    const today = () => {
      const now = new Date();
      return `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}-${String(now.getDate()).padStart(2, '0')}`;
    };
    const formValues = () => {
      const temperature = byId('settingsTemperature').value.trim();
      const topP = byId('settingsTopP').value.trim();
      if (!temperature || !topP) throw new Error('Temperature dan Top P wajib diisi.');
      return {
        docx_filename_template: byId('settingsDocxTemplate').value,
        markdown_filename_template: byId('settingsMarkdownTemplate').value,
        date_format: byId('settingsDateFormat').value,
        gemini_temperature: Number(temperature),
        gemini_top_p: Number(topP),
      };
    };
    const preview = () => {
      const values = formValues();
      const date = previewDate || today();
      const edition = byId('settingsPreviewEdition').value || '245';
      try {
        byId('settingsDocxPreview').textContent = previewFilename(values.docx_filename_template, 'docx', edition, date, values.date_format);
        byId('settingsMarkdownPreview').textContent = previewFilename(values.markdown_filename_template, 'md', edition, date, values.date_format);
        byId('settingsPreviewError').textContent = '';
      } catch (error) {
        byId('settingsPreviewError').textContent = error.message;
      }
    };
    const setBusy = value => {
      busy = value;
      byId('settingsSave').disabled = busy;
      byId('settingsReset').disabled = busy;
    };
    const request = async (path, body) => {
      const response = await fetch(path, body === undefined ? {} : {
        method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body),
      });
      let data;
      try { data = await response.json(); } catch (error) { throw new Error('Respons server pengaturan tidak valid.'); }
      if (!response.ok) throw new Error(data.error || `Permintaan gagal (${response.status}).`);
      return data;
    };
    const apply = data => {
      const values = { ...defaults, ...(data.settings || {}) };
      byId('settingsDocxTemplate').value = values.docx_filename_template;
      byId('settingsMarkdownTemplate').value = values.markdown_filename_template;
      byId('settingsDateFormat').value = values.date_format;
      byId('settingsTemperature').value = values.gemini_temperature;
      byId('settingsTopP').value = values.gemini_top_p;
      runtime = data.runtime || runtime;
      if (typeof runtime.preview_date === 'string') previewDate = runtime.preview_date;
      byId('settingsGeminiModel').textContent = runtime.model || 'Tidak diketahui';
      byId('settingsGeminiKey').textContent = runtime.configured ? 'API key tersedia di server' : 'GEMINI_API_KEY belum diatur';
      byId('settingsGeminiKey').className = runtime.configured ? 'setting-status good' : 'setting-status warning';
      preview();
    };

    async function load(force = false) {
      if (busy || (loaded && !force)) return;
      setBusy(true);
      status('Memuat pengaturan aplikasi...');
      try {
        apply(await request('./api/settings'));
        loaded = true;
        status('Pengaturan global berhasil dimuat.', 'ok');
      } catch (error) {
        status(error.message, 'error');
      } finally {
        setBusy(false);
      }
    }

    byId('settingsForm').addEventListener('input', preview);
    byId('settingsPreviewEdition').addEventListener('input', preview);
    byId('settingsSave').addEventListener('click', async () => {
      if (busy) return;
      setBusy(true);
      status('Menyimpan pengaturan...');
      try {
        const data = await request('./api/settings/save', formValues());
        apply(data);
        loaded = true;
        status('Pengaturan berhasil disimpan dan berlaku untuk seluruh perangkat.', 'ok');
      } catch (error) {
        status(error.message, 'error');
      } finally {
        setBusy(false);
      }
    });
    byId('settingsReset').addEventListener('click', async () => {
      const confirmAction = doc.defaultView && typeof doc.defaultView.confirm === 'function' ? doc.defaultView.confirm.bind(doc.defaultView) : () => true;
      if (busy || !confirmAction('Kembalikan seluruh pengaturan ke nilai default?')) return;
      setBusy(true);
      status('Mengembalikan pengaturan default...');
      try {
        apply(await request('./api/settings/reset', {}));
        loaded = true;
        status('Pengaturan default berhasil dipulihkan.', 'ok');
      } catch (error) {
        status(error.message, 'error');
      } finally {
        setBusy(false);
      }
    });
    const dialog = byId('templateDialog'), editor = byId('templateEditor');
    let documentName = null, documentBusy = false;
    const documentStatus = message => { byId('templateDialogStatus').textContent = message; };
    const setDocumentBusy = value => {
      documentBusy = value; editor.readOnly = value;
      byId('templateSave').disabled = value || !documentName;
      byId('templateCancel').disabled = value;
    };
    if (dialog) {
      const names = {template:'template.md',prompt:'prompt_ai.md',example:'contoh.md'};
      doc.querySelectorAll('[data-edit-document]').forEach(button => button.addEventListener('click', async () => {
        if (documentBusy || dialog.open) return;
        const name = button.dataset.editDocument;
        if (!Object.hasOwn(names, name)) return;
        documentName = null; editor.value = ''; byId('templateDialogTitle').textContent = 'Edit ' + names[name];
        documentStatus('Memuat isi Markdown...'); setDocumentBusy(true); dialog.showModal();
        try {
          const response = await fetch('./api/' + name, {cache:'no-store'});
          if (!response.ok) throw new Error('Gagal memuat template.');
          editor.value = await response.text(); documentName = name; documentStatus('');
        } catch (error) { documentStatus(error.message); }
        finally { setDocumentBusy(false); }
      }));
      byId('templateCancel').addEventListener('click', () => { if (!documentBusy) dialog.close(); });
      dialog.addEventListener('cancel', event => { if (documentBusy) event.preventDefault(); });
      byId('templateSave').addEventListener('click', async () => {
        if (!documentName || documentBusy) return;
        setDocumentBusy(true); documentStatus('Menyimpan...');
        try {
          await request('./api/settings/document', {name:documentName, content:editor.value});
          dialog.close(); status('Template berhasil disimpan.', 'ok');
          doc.defaultView.dispatchEvent(new Event('cb:documents-changed'));
        } catch (error) { documentStatus(error.message); }
        finally { setDocumentBusy(false); }
      });
    }
    return { load, preview };
  }

  return { validateDateFormat, formatDate, previewFilename, init };
});
