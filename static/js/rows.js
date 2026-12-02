// Adds another input row by cloning the first row of a container.
function addRow(containerId) {
  const box = document.getElementById(containerId);
  const row = box.firstElementChild.cloneNode(true);
  row.querySelectorAll("input").forEach(i => i.value = "");
  box.appendChild(row);
}
