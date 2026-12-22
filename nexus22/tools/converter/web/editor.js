import { downloadLink, readResponse, showStatus } from "/static/shared.js";
const $ = id => document.getElementById(id);
let config, revision = 0, busy = false, urls = [], markdownName = "", request = null, ticker = null, tickStart = 0;
const presetMeta = {fast:["FAST","Speed first"],balanced:["BAL","Recommended"],scanned:["OCR","Full page OCR"],accurate:["HQ","Precision first"],vision:["AI","Vision model"],custom:["CFG","Server defaults"]};
const formatIcons = {md:"MD",json:"{ }",yaml:"YML",html:"< >",html_split_page:"HTML",text:"TXT",doctags:"TAG",doclang:"XML",dclx:"ZIP",chunks:"RAG",latex:"TEX"};
function choices(parent, list, name, type, selected) {
  parent.replaceChildren();
  for (const item of list) {
    const preset = name === "preset";
    const label = document.createElement("label"); label.className = "dc-choice " + (preset ? "dc-preset" : "dc-output");
    const input = document.createElement("input");
    Object.assign(input, {type, name, value:item.id, checked:selected.includes(item.id)});
    const top = document.createElement("span"), symbol = document.createElement("span"), mark = document.createElement("span");
    top.className="dc-choice-top"; symbol.className="dc-symbol"; mark.className="dc-mark";
    symbol.textContent=preset ? (presetMeta[item.id]?.[0] || "PDF") : (formatIcons[item.id] || "FILE");
    mark.textContent="✓"; top.setAttribute("aria-hidden","true"); top.append(symbol,mark);
    const text = document.createElement("span"), title = document.createElement("strong"), detail = document.createElement("small");
    text.className="dc-copy"; title.textContent = item.label; detail.textContent = item.description || item.extension || "";
    text.append(title, detail); label.append(input,top,text);
    if(preset && presetMeta[item.id]) { const tag=document.createElement("span"); tag.className="dc-tag"; tag.textContent=presetMeta[item.id][1]; label.append(tag); }
    parent.append(label);
  }
}
function update() {
  const files = [...$("file").files], names = files.map(f => f.name.toLowerCase());
  const batch = files.length > 1;
  // With several files, PDF options apply as long as one of them is a PDF.
  const txt = names.length > 0 && names.every(n => n.endsWith(".txt"));
  const docx = names.length > 0 && !txt && !names.some(n => n.endsWith(".pdf"));
  $("preset-field").disabled = txt || docx;
  const formats = [...document.querySelectorAll('input[name="outputs"]')];
  for (const f of formats) {
    f.disabled = txt && !["md", "text"].includes(f.value);
    if (f.disabled) f.checked = false;
  }
  if (txt && !formats.some(f => f.checked)) formats.find(f => f.value === "md").checked = true;
  const html = formats.find(f => f.value === "html"), split = formats.find(f => f.value === "html_split_page");
  if (!txt) { html.disabled = split.checked; split.disabled = html.checked; }
  $("info").textContent = txt ? "TXT dibaca langsung tanpa OCR." : docx ? "DOCX menggunakan backend native; preset PDF tidak diterapkan." : config?.docling === false ? "Docling CLI belum tersedia." : "PDF menggunakan preset yang dipilih. AI Vision dapat lambat pada CPU.";
  if (batch && !txt && names.some(n => n.endsWith(".txt"))) $("info").textContent += " TXT dalam batch hanya diekspor ke Markdown/Plain Text.";
  const count = formats.filter(f => f.checked && !f.disabled).length;
  const size = files.reduce((sum, f) => sum + f.size, 0);
  $("file-name").textContent = batch ? `${files.length} documents · Batch ZIP` : files[0]?.name || "Choose documents";
  $("file-meta").textContent = files.length ? `${(size / 1024 / 1024).toFixed(2)} MB · Click to replace` : "PDF, DOCX, TXT · Max 20 MB each · Up to 10 files";
  $("output-count").textContent = `${count} selected`;
  const preset = config?.presets.find(p => p.id === document.querySelector('input[name="preset"]:checked')?.value);
  $("summary").textContent = `${txt || docx ? "Native document" : preset?.label || "Select preset"} · ${count} output${count===1?"":"s"}`;
  $("convert").textContent = busy ? "Converting…" : batch ? `Convert ${files.length} documents to ZIP ↗` : `Convert to ${count} format${count===1?"":"s"} ↗`;
  $("convert").disabled = busy || !files.length || !config || (!txt && !config.docling) || !formats.some(f => f.checked && !f.disabled);
}
function clearDownloads() {
  for (const url of urls) URL.revokeObjectURL(url);
  urls = []; $("downloads").replaceChildren();
  if ($("download").href.startsWith("blob:")) URL.revokeObjectURL($("download").href);
  $("download").removeAttribute("href");
}
function addDownload(file) {
  const bytes = Uint8Array.from(atob(file.base64), c => c.charCodeAt(0));
  const url = URL.createObjectURL(new Blob([bytes], {type:"application/octet-stream"})); urls.push(url);
  const a = document.createElement("a"); a.className = "button"; a.href = url; a.download = file.filename;
  a.textContent = file.format === "zip" ? "Unduh semua (ZIP)" : "Unduh " + file.filename;
  $("downloads").append(a);
}
function setProgressValue(percent) {
  const rounded = Math.max(0, Math.min(100, Math.round(percent)));
  const bar = $("progress-bar");
  bar.classList.remove("is-indeterminate");
  bar.setAttribute("aria-valuenow", String(rounded));
  $("progress-fill").style.width = `${rounded}%`;
  $("progress-value").textContent = `${rounded}%`;
}
function setProgressIndeterminate() {
  const bar = $("progress-bar");
  bar.classList.add("is-indeterminate");
  bar.removeAttribute("aria-valuenow");
  $("progress-fill").style.removeProperty("width");
  $("progress-value").textContent = "…";
}
function showProgress(stage, label, percent, note) {
  $("conversion-progress").hidden = false;
  $("progress-stage").textContent = stage;
  $("progress-label").textContent = label;
  $("progress-note").textContent = note || "";
  $("progress-note").hidden = !note;
  setProgressValue(percent);
}
function stopTicker() {
  if (ticker) { clearInterval(ticker); ticker = null; }
  $("progress-elapsed").textContent = "";
}
function startTicker() {
  stopTicker(); tickStart = Date.now();
  const tick = () => { $("progress-elapsed").textContent = `${Math.floor((Date.now() - tickStart) / 1000)} dtk`; };
  ticker = setInterval(tick, 1000); tick();
}
function hideProgress() { stopTicker(); $("conversion-progress").hidden = true; }
function errorMessage(text) {
  try {
    const data = JSON.parse(text || "{}");
    if (Array.isArray(data.detail)) {
      return data.detail.map(item => `${(item.loc || []).slice(1).join(" · ")} — ${item.msg}`).join("\n");
    }
    return data.detail || data.message || "Permintaan gagal.";
  } catch { return text || "Permintaan gagal."; }
}
function submitConversion(form, url, onEvent, done) {
  const xhr = new XMLHttpRequest();
  let consumed = 0, buffer = "", settled = false;
  const fail = error => {
    if (settled) return;
    settled = true; request = null; stopTicker(); done(error);
  };
  const consume = () => {
    if (settled) return;
    const text = xhr.responseText || "";
    if (text.length <= consumed) return;
    buffer += text.slice(consumed); consumed = text.length;
    let index;
    while ((index = buffer.indexOf("\n")) >= 0) {
      const line = buffer.slice(0, index).trim(); buffer = buffer.slice(index + 1);
      if (!line) continue;
      let event;
      try { event = JSON.parse(line); }
      catch { return fail(new Error("Respons progres tidak valid.")); }
      onEvent(event);
    }
  };
  request = xhr; xhr.open("POST", url);
  xhr.upload.onprogress = event => {
    if (settled || !event.lengthComputable) return;
    showProgress("MENGUNGGAH", "Mengunggah dokumen…", (event.loaded / event.total) * 10,
      "Berkas sedang dikirim ke server lokal.");
  };
  xhr.upload.onload = () => {
    if (settled) return;
    showProgress("MEMPROSES", "Menyiapkan konversi…", 10,
      "Dokumen sedang diproses di server lokal. Progres akan muncul setelah pemrosesan dimulai.");
    startTicker();
  };
  xhr.onprogress = consume;
  xhr.onload = () => {
    if (settled) return;
    if (xhr.status < 200 || xhr.status >= 300) return fail(new Error(errorMessage(xhr.responseText)));
    consume();
    if (settled) return;
    if (buffer.trim()) {
      try { onEvent(JSON.parse(buffer.trim())); }
      catch { return fail(new Error("Respons progres tidak valid.")); }
    }
    settled = true; request = null; stopTicker(); done(null);
  };
  xhr.onerror = () => fail(new Error("Koneksi ke server terputus."));
  xhr.onabort = () => fail(new Error("Konversi dibatalkan."));
  xhr.send(form);
}
try {
  config = await readResponse(await fetch("config", {cache:"no-store"}));
  choices($("presets"), config.presets, "preset", "radio", [config.default_preset]);
  choices($("outputs"), config.outputs, "outputs", "checkbox", config.default_outputs);
  update();
} catch (err) { showStatus($("status"), err.message, true); }
$("form").onchange = () => {
  revision++; $("result").hidden = true; clearDownloads(); showStatus($("status"), ""); if(config) update();
};
$("form").onsubmit = event => {
  event.preventDefault();
  if (busy || !config) return;
  const version = revision, files = [...$("file").files], batch = files.length > 1;
  if (!files.length) return;
  if (files.length > 10) return showStatus($("status"), "Batch maksimum 10 dokumen.", true);
  const large = files.find(f => f.size > 20 * 1024 ** 2);
  if (large) return showStatus($("status"), batch ? `${large.name}: ukuran maksimum 20 MB.` : "Ukuran maksimum 20 MB.", true);
  if (files.reduce((sum, f) => sum + f.size, 0) > 100 * 1024 ** 2) return showStatus($("status"), "Total ukuran batch maksimum 100 MB.", true);
  const form = new FormData($("form"));
  if (!form.getAll("outputs").length) return showStatus($("status"), "Pilih minimal satu format.", true);
  if (batch) { form.delete("file"); for (const f of files) form.append("files", f); }
  $("result").hidden = true; clearDownloads(); busy = true; update();
  showStatus($("status"), "");
  showProgress("MENGUNGGAH", "Mengunggah dokumen…", 0, "Berkas sedang dikirim ke server lokal.");
  const state = {result:null, error:null, count:0, started:0, name:""};
  // Batch progress: each document owns an equal share of the 10-95% range,
  // in the order the server starts them (TXT first, then PDF and DOCX).
  const batchPercent = done => 10 + (state.started - 1 + done) / state.count * 85;
  const batchLabel = () => `Dokumen ${state.started}/${state.count} · ${state.name}`;
  submitConversion(form, batch ? "convert/batch/stream" : "convert/stream", event => {
    if (revision !== version) return;
    if (event.type === "start" && event.batch) {
      state.count = event.count;
      showProgress("MEMPROSES", `Memproses ${event.count} dokumen…`, 10,
        "Docling memuat model sekali untuk seluruh batch; hasilnya digabung dalam satu ZIP.");
    } else if (event.type === "file") {
      state.started++; state.name = event.name;
      showProgress("MEMPROSES", batchLabel(), batchPercent(0),
        event.pages ? `${event.pages} halaman · menunggu progres pertama.` : "Menunggu progres pertama.");
    } else if (event.type === "file_error") {
      $("progress-note").hidden = false;
      $("progress-note").textContent = `${event.name} gagal: ${event.message}`;
    } else if (event.type === "start") {
      const pages = event.pages ? `${event.pages} halaman · ` : "";
      showProgress("MEMPROSES", "Memproses dokumen…", 10,
        `${pages}Docling berjalan lokal; menunggu progres pertama.`);
      if (event.progress === false) setProgressIndeterminate();
    } else if (event.type === "progress") {
      const raw = Math.max(0, Math.min(100, Number(event.percent) || 0));
      setProgressValue(10 + raw * 0.85);
      const stages = {
        initialize: "menyiapkan model",
        build: "membaca dokumen",
        assemble: "menyusun struktur",
        enrich: "memperkaya konten"
      };
      if (event.kind === "enrichment") {
        $("progress-label").textContent = `Memperkaya ${event.label || "konten"}…`;
        $("progress-note").hidden = false;
        $("progress-note").textContent = event.total
          ? `${event.completed} dari ${event.total} item selesai diproses.`
          : "Docling sedang memperkaya konten dokumen.";
      } else if (event.total) {
        $("progress-label").textContent = `Memproses ${event.completed}/${event.total} halaman…`;
        $("progress-note").hidden = false;
        $("progress-note").textContent = event.completed === event.total
          ? "Semua halaman selesai; menyiapkan hasil konversi."
          : `Halaman ${event.completed} dari ${event.total} selesai diproses Docling.`;
      } else if (stages[event.stage]) {
        $("progress-label").textContent = "Memproses dokumen…";
        $("progress-note").hidden = false;
        $("progress-note").textContent = `Tahap ${stages[event.stage]}…`;
      } else {
        $("progress-label").textContent = "Memproses dokumen…";
        $("progress-note").hidden = false;
        $("progress-note").textContent = "Docling sedang memproses dokumen.";
      }
      if (state.started) { setProgressValue(batchPercent(raw / 100)); $("progress-label").textContent = batchLabel(); }
    } else if (event.type === "error") {
      state.error = event.message || "Konversi gagal.";
    } else if (event.type === "result") {
      state.result = event.result;
    }
  }, err => {
    const problem = err || (state.error ? new Error(state.error) : null);
    if (revision === version) {
      if (problem) { hideProgress(); showStatus($("status"), problem.message, true); }
      else if (!state.result) {
        hideProgress(); showStatus($("status"), "Server tidak mengirim hasil konversi.", true);
      } else {
        try {
          for (const f of state.result.files || []) addDownload(f);
          if (state.result.archive) addDownload(state.result.archive);
          $("markdown-editor").hidden = typeof state.result.markdown !== "string";
          if (!$("markdown-editor").hidden) {
            markdownName = state.result.files.find(f => f.format === "md").filename;
            $("content").value = state.result.markdown;
            downloadLink($("download"), state.result.markdown, markdownName);
          }
          $("result").hidden = false;
          setProgressValue(100);
          $("progress-stage").textContent = "SELESAI";
          $("progress-label").textContent = "Konversi selesai";
          $("progress-note").hidden = true;
          showStatus($("status"), [state.count
            ? `Selesai: ${state.result.converted} dari ${state.result.count} dokumen dikonversi menggunakan ${state.result.engine}.`
            : "Selesai menggunakan " + state.result.engine + ".",
            ...(state.result.notes || [])].join("\n"));
          $("result").scrollIntoView();
        } catch (renderError) {
          hideProgress();
          showStatus($("status"), "Hasil konversi tidak dapat ditampilkan: " + renderError.message, true);
        }
      }
    }
    busy = false; update();
  });
};
$("content").oninput = () => downloadLink($("download"), $("content").value, markdownName);
window.addEventListener("pagehide", () => { clearDownloads(); if (request) request.abort(); });
