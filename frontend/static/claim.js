const form = document.getElementById("claim-form");
const resultBox = document.getElementById("claim-result");
const errorBox = document.getElementById("claim-error");
const submitButton = document.getElementById("claim-submit");
const otpButton = document.getElementById("otp-send");
const otpStatus = document.getElementById("otp-status");

const MAX_UPLOAD_BYTES = 12 * 1024 * 1024;
const MOBILE_PATTERN = /^[6-9]\d{9}$/;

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

function showError(message, field) {
  errorBox.textContent = message;
  errorBox.hidden = false;
  if (field) {
    field.setAttribute("aria-invalid", "true");
    field.focus();
  }
}

function clearErrors() {
  errorBox.hidden = true;
  form.querySelectorAll("[aria-invalid]").forEach((el) => el.removeAttribute("aria-invalid"));
}

function resultCopy(result) {
  switch (result.status) {
    case "CREDITED":
      return {
        title: "Thank you. Your points are credited.",
        copy: `${result.points ?? 0} reward points have been credited to your Mahadhan account on this mobile number.`,
        label: "AUTO APPROVED · CREDITED",
      };
    case "MANUAL_REVIEW":
      return {
        title: "Thank you. Your invoice is under review.",
        copy: "Our team needs to check this invoice before points are credited. We will update you on WhatsApp.",
      };
    case "CREDIT_FAILED":
      return {
        title: "Your invoice is verified.",
        copy: "We could not credit the points just now. Our team will retry and update you on WhatsApp.",
      };
    default:
      return {
        title: "We could not approve this invoice.",
        copy: result.rejectionReason || "Please upload a clear invoice for an eligible Mahadhan product.",
      };
  }
}

function renderResult(result) {
  const { title, copy, label } = resultCopy(result);
  const rows = [["Status", label || String(result.status).replaceAll("_", " ")]];
  if (result.confidence != null) rows.push(["Confidence", `${(result.confidence * 100).toFixed(0)}%`]);
  if (result.invoiceNumber) rows.push(["Invoice", result.invoiceNumber]);
  if (result.transactionId) rows.push(["Transaction ID", result.transactionId]);
  if (result.referralId) rows.push(["Referral", result.referralId]);

  resultBox.innerHTML = `
    <p class="result-kicker">Submission ${escapeHtml(result.id.slice(0, 8))}</p>
    <h2 class="result-title">${escapeHtml(title)}</h2>
    <p class="result-copy">${escapeHtml(copy)}</p>
    <dl class="result-list">
      ${rows
        .map(
          ([name, value]) => `
            <div class="result-row">
              <dt>${escapeHtml(name)}</dt>
              <dd>${escapeHtml(value)}</dd>
            </div>`,
        )
        .join("")}
    </dl>`;
  form.hidden = true;
  resultBox.hidden = false;
  resultBox.focus();
}

otpButton.addEventListener("click", async () => {
  clearErrors();
  const mobile = form.mobile.value.trim();
  if (!MOBILE_PATTERN.test(mobile)) {
    showError("Enter a valid 10-digit mobile number.", form.mobile);
    return;
  }
  otpButton.disabled = true;
  otpStatus.textContent = "Sending OTP…";
  try {
    const payload = await postJson("/api/v1/otp/send", { mobile });
    otpStatus.textContent = payload.message;
    form.otp.focus();
  } catch (error) {
    otpStatus.textContent = "";
    showError(error.message, form.mobile);
  } finally {
    otpButton.disabled = false;
  }
});

function validate() {
  if (!form.farmerName.value.trim()) return ["Enter your name.", form.farmerName];
  if (!MOBILE_PATTERN.test(form.mobile.value.trim()))
    return ["Enter a valid 10-digit mobile number.", form.mobile];
  const otp = form.otp.value.trim();
  if (otp && !/^\d{6}$/.test(otp)) return ["The OTP is 6 digits.", form.otp];
  if (!/^\d{6}$/.test(form.pinCode.value.trim())) return ["PIN code must be 6 digits.", form.pinCode];
  const file = form.invoice.files[0];
  if (!file) return ["Upload a clear photo or PDF of the invoice.", form.invoice];
  if (file.size > MAX_UPLOAD_BYTES) return ["Invoice file must be under 12 MB.", form.invoice];
  return null;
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
  submitButton.textContent = "Submitting…";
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
      throw new Error(payload.message || "Submission failed. Please try again.");
    }
    renderResult(payload.submission);
  } catch (error) {
    showError(error instanceof Error ? error.message : "Submission failed. Please try again.");
  } finally {
    submitButton.disabled = false;
    submitButton.textContent = "Submit";
  }
});
