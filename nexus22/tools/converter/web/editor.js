import { downloadLink, readResponse, showStatus } from "/static/shared.js";
const $ = id => document.getElementById(id);
let config, revision = 0, busy = false, urls = [], markdownName = "";
function choices(parent, list, name, type, selected) {
  for (const item of list) {
    const label = document.createElement("label"); label.className = "converter-choice";
    const input = document.createElement("input");
    Object.assign(input, {type, name, value:item.id, checked:selected.includes(item.id)});
    const text = document.createElement("span"), title = document.createElement("strong"), detail = document.createElement("small");
    title.textContent = item.label; detail.textContent = item.description || item.extension;
    text.append(title, detail); label.append(input, text); parent.append(label);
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
  $("convert").disabled = busy || !config || (!txt && !config.docling) || !formats.some(f => f.checked && !f.disabled);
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
  config = await readResponse(await fetch("config"));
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
    showStatus($("status"), ["Selesai menggunakan " + data.engine + ".", ...data.notes].join("\n"));
    $("result").scrollIntoView();
  } catch (err) { if (revision === version) showStatus($("status"), err.message, true); }
  finally { busy = false; update(); }
};
$("content").oninput = () => downloadLink($("download"), $("content").value, markdownName);
window.addEventListener("pagehide", clearDownloads);
