import { downloadLink, readResponse, showStatus } from "/static/shared.js";
const $ = (id) => document.getElementById(id);
let name = "", docling = null, revision = 0;
function updateEngine() {
  const txt = $("file").value.toLowerCase().endsWith(".txt");
  $("info").textContent = txt ? "TXT dibaca langsung tanpa OCR."
    : docling === false ? "Docling CLI belum tersedia. Hubungi administrator untuk instalasi."
    : "PDF dan DOCX menggunakan Docling CLI. Konversi pertama dapat memerlukan penyiapan model.";
}
try { docling = (await readResponse(await fetch("config"))).docling; } catch { /* backend validates */ }
updateEngine();
$("form").onchange = () => {
  revision++; $("result").hidden = true; showStatus($("status"), ""); updateEngine();
};
$("form").onsubmit = async (event) => {
  event.preventDefault();
  const version = revision, file = $("file").files[0];
  if (!file) return;
  if (file.size > 20 * 1024 ** 2) return showStatus($("status"), "Ukuran maksimum 20 MB.", true);
  $("result").hidden = true; $("convert").disabled = true;
  showStatus($("status"), "Dokumen sedang diproses…");
  try {
    const data = await readResponse(await fetch("convert", {method: "POST", body: new FormData($("form"))}));
    if (revision !== version) return;
    name = data.filename; $("content").value = data.markdown;
    downloadLink($("download"), data.markdown, name);
    $("result").hidden = false;
    showStatus($("status"), ["Selesai menggunakan " + data.engine + ".", ...data.notes].join("\n"));
    $("result").scrollIntoView();
  } catch (err) { if (revision === version) showStatus($("status"), err.message, true); }
  finally { $("convert").disabled = false; }
};
$("content").oninput = () => downloadLink($("download"), $("content").value, name);
