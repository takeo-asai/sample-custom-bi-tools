const list = document.getElementById("dashboards");

try {
  const response = await fetch("/api/dashboards");
  if (!response.ok) throw new Error(`HTTP ${response.status}`);
  for (const { title, path } of await response.json()) {
    const link = document.createElement("a");
    link.className = "dads-link";
    link.href = path;
    link.textContent = title;
    const item = document.createElement("li");
    item.append(link);
    list.append(item);
  }
} catch (error) {
  console.error(error);
  document.getElementById("error").hidden = false;
}
