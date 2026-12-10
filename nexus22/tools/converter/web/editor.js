import { downloadLink, readResponse, showStatus } from "/static/shared.js";
const $ = id => document.getElementById(id);
let config, revision = 0, busy = false, urls = [], markdownName = "";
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
  const name = $("file").files[0]?.name.toLowerCase() || "";
  const txt = name.endsWith(".txt"), docx = name.endsWith(".docx");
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
  const count = formats.filter(f => f.checked && !f.disabled).length;
  const file = $("file").files[0];
  $("file-name").textContent = file ? file.name : "Choose a document";
  $("file-meta").textContent = file ? `${(file.size / 1024 / 1024).toFixed(2)} MB · Click to replace` : "PDF, DOCX, TXT · Max 20 MB";
  $("output-count").textContent = `${count} selected`;
  const preset = config?.presets.find(p => p.id === document.querySelector('input[name="preset"]:checked')?.value);
  $("summary").textContent = `${txt || docx ? "Native document" : preset?.label || "Select preset"} · ${count} output${count===1?"":"s"}`;
  $("convert").textContent = busy ? "Converting…" : `Convert to ${count} format${count===1?"":"s"} ↗`;
  $("convert").disabled = busy || !file || !config || (!txt && !config.docling) || !formats.some(f => f.checked && !f.disabled);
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
try {
  config = await readResponse(await fetch("config", {cache:"no-store"}));
  choices($("presets"), config.presets, "preset", "radio", [config.default_preset]);
  choices($("outputs"), config.outputs, "outputs", "checkbox", config.default_outputs);
  update();
} catch (err) { showStatus($("status"), err.message, true); }
$("form").onchange = () => {
  revision++; $("result").hidden = true; clearDownloads(); showStatus($("status"), ""); if(config) update();
};
$("form").onsubmit = async event => {
  event.preventDefault();
  if (busy || !config) return;
  const version = revision, file = $("file").files[0];
  if (!file) return;
  if (file.size > 20 * 1024 ** 2) return showStatus($("status"), "Ukuran maksimum 20 MB.", true);
  const form = new FormData($("form"));
  if (!form.getAll("outputs").length) return showStatus($("status"), "Pilih minimal satu format.", true);
  $("result").hidden = true; clearDownloads(); busy = true; update();
  showStatus($("status"), "Dokumen sedang diproses…");
  try {
    const data = await readResponse(await fetch("convert", {method:"POST", body:form}));
    if (revision !== version) return;
    for (const f of data.files) addDownload(f);
    if (data.archive) addDownload(data.archive);
    $("markdown-editor").hidden = typeof data.markdown !== "string";
    if (!$("markdown-editor").hidden) {
      markdownName = data.files.find(f => f.format === "md").filename;
      $("content").value = data.markdown;
      downloadLink($("download"), data.markdown, markdownName);
    }
    $("result").hidden = false;
    showStatus($("status"), ["Selesai menggunakan " + data.engine + ".", ...(data.notes || [])].join("\n"));
    $("result").scrollIntoView();
  } catch (err) { if (revision === version) showStatus($("status"), err.message, true); }
  finally { busy = false; update(); }
};
$("content").oninput = () => downloadLink($("download"), $("content").value, markdownName);
window.addEventListener("pagehide", clearDownloads);
