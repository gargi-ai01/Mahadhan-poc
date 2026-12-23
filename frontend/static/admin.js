// One admin section at a time (sidebar / hash), plus claims search + status filter.
const shell = document.querySelector("[data-admin-shell]");
const views = document.querySelectorAll("[data-admin-view]");
const navLinks = document.querySelectorAll("[data-admin-nav]");
const titleEl = document.getElementById("admin-view-title");
const subEl = document.getElementById("admin-view-sub");
const table = document.getElementById("claims-table");
const buttons = document.querySelectorAll(".filters button[data-filter]");
const countEl = document.getElementById("claims-count");
const noneRow = document.getElementById("claims-none");
const searchInput = document.getElementById("claims-search");

const VIEW_TITLES = {
  review: "Overview",
  claims: "Claims",
  figures: "Figures",
  influencers: "Influencers",
  products: "Products",
  bin: "Recycle bin",
  outbox: "Outbox",
};

function knownView(name) {
  return Boolean(VIEW_TITLES[name]);
}

function showView(name, { updateHistory = true } = {}) {
  const view = knownView(name) ? name : "review";
  views.forEach((panel) => {
    const active = panel.dataset.adminView === view;
    panel.hidden = !active;
  });
  navLinks.forEach((link) => {
    const active = link.dataset.adminNav === view;
    link.classList.toggle("is-active", active);
    if (active) link.setAttribute("aria-current", "page");
    else link.removeAttribute("aria-current");
  });
  if (titleEl) titleEl.textContent = VIEW_TITLES[view];
  if (subEl && shell) {
    subEl.textContent = shell.dataset[`sub${view[0].toUpperCase()}${view.slice(1)}`] || "";
  }
  if (updateHistory) {
    const url = new URL(window.location.href);
    url.hash = view;
    history.replaceState(null, "", url);
  }
  window.scrollTo({ top: 0 });
}

function currentFilter() {
  const pressed = document.querySelector('.filters button[aria-pressed="true"]');
  return pressed ? pressed.dataset.filter : "all";
}

function applyFilters() {
  if (!table) return;
  const filter = currentFilter();
  const query = (searchInput?.value || "").trim().toLowerCase();
  const rows = table.querySelectorAll("tbody tr[data-status]");
  let shown = 0;
  rows.forEach((row) => {
    const statusOk = filter === "all" || row.dataset.status === filter;
    const haystack = (row.dataset.search || row.textContent || "").toLowerCase();
    const searchOk = !query || haystack.includes(query);
    const visible = statusOk && searchOk;
    row.hidden = !visible;
    if (visible) shown += 1;
  });
  buttons.forEach((button) => {
    button.setAttribute("aria-pressed", String(button.dataset.filter === filter));
  });
  if (countEl) countEl.textContent = String(shown);
  if (noneRow) noneRow.hidden = rows.length === 0 || shown > 0;
}

navLinks.forEach((link) => {
  link.addEventListener("click", (event) => {
    if (!shell) return;
    event.preventDefault();
    showView(link.dataset.adminNav);
  });
});

window.addEventListener("hashchange", () => {
  const hash = window.location.hash.replace(/^#/, "");
  showView(knownView(hash) ? hash : "review", { updateHistory: false });
});

buttons.forEach((button) => {
  button.addEventListener("click", () => {
    const filter = button.dataset.filter;
    const url = new URL(window.location.href);
    if (filter === "all") url.searchParams.delete("status");
    else url.searchParams.set("status", filter);
    url.hash = "claims";
    history.replaceState(null, "", url);
    buttons.forEach((item) => {
      item.setAttribute("aria-pressed", String(item.dataset.filter === filter));
    });
    showView("claims", { updateHistory: false });
    applyFilters();
  });
});

searchInput?.addEventListener("input", applyFilters);

const initialHash = window.location.hash.replace(/^#/, "");
const initialStatus = new URL(window.location.href).searchParams.get("status");
const knownFilters = Array.from(buttons, (button) => button.dataset.filter);
const startFilter = knownFilters.includes(initialStatus) ? initialStatus : "all";
buttons.forEach((button) => {
  button.setAttribute("aria-pressed", String(button.dataset.filter === startFilter));
});
showView(
  knownView(initialHash) ? initialHash : startFilter !== "all" ? "claims" : "review",
  { updateHistory: false },
);
applyFilters();
