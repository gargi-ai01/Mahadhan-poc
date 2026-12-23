// One script for every admin change. Markup declares the request:
//   <button data-action="/url" data-method="DELETE" data-confirm="Sure?" data-done="Deleted.">
//   <button data-dialog="id" data-action="/url" data-method="PATCH" data-fill='{"name":"A"}'>
// After a success the page reloads, so every figure is right, and shows the message.
const DONE_KEY = "mahadhan-admin-done";
const noticeBox = document.getElementById("admin-notice");
const errorBar = document.getElementById("admin-error");

async function send(url, method, body) {
  let response;
  try {
    response = await fetch(url, {
      method,
      headers: body ? { "Content-Type": "application/json" } : {},
      body: body ? JSON.stringify(body) : undefined,
    });
  } catch {
    throw new Error("Could not reach the server. Check your connection and try again.");
  }
  const payload = await response.json().catch(() => ({}));
  if (response.status === 401) {
    throw new Error("Your session has ended. Reload the page and sign in again.");
  }
  if (!response.ok || !payload.ok) {
    throw new Error(payload.message || "That did not work. Reload the page and try again.");
  }
  return payload;
}

function finish(done) {
  sessionStorage.setItem(DONE_KEY, JSON.stringify(done));
  window.location.reload();
}

function showError(message) {
  noticeBox.hidden = true;
  errorBar.textContent = message;
  errorBar.hidden = false;
  errorBar.scrollIntoView({ block: "center" });
}

document.addEventListener("click", async (event) => {
  const button = event.target.closest("button[data-action]:not([data-dialog])");
  if (!button) return;
  const { action, method, confirm: question, done, body } = button.dataset;
  if (question && !window.confirm(question)) return;
  errorBar.hidden = true;
  button.disabled = true;
  try {
    const payload = await send(action, method || "POST", body ? JSON.parse(body) : null);
    const failed = payload.submission?.status === "CREDIT_FAILED";
    finish({
      text: failed ? `${done} Its points could not be credited; retry from the case page.` : done,
    });
  } catch (error) {
    showError(error.message);
    button.disabled = false;
  }
});

/* ---------- add and edit dialogs ---------- */

document.querySelectorAll("button[data-dialog]").forEach((button) => {
  button.addEventListener("click", () => {
    const dialog = document.getElementById(button.dataset.dialog);
    const form = dialog.querySelector("form");
    form.reset();
    form.dataset.url = button.dataset.action;
    form.dataset.send = button.dataset.method;
    dialog.querySelector("h2").textContent = button.dataset.title;
    dialog.querySelector("[role=alert]").hidden = true;
    const fill = JSON.parse(button.dataset.fill || "{}");
    const adding = button.dataset.method === "POST";
    form.querySelectorAll("[data-add-only]").forEach((field) => {
      field.hidden = !adding;
      field.querySelector("input").disabled = !adding;
    });
    Object.entries(fill).forEach(([name, value]) => {
      form.elements[name].value = value;
    });
    dialog.showModal();
  });
});

document.querySelectorAll("dialog form").forEach((form) => {
  const dialog = form.closest("dialog");
  const problem = form.querySelector("[role=alert]");
  const save = form.querySelector("button[type=submit]");
  form.querySelector("[data-close]").addEventListener("click", () => dialog.close());
  form.addEventListener("submit", async (event) => {
    event.preventDefault(); // the browser has already checked required fields and ranges
    problem.hidden = true;
    save.disabled = true;
    const body = Object.fromEntries(new FormData(form));
    form.querySelectorAll("input[type=number]:enabled").forEach((input) => {
      body[input.name] = Number(input.value);
    });
    try {
      const payload = await send(form.dataset.url, form.dataset.send, body);
      const added = payload.influencer;
      finish(
        added
          ? { text: `${added.name} added with code ${added.referralId}. Share this link with them:`, link: added.link }
          : { text: `${body.name} saved.` },
      );
    } catch (error) {
      problem.textContent = error.message;
      problem.hidden = false;
      save.disabled = false;
    }
  });
});

/* ---------- message after a reload ---------- */

const doneText = sessionStorage.getItem(DONE_KEY);
if (doneText) {
  sessionStorage.removeItem(DONE_KEY);
  const done = JSON.parse(doneText);
  noticeBox.hidden = false;
  document.getElementById("admin-notice-text").textContent = done.text;
  const linkRow = document.getElementById("admin-notice-link");
  linkRow.hidden = !done.link;
  if (done.link) linkRow.querySelector("input").value = done.link;
}

document.getElementById("admin-notice-copy").addEventListener("click", async (event) => {
  const input = document.querySelector("#admin-notice-link input");
  try {
    await navigator.clipboard.writeText(input.value);
    event.target.textContent = "Copied";
  } catch {
    input.select(); // clipboard access needs HTTPS or localhost
    event.target.textContent = "Press Ctrl+C";
  }
});
