export async function readResponse(response) {
  const data = await response.json();
  if (response.ok) return data;
  if (Array.isArray(data.detail)) {
    throw new Error(
      data.detail
        .map((item) => item.loc.slice(1).join(" · ") + " — " + item.msg)
        .join("\n"),
    );
  }
  throw new Error(data.detail || "Permintaan gagal.");
}
export function downloadLink(link, text, name) {
  if (link.href.startsWith("blob:")) URL.revokeObjectURL(link.href);
  link.href = URL.createObjectURL(
    new Blob([text], { type: "text/markdown;charset=utf-8" }),
  );
  link.download = name;
}
export function showStatus(node, message, error = false) {
  node.textContent = message;
  node.classList.toggle("error", error);
}
