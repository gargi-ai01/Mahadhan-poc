const statusForm = document.getElementById("status-form");
const mobileInput = document.getElementById("status-mobile");
const sendOtpBtn = document.getElementById("status-send-otp");
const otpGroup = document.getElementById("status-otp-group");
const otpInput = document.getElementById("status-otp");
const otpHint = document.getElementById("status-otp-hint");
const checkBtn = document.getElementById("status-check-btn");
const errorBox = document.getElementById("status-error");
const resultsBox = document.getElementById("status-results");

const MOBILE_PATTERN = /^[6-9]\d{9}$/;

function showStatusError(message) {
  errorBox.textContent = message;
  errorBox.hidden = false;
}

function clearStatusError() {
  errorBox.hidden = true;
}

function renderClaims(claims) {
  resultsBox.hidden = false;
  if (!claims.length) {
    resultsBox.innerHTML = `<p class="status-empty">${escapeHtml(t("status.empty"))}</p>`;
    resultsBox.focus();
    return;
  }

  const items = claims.map((claim) => {
    const view = claimView(claim);
    const details = [[t("result.reference"), claim.id.slice(0, 8).toUpperCase()]];
    if (claim.invoiceNumber) details.push([t("result.invoice_number"), claim.invoiceNumber]);
    if (claim.points != null) details.push([t("status.points"), claim.points]);
    if (claim.transactionId) details.push([t("result.transaction"), claim.transactionId]);
    // A credited claim needs no explanation; the others say why and what is next.
    const notes = claim.status === "CREDITED" ? [] : [view.why, view.next[0]].filter(Boolean);
    return `
      <li class="status-item">
        <div class="status-item-top">
          <span class="status ${view.cls}">${escapeHtml(view.badge)}</span>
          <span class="status-item-date">${escapeHtml(claim.createdAt || "")}</span>
        </div>
        ${notes.map((note) => `<p class="status-item-note">${escapeHtml(note)}</p>`).join("")}
        <dl class="status-item-meta">
          ${details
            .map(([label, value]) => `<div><dt>${escapeHtml(label)}</dt><dd>${escapeHtml(value)}</dd></div>`)
            .join("")}
        </dl>
      </li>`;
  });
  resultsBox.innerHTML = `
    <h2 class="status-results-heading">${escapeHtml(t("status.results", { count: claims.length }))}</h2>
    <ul class="status-list">${items.join("")}</ul>`;
  resultsBox.focus();
}

function failureText(error) {
  return error instanceof TypeError ? t("error.network") : error.message;
}

sendOtpBtn.addEventListener("click", async () => {
  clearStatusError();
  const mobile = mobileInput.value.trim();
  if (!MOBILE_PATTERN.test(mobile)) {
    showStatusError(t("error.mobile_invalid"));
    mobileInput.focus();
    return;
  }

  sendOtpBtn.disabled = true;
  sendOtpBtn.textContent = t("status.sending");
  try {
    const response = await fetch("/api/v1/otp/send", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ mobile }),
    });
    const payload = await response.json().catch(() => ({}));
    if (!response.ok) {
      throw new Error(errorText(payload.code));
    }
    otpGroup.hidden = false;
    resultsBox.hidden = true;
    otpHint.textContent = payload.debugCode
      ? t("status.otp_test", { code: payload.debugCode })
      : t("status.otp_sent");
    otpHint.hidden = false;
    otpInput.focus();
  } catch (error) {
    showStatusError(failureText(error));
  } finally {
    sendOtpBtn.disabled = false;
    sendOtpBtn.textContent = t("status.resend");
  }
});

statusForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  clearStatusError();
  const mobile = mobileInput.value.trim();
  const code = otpInput.value.trim();
  if (!MOBILE_PATTERN.test(mobile)) {
    showStatusError(t("error.mobile_invalid"));
    mobileInput.focus();
    return;
  }
  if (!/^\d{4,6}$/.test(code)) {
    showStatusError(t("error.otp_required"));
    otpInput.focus();
    return;
  }

  checkBtn.disabled = true;
  const checkLabel = checkBtn.innerHTML;
  checkBtn.textContent = t("status.checking");
  try {
    const response = await fetch("/api/v1/claims/status", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ mobile, code }),
    });
    const payload = await response.json().catch(() => ({}));
    if (!response.ok || !payload.ok) {
      throw new Error(errorText(payload.code));
    }
    renderClaims(payload.claims || []);
  } catch (error) {
    showStatusError(failureText(error));
  } finally {
    checkBtn.disabled = false;
    checkBtn.innerHTML = checkLabel;
  }
});
