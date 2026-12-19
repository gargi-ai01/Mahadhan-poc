// Status filter for the claims table. The choice is kept in the URL (?status=)
// so reload and back/forward restore it.
const table = document.getElementById("claims-table");
const buttons = document.querySelectorAll(".filters button[data-filter]");
const countEl = document.getElementById("claims-count");
const noneRow = document.getElementById("claims-none");

function applyFilter(filter) {
  const rows = table.querySelectorAll("tbody tr[data-status]");
  let shown = 0;
  rows.forEach((row) => {
    const visible = filter === "all" || row.dataset.status === filter;
    row.hidden = !visible;
    if (visible) shown += 1;
  });
  buttons.forEach((button) => {
    button.setAttribute("aria-pressed", String(button.dataset.filter === filter));
  });
  countEl.textContent = String(shown);
  noneRow.hidden = rows.length === 0 || shown > 0;
}

buttons.forEach((button) => {
  button.addEventListener("click", () => {
    const filter = button.dataset.filter;
    const url = new URL(window.location.href);
    if (filter === "all") url.searchParams.delete("status");
    else url.searchParams.set("status", filter);
    url.hash = "claims";
    history.replaceState(null, "", url);
    applyFilter(filter);
  });
});

const initial = new URL(window.location.href).searchParams.get("status");
const known = Array.from(buttons, (button) => button.dataset.filter);
applyFilter(known.includes(initial) ? initial : "all");
