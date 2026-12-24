// Case page: let an admin correct what was read from the bill. The server recalculates everything.
const correctionForm = document.getElementById("correction-form");
const correctionOpen = document.getElementById("correction-open");
const correctionLines = document.getElementById("correction-lines");
const correctionError = document.getElementById("correction-error");

correctionOpen.addEventListener("click", () => {
  correctionForm.hidden = false;
  correctionOpen.hidden = true;
  correctionForm.elements.invoiceNumber.focus();
});

document.getElementById("correction-cancel").addEventListener("click", () => {
  window.location.reload(); // back to the saved values
});

document.getElementById("correction-add").addEventListener("click", () => {
  correctionLines.append(document.getElementById("correction-line").content.cloneNode(true));
  correctionLines.lastElementChild.querySelector("input").focus();
});

correctionLines.addEventListener("click", (event) => {
  if (!event.target.closest("[data-remove-line]")) return;
  if (correctionLines.childElementCount === 1) {
    correctionError.textContent = "A bill needs at least one line.";
    correctionError.hidden = false;
    return;
  }
  event.target.closest(".correction-line").remove();
  document.getElementById("correction-add").focus();
});

function readFields(container, selector) {
  return Object.fromEntries(
    Array.from(container.querySelectorAll(selector), (field) => [
      field.name,
      field.type === "number" ? Number(field.value) : field.value,
    ]),
  );
}

correctionForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const save = correctionForm.querySelector("button[type=submit]");
  const body = {
    ...readFields(correctionForm, ".correction-fields input"),
    lines: Array.from(correctionLines.children, (line) => readFields(line, "input, select")),
  };
  correctionError.hidden = true;
  save.disabled = true;
  try {
    const response = await fetch(correctionForm.dataset.url, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    const payload = await response.json().catch(() => ({}));
    if (response.status === 401) {
      throw new Error("Your session has ended. Reload the page and sign in again.");
    }
    if (!response.ok || !payload.ok) {
      throw new Error(payload.message || "The corrections were not saved. Try again.");
    }
    window.location.reload();
  } catch (error) {
    correctionError.textContent =
      error instanceof TypeError
        ? "Could not reach the server. Check your connection and try again."
        : error.message;
    correctionError.hidden = false;
    save.disabled = false;
  }
});
