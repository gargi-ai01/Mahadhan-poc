const form = document.getElementById("claim-form");
const start = document.getElementById("claim-start");
const resultBox = document.getElementById("claim-result");
const errorBox = document.getElementById("claim-error");
const submitButton = document.getElementById("claim-submit");
const fileInput = document.getElementById("invoice");
const fileThumb = document.getElementById("invoice-thumb");
const fileName = document.getElementById("invoice-name");
const fileMeta = document.getElementById("invoice-meta");

const MAX_UPLOAD_BYTES = 12 * 1024 * 1024;
const MOBILE_PATTERN = /^[6-9]\d{9}$/;
const ALLOWED_TYPES = ["image/jpeg", "image/png", "image/webp", "application/pdf"];
let previewUrl = null;

function showError(message, field) {
  errorBox.textContent = message;
  errorBox.hidden = false;
  if (field) {
    field.setAttribute("aria-invalid", "true");
    // Repeat the message under the field, which focus scrolls into view.
    const holder = field.closest(".field");
    if (holder) {
      const note = document.createElement("p");
      note.className = "field-error";
      note.id = `${field.id}-error`;
      note.textContent = message;
      holder.append(note);
      const described = field.getAttribute("aria-describedby");
      field.dataset.describedby = described ?? "";
      field.setAttribute("aria-describedby", described ? `${note.id} ${described}` : note.id);
    }
    field.focus();
  }
}

function clearErrors() {
  errorBox.hidden = true;
  form.querySelectorAll(".field-error").forEach((el) => el.remove());
  form.querySelectorAll("[aria-invalid]").forEach((el) => {
    el.removeAttribute("aria-invalid");
    if ("describedby" in el.dataset) {
      if (el.dataset.describedby) el.setAttribute("aria-describedby", el.dataset.describedby);
      else el.removeAttribute("aria-describedby");
      delete el.dataset.describedby;
    }
  });
}

function formatSize(bytes) {
  return bytes < 1024 * 1024
    ? `${Math.max(1, Math.round(bytes / 1024))} KB`
    : `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

/* ---------- invoice preview ---------- */

fileInput.addEventListener("change", () => {
  const file = fileInput.files[0];
  fileInput.removeAttribute("aria-invalid");
  if (previewUrl) URL.revokeObjectURL(previewUrl);
  previewUrl = null;
  checkPhoto(file);
  if (!file) {
    fileThumb.innerHTML =
      '<svg class="file-cloud" viewBox="0 0 24 24" focusable="false" aria-hidden="true"><path d="M8.2 17.5h8.4A3.8 3.8 0 0 0 18 10.2a5.2 5.2 0 0 0-9.9 1.5A3.4 3.4 0 0 0 8.2 17.5Z" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/><path d="M12 14.2V9.4m0 0 2.2 2.2M12 9.4 9.8 11.6" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>';
    fileName.textContent = t("claim.file_choose");
    fileMeta.textContent = t("claim.file_types");
    return;
  }
  fileName.textContent = file.name;
  fileMeta.textContent = t("claim.file_change", { size: formatSize(file.size) });
  if (file.type.startsWith("image/")) {
    previewUrl = URL.createObjectURL(file);
    fileThumb.innerHTML = "";
    const img = document.createElement("img");
    img.src = previewUrl;
    img.alt = "";
    fileThumb.append(img);
  } else {
    fileThumb.textContent = "PDF";
  }
});

/* ---------- photo advice ---------- */

const photoAdvice = document.getElementById("photo-advice");
const photoAdviceText = document.getElementById("photo-advice-text");

async function checkPhoto(file) {
  photoAdvice.hidden = true;
  if (!file) return;
  let problem = null;
  try {
    problem = await photoProblem(file);
  } catch {
    return; // Not a picture this phone can open; the server decides.
  }
  // The farmer may have picked another file while this one was being checked.
  if (!problem || fileInput.files[0] !== file) return;
  photoAdvice.hidden = false;
  photoAdviceText.textContent = t(`photo.${problem}`);
}

document.getElementById("photo-retake").addEventListener("click", () => fileInput.click());
document.getElementById("photo-use").addEventListener("click", () => {
  photoAdvice.hidden = true;
  fileInput.focus();
});

/* ---------- submit ---------- */

function validate() {
  if (!form.farmerName.value.trim()) return [t("error.name"), form.farmerName];
  if (!/^\d{6}$/.test(form.pinCode.value.trim())) return [t("error.pin_invalid"), form.pinCode];
  if (!MOBILE_PATTERN.test(form.mobile.value.trim()))
    return [t("error.mobile_invalid"), form.mobile];
  const file = fileInput.files[0];
  if (!file) return [t("error.file_required"), fileInput];
  if (file.type && !ALLOWED_TYPES.includes(file.type))
    return [t("error.file_type"), fileInput];
  if (file.size > MAX_UPLOAD_BYTES) return [t("error.file_too_large"), fileInput];
  return null;
}

function renderResult(result) {
  const view = claimView(result);
  const rows = [[t("result.reference"), result.id.slice(0, 8).toUpperCase()]];
  if (result.invoiceNumber) rows.push([t("result.invoice_number"), result.invoiceNumber]);
  if (result.transactionId) rows.push([t("result.transaction"), result.transactionId]);
  if (result.referralId) rows.push([t("result.referral"), result.referralId]);

  resultBox.innerHTML = `
    <p><span class="status ${view.cls}">${escapeHtml(view.badge)}</span></p>
    <h1>${escapeHtml(view.title)}</h1>
    ${
      result.points != null
        ? `<p class="result-figure"><strong>${escapeHtml(result.points)}</strong><span>${escapeHtml(t("result.points"))}</span></p>`
        : ""
    }
    ${view.why ? `<p class="result-copy">${escapeHtml(view.why)}</p>` : ""}
    <section class="next-steps">
      <h2>${escapeHtml(t("result.next"))}</h2>
      <ul>${view.next.map((step) => `<li>${escapeHtml(step)}</li>`).join("")}</ul>
    </section>
    <dl class="facts">
      ${rows
        .map(([name, value]) => `<div><dt>${escapeHtml(name)}</dt><dd>${escapeHtml(value)}</dd></div>`)
        .join("")}
    </dl>
    <p class="result-actions">
      <button type="button" class="${view.retry ? "ts-button" : "button"}" id="claim-again">
        ${escapeHtml(t(view.retry ? "result.retry" : "result.again"))}
      </button>
      ${view.retry ? "" : `<a class="button" href="/status">${escapeHtml(t("result.check_status"))}</a>`}
    </p>`;
  start.hidden = true;
  resultBox.hidden = false;
  resultBox.focus();
  window.scrollTo({ top: 0 });
  document.getElementById("claim-again").addEventListener("click", () => {
    fileInput.value = "";
    fileInput.dispatchEvent(new Event("change"));
    resultBox.hidden = true;
    start.hidden = false;
    fileInput.focus();
  });
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  clearErrors();
  const problem = validate();
  if (problem) {
    showError(...problem);
    return;
  }

  submitButton.disabled = true;
  submitButton.dataset.label = submitButton.innerHTML;
  submitButton.textContent = t("claim.checking");
  try {
    const data = new FormData(form);
    for (const name of ["farmerName", "pinCode", "mobile", "typedReferral"]) {
      data.set(name, form[name].value.trim());
    }
    for (const name of ["source", "ref", "campaign"]) {
      if (form.dataset[name]) data.set(name, form.dataset[name]);
    }
    const response = await fetch("/api/v1/claims", { method: "POST", body: data });
    const payload = await response.json().catch(() => ({}));
    if (!response.ok || !payload.ok) {
      throw new Error(errorText(payload.code));
    }
    renderResult(payload.submission);
  } catch (error) {
    showError(
      error instanceof TypeError
        ? t("error.network")
        : error.message,
    );
  } finally {
    submitButton.disabled = false;
    submitButton.innerHTML = submitButton.dataset.label;
  }
});
