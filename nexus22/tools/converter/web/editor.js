import { downloadLink, readResponse, showStatus } from "/static/shared.js";
const $ = (id) => document.getElementById(id);
let name = "",
  docling = false,
  revision = 0;
function updateEngine() {
  const txt = $("file").value.toLowerCase().endsWith(".txt");
  $("docling").disabled = !docling || txt;
  if ($("docling").disabled && $("engine").value === "docling")
    $("engine").value = "auto";
  $("info").textContent = txt
    ? "TXT menggunakan mode ringan."
    : docling
      ? "Mode otomatis menggunakan Docling untuk PDF dan DOCX. Konversi pertama dapat memerlukan waktu untuk menyiapkan model."
      : "Mode ringan tersedia untuk PDF berisi teks dan DOCX. Pasang ekstra Docling untuk analisis tata letak dan OCR.";
}
try {
  docling = (await readResponse(await fetch("config"))).docling;
} catch {
  /* The server still resolves auto. */
}
updateEngine();
$("form").onchange = () => {
  revision++;
  $("result").hidden = true;
  showStatus($("status"), "");
  updateEngine();
};
$("form").onsubmit = async (event) => {
  event.preventDefault();
  const version = revision;
  if ($("file").files[0].size > 20 * 1024 ** 2)
    return showStatus($("status"), "Ukuran maksimum 20 MB.", true);
  $("result").hidden = true;
  $("convert").disabled = true;
  showStatus($("status"), "Dokumen sedang diproses…");
  try {
    const data = await readResponse(
      await fetch("convert", { method: "POST", body: new FormData($("form")) }),
    );
    if (revision !== version) return;
    name = data.filename;
    $("content").value = data.markdown;
    downloadLink($("download"), data.markdown, name);
    $("result").hidden = false;
    showStatus(
      $("status"),
      ["Selesai menggunakan " + data.engine + ".", ...data.notes].join("\n"),
    );
    $("result").scrollIntoView();
  } catch (err) {
    if (revision === version) showStatus($("status"), err.message, true);
  } finally {
    $("convert").disabled = false;
  }
};
$("content").oninput = () =>
  downloadLink($("download"), $("content").value, name);
