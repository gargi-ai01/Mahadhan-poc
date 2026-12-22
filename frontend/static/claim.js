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

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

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
  if (!file) {
    fileThumb.innerHTML =
      '<svg class="file-cloud" viewBox="0 0 24 24" focusable="false" aria-hidden="true"><path d="M8.2 17.5h8.4A3.8 3.8 0 0 0 18 10.2a5.2 5.2 0 0 0-9.9 1.5A3.4 3.4 0 0 0 8.2 17.5Z" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/><path d="M12 14.2V9.4m0 0 2.2 2.2M12 9.4 9.8 11.6" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>';
    fileName.textContent = "Choose or take a photo";
    fileMeta.textContent = "JPG, PNG, WEBP or PDF, up to 12 MB";
    return;
  }
  fileName.textContent = file.name;
  fileMeta.textContent = `${formatSize(file.size)} · tap to change`;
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

/* ---------- submit ---------- */

function validate() {
  if (!form.farmerName.value.trim()) return ["Enter your full name.", form.farmerName];
  if (!/^\d{6}$/.test(form.pinCode.value.trim())) return ["PIN code must be 6 digits.", form.pinCode];
  if (!MOBILE_PATTERN.test(form.mobile.value.trim()))
    return ["Enter your 10-digit mobile number, starting with 6, 7, 8 or 9.", form.mobile];
  const file = fileInput.files[0];
  if (!file) return ["Add a photo or PDF of the invoice.", fileInput];
  if (file.type && !ALLOWED_TYPES.includes(file.type))
    return ["Use a JPG, PNG, WEBP or PDF file.", fileInput];
  if (file.size > MAX_UPLOAD_BYTES) return ["The file is over 12 MB. Take a smaller photo.", fileInput];
  return null;
}

function resultView(result) {
  switch (result.status) {
    case "CREDITED":
      return {
        badgeText: "Approved & Credited",
        badgeClass: "status status-credited",
        title: "Points credited",
        figure: result.points ?? 0,
        copy: "They are in the Mahadhan account on the mobile number you entered. Keep the transaction ID for your records.",
      };
    case "APPROVED":
      return {
        badgeText: "Approved",
        badgeClass: "status status-approved",
        title: "Invoice approved",
        figure: result.points ?? 0,
        copy: "Your invoice passed all checks and is approved.",
      };
    case "MANUAL_REVIEW": {
      const reason = result.rejectionReason || "";
      const lowConf =
        (result.confidence != null && result.confidence < 0.7) ||
        /confidence|unreadable|blank|blur|visible/i.test(reason);
      return {
        badgeText: "Under Manual Review",
        badgeClass: "status status-manual-review",
        title: "Your invoice is under manual review",
        copy: lowConf
          ? `${reason ? `${reason} ` : ""}Your invoice has a low confidence score so it is under manual review by our team.`
          : `${reason ? `${reason} ` : ""}Your invoice is under manual review by our team before any points are credited.`,
      };
    }
    case "CREDIT_FAILED":
      return {
        badgeText: "Approved (Points Pending)",
        badgeClass: "status status-credit-failed",
        title: "Invoice accepted, points pending",
        copy: "Your bill passed the checks, but the points could not be added just now. Our team will retry the credit.",
      };
    default:
      return {
        badgeText: "Rejected",
        badgeClass: "status status-rejected",
        title: "We could not accept this invoice",
        copy:
          result.rejectionReason ||
          "Upload a clear bill that includes an eligible Mahadhan product.",
        retry: true,
      };
  }
}

function renderResult(result) {
  const view = resultView(result);
  const rows = [
    ["Status", view.badgeText],
    ["Reference", result.id.slice(0, 8).toUpperCase()],
  ];
  if (result.confidence != null) {
    rows.push(["Confidence score", `${Math.round(result.confidence * 100)}%`]);
  }
  if (result.invoiceNumber) rows.push(["Invoice number", result.invoiceNumber]);
  if (result.transactionId) rows.push(["Transaction ID", result.transactionId]);
  if (result.referralId) rows.push(["Referral", result.referralId]);

  resultBox.innerHTML = `
    <p><span class="${escapeHtml(view.badgeClass)}">${escapeHtml(view.badgeText)}</span></p>
    <h1>${escapeHtml(view.title)}</h1>
    ${
      view.figure != null
        ? `<p class="result-figure"><strong>${escapeHtml(view.figure)}</strong><span>points</span></p>`
        : ""
    }
    <p class="result-copy">${escapeHtml(view.copy)}</p>
    <dl class="facts">
      ${rows
        .map(([name, value]) => `<div><dt>${escapeHtml(name)}</dt><dd>${escapeHtml(value)}</dd></div>`)
        .join("")}
    </dl>
    <p style="margin-top: 1.25rem;">
      <button type="button" class="${view.retry ? "ts-button" : "button"}" id="claim-again">
        ${view.retry ? "Try another invoice" : "Claim another invoice"}
      </button>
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
  submitButton.textContent = "Checking your invoice…";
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
      throw new Error(payload.message || "The claim was not sent. Check your connection and try again.");
    }
    renderResult(payload.submission);
  } catch (error) {
    showError(
      error instanceof TypeError
        ? "The claim was not sent. Check your connection and try again."
        : error.message,
    );
  } finally {
    submitButton.disabled = false;
    submitButton.innerHTML =
      submitButton.dataset.label ||
      'Submit Claim <svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M5 12h12m0 0-4.5-4.5M17 12l-4.5 4.5" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>';
  }
});
