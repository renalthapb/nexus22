import { downloadLink, readResponse, showStatus } from "/static/shared.js";
const $ = (id) => document.getElementById(id);
let name = "", docling = false, revision = 0, config = null;
let converting = false, saving = false, dirty = false;
const controls = new Map();

function updateEngine() {
  const txt = $("file").value.toLowerCase().endsWith(".txt");
  const light = txt || config?.settings.NEXUS22_ALLOW_LIGHT;
  $("docling").disabled = !docling || txt;
  $("light").disabled = !light;
  if (($("docling").disabled && $("engine").value === "docling") ||
      (!light && $("engine").value === "light")) $("engine").value = "auto";
  $("info").textContent = txt ? "TXT menggunakan mode ringan."
    : docling ? "Mode otomatis menggunakan Docling CLI untuk PDF dan DOCX. Konversi pertama dapat memerlukan waktu untuk menyiapkan model."
    : light ? "Docling CLI belum terpasang. Mode otomatis menggunakan mode ringan yang diizinkan pada pengaturan."
    : "Docling CLI belum terpasang. Pasang ekstra Docling pada server untuk mengonversi PDF/DOCX.";
  $("convert").disabled = !config || converting || saving || dirty;
  $("save-settings").disabled = !config || saving || !dirty;
  $("cancel-settings").disabled = !config || saving || !dirty;
  $("reset-settings").disabled = !config || saving;
}

function selectedValues() {
  const values = {};
  for (const [key, input] of controls) {
    const type = config.fields[key].type;
    values[key] = type === "boolean" ? input.checked
      : type === "integer" ? Number(input.value) : input.value;
  }
  return values;
}

function updateFields() {
  const values = selectedValues();
  const standard = values.DOCLING_PIPELINE === "standard";
  for (const [key, input] of controls) {
    let disabled = saving;
    if (config.fields[key].group === "VLM") disabled ||= standard;
    if (config.fields[key].group === "OCR dan tabel") disabled ||= !standard;
    if (key === "DOCLING_FULL_PAGE_OCR") disabled ||= !values.DOCLING_OCR_ENABLED;
    if (["DOCLING_TABLE_MODEL", "DOCLING_TABLE_MODE", "DOCLING_CELL_MATCHING"].includes(key))
      disabled ||= !values.DOCLING_TABLE_STRUCTURE;
    if (key === "DOCLING_TABLE_MODE") disabled ||= values.DOCLING_TABLE_MODEL !== "v1";
    input.disabled = disabled;
  }
  $("pipeline-hint").textContent = standard
    ? "Standard: OCR dan pengenalan tabel dapat diatur terpisah. Mode accurate/fast hanya berlaku untuk model tabel V1."
    : "VLM: model membaca halaman secara visual. Pengaturan OCR dan tabel standard tetap tersimpan, tetapi tidak digunakan.";
}

function renderSettings(data) {
  config = data;
  docling = data.docling;
  controls.clear();
  $("settings-fields").replaceChildren();
  const groups = new Map();
  for (const [key, field] of Object.entries(data.fields)) {
    if (!groups.has(field.group)) {
      const section = document.createElement("fieldset");
      const legend = document.createElement("legend");
      legend.textContent = field.group;
      section.append(legend);
      $("settings-fields").append(section);
      groups.set(field.group, section);
    }
    const label = document.createElement("label");
    const title = document.createElement("span");
    title.textContent = field.label;
    label.append(title);
    const input = document.createElement(field.choices ? "select" : "input");
    input.id = `setting-${key}`;
    input.name = key;
    if (field.choices) {
      for (const choice of field.choices) input.add(new Option(choice, choice));
    } else if (field.type === "boolean") {
      input.type = "checkbox";
      label.className = "check-setting";
    } else if (field.type === "integer") {
      input.type = "number";
      input.min = field.min;
      input.max = field.max;
      input.step = 1;
      input.required = true;
    } else {
      input.type = "text";
      input.maxLength = 100;
      input.pattern = "[a-z][a-z0-9_]{0,99}";
      input.required = true;
      input.spellcheck = false;
    }
    if (field.type === "boolean") input.checked = data.settings[key];
    else input.value = data.settings[key];
    label.append(input);
    const source = document.createElement("small");
    source.className = "hint setting-source";
    source.textContent = data.overrides.includes(key) ? "Tersimpan di web" : "Konfigurasi server";
    label.append(source);
    groups.get(field.group).append(label);
    controls.set(key, input);
  }
  dirty = false;
  $("settings-summary").textContent = `${data.settings.DOCLING_PIPELINE} · ${data.settings.DOCLING_DEVICE} · ${data.settings.NEXUS22_CONVERTER_TIMEOUT} detik`;
  updateFields();
  updateEngine();
}

async function persistSettings(endpoint, values) {
  saving = true;
  updateFields();
  updateEngine();
  showStatus($("settings-status"), "Menyimpan pengaturan…");
  try {
    const data = await readResponse(await fetch(endpoint, {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-Nexus22-Settings": "1" },
      body: JSON.stringify(values),
    }));
    renderSettings(data);
    showStatus($("settings-status"), "Pengaturan tersimpan. Berlaku mulai konversi berikutnya.");
  } catch (error) {
    showStatus($("settings-status"), error.message, true);
  } finally {
    saving = false;
    updateFields();
    updateEngine();
  }
}

$("settings-form").oninput = () => {
  const values = selectedValues();
  dirty = Object.keys(values).some((key) => values[key] !== config.settings[key]);
  showStatus($("settings-status"), dirty ? "Perubahan belum disimpan. Simpan atau batalkan sebelum mengonversi." : "");
  updateFields();
  updateEngine();
};
$("settings-form").onsubmit = (event) => {
  event.preventDefault();
  const changes = Object.fromEntries(Object.entries(selectedValues()).filter(([key, value]) => value !== config.settings[key]));
  persistSettings("settings", changes);
};
$("cancel-settings").onclick = () => {
  renderSettings(config);
  showStatus($("settings-status"), "Perubahan dibatalkan.");
};
$("reset-settings").onclick = () => {
  if (window.confirm("Hapus seluruh pengaturan web konverter dan kembali ke konfigurasi server untuk semua pengguna?"))
    persistSettings("settings/reset", {});
};

updateEngine();
try {
  renderSettings(await readResponse(await fetch("config")));
} catch (error) {
  $("settings-panel").open = true;
  $("settings-summary").textContent = "Gagal dimuat";
  showStatus($("settings-status"), `${error.message} Muat ulang halaman untuk mencoba lagi.`, true);
}
$("form").onchange = () => {
  revision++;
  $("result").hidden = true;
  showStatus($("status"), "");
  updateEngine();
};
$("form").onsubmit = async (event) => {
  event.preventDefault();
  if (!config || dirty || saving || converting) return;
  const version = revision;
  if ($("file").files[0].size > 20 * 1024 ** 2)
    return showStatus($("status"), "Ukuran maksimum 20 MB.", true);
  $("result").hidden = true;
  converting = true;
  updateEngine();
  showStatus($("status"), "Dokumen sedang diproses…");
  try {
    const data = await readResponse(await fetch("convert", { method: "POST", body: new FormData($("form")) }));
    if (revision !== version) return;
    name = data.filename;
    $("content").value = data.markdown;
    downloadLink($("download"), data.markdown, name);
    $("result").hidden = false;
    showStatus($("status"), ["Selesai menggunakan " + data.engine + ".", ...data.notes].join("\n"));
    $("result").scrollIntoView();
  } catch (err) {
    if (revision === version) showStatus($("status"), err.message, true);
  } finally {
    converting = false;
    updateEngine();
  }
};
$("content").oninput = () => downloadLink($("download"), $("content").value, name);
