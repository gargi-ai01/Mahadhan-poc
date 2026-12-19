const form = document.getElementById("claim-form");
const start = document.getElementById("claim-start");
const resultBox = document.getElementById("claim-result");
const errorBox = document.getElementById("claim-error");
const submitButton = document.getElementById("claim-submit");
const otpButton = document.getElementById("otp-send");
const otpStatus = document.getElementById("otp-status");
const fileInput = document.getElementById("invoice");
const fileThumb = document.getElementById("invoice-thumb");
const fileName = document.getElementById("invoice-name");
const fileMeta = document.getElementById("invoice-meta");

const MAX_UPLOAD_BYTES = 12 * 1024 * 1024;
const MOBILE_PATTERN = /^[6-9]\d{9}$/;
const ALLOWED_TYPES = ["image/jpeg", "image/png", "image/webp", "application/pdf"];
let verifiedMobile = null;
let previewUrl = null;

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

async function postJson(url, body) {
  const response = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  const payload = await response.json().catch(() => ({}));
  if (!response.ok || !payload.ok) {
    throw new Error(payload.message || "Something went wrong. Please try again.");
  }
  return payload;
}

function setOtpStatus(text, state) {
  otpStatus.textContent = text;
  otpStatus.dataset.state = state || "";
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
    fileThumb.textContent = "Bill";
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

/* ---------- mobile verification ---------- */

form.mobile.addEventListener("input", () => {
  if (verifiedMobile && form.mobile.value.trim() !== verifiedMobile) {
    verifiedMobile = null;
    setOtpStatus("Number changed. Send a new code.", "");
  }
});

otpButton.addEventListener("click", async () => {
  clearErrors();
  const mobile = form.mobile.value.trim();
  if (!MOBILE_PATTERN.test(mobile)) {
    // Shown beside the field (it describes #mobile), not at the foot of the form.
    setOtpStatus("Enter your 10-digit mobile number, starting with 6, 7, 8 or 9.", "error");
    form.mobile.setAttribute("aria-invalid", "true");
    form.mobile.focus();
    return;
  }
  otpButton.disabled = true;
  setOtpStatus("Sending code…", "");
  try {
    const payload = await postJson("/api/v1/otp/send", { mobile });
    verifiedMobile = null;
    setOtpStatus(
      payload.debugCode ? `Code sent. Test code: ${payload.debugCode}` : "Code sent. Check your SMS.",
      "",
    );
    otpButton.textContent = "Send again";
    form.otp.focus();
  } catch (error) {
    setOtpStatus(error.message, "error");
  } finally {
    otpButton.disabled = false;
  }
});

form.otp.addEventListener("input", async () => {
  const code = form.otp.value.trim();
  const mobile = form.mobile.value.trim();
  if (!/^\d{6}$/.test(code) || !MOBILE_PATTERN.test(mobile)) return;
  setOtpStatus("Checking code…", "");
  try {
    await postJson("/api/v1/otp/verify", { mobile, code });
    verifiedMobile = mobile;
    form.otp.removeAttribute("aria-invalid");
    setOtpStatus("Mobile verified.", "ok");
  } catch (error) {
    form.otp.setAttribute("aria-invalid", "true");
    setOtpStatus(error.message, "error");
  }
});

/* ---------- submit ---------- */

function validate() {
  if (!form.farmerName.value.trim()) return ["Enter your full name.", form.farmerName];
  if (!/^\d{6}$/.test(form.pinCode.value.trim())) return ["PIN code must be 6 digits.", form.pinCode];
  if (!MOBILE_PATTERN.test(form.mobile.value.trim()))
    return ["Enter your 10-digit mobile number, starting with 6, 7, 8 or 9.", form.mobile];
  const otp = form.otp.value.trim();
  if (otp && !/^\d{6}$/.test(otp)) return ["The code from SMS has 6 digits.", form.otp];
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
        title: "Points credited",
        figure: result.points ?? 0,
        copy: "They are in the Mahadhan account on your verified mobile number. Keep the transaction ID for your records.",
      };
    case "MANUAL_REVIEW":
      return {
        title: "Your invoice is with our team",
        copy: "A person needs to check this bill before any points are credited. Keep the reference below if you contact us.",
      };
    case "CREDIT_FAILED":
      return {
        title: "Invoice accepted, points pending",
        copy: "Your bill passed the checks, but the points could not be added just now. Our team will retry the credit.",
      };
    default:
      return {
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
  const rows = [["Reference", result.id.slice(0, 8).toUpperCase()]];
  if (result.invoiceNumber) rows.push(["Invoice number", result.invoiceNumber]);
  if (result.transactionId) rows.push(["Transaction ID", result.transactionId]);
  if (result.referralId) rows.push(["Referral", result.referralId]);

  resultBox.innerHTML = `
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
  submitButton.textContent = "Checking your invoice…";
  try {
    const data = new FormData(form);
    for (const name of ["farmerName", "pinCode", "mobile", "otp", "typedReferral"]) {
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
    submitButton.textContent = "Submit claim";
  }
});
