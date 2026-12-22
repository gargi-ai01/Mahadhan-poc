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

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function showStatusError(message) {
  errorBox.textContent = message;
  errorBox.hidden = false;
}

function clearStatusError() {
  errorBox.hidden = true;
}

function displayStatusLabel(claim) {
  switch (claim.status) {
    case "CREDITED":
      return { text: "Approved & Credited", cls: "status status-credited" };
    case "APPROVED":
      return { text: "Approved", cls: "status status-approved" };
    case "MANUAL_REVIEW":
      return { text: "Under Manual Review", cls: "status status-manual-review" };
    case "CREDIT_FAILED":
      return { text: "Approved (Points Pending)", cls: "status status-credit-failed" };
    case "REJECTED":
      return { text: "Rejected", cls: "status status-rejected" };
    default:
      return { text: claim.statusLabel || claim.status, cls: "status status-submitted" };
  }
}

function renderClaims(claims) {
  resultsBox.hidden = false;
  if (!claims.length) {
    resultsBox.innerHTML =
      '<p class="status-empty">No invoice claims found for this mobile number.</p>';
    resultsBox.focus();
    return;
  }

  resultsBox.innerHTML = `
    <h2 class="status-results-heading">Your submitted claims (${claims.length})</h2>
    <ul class="status-list">
      ${claims
        .map((claim) => {
          const badge = displayStatusLabel(claim);
          const ref = claim.id.slice(0, 8).toUpperCase();
          const details = [["Reference", ref]];
          if (claim.invoiceNumber) details.push(["Invoice", claim.invoiceNumber]);
          if (claim.points != null && claim.status !== "REJECTED") {
            details.push(["Points", String(claim.points)]);
          }
          if (claim.transactionId) details.push(["Transaction ID", claim.transactionId]);
          if (claim.status === "MANUAL_REVIEW" && claim.confidence != null) {
            details.push(["Confidence", `${Math.round(claim.confidence * 100)}%`]);
          }
          return `
            <li class="status-item">
              <div class="status-item-top">
                <span class="${badge.cls}">${escapeHtml(badge.text)}</span>
                <span class="status-item-date">${escapeHtml(claim.createdAt || "")}</span>
              </div>
              ${
                claim.rejectionReason
                  ? `<p class="status-item-note">${escapeHtml(claim.rejectionReason)}</p>`
                  : ""
              }
              <dl class="status-item-meta">
                ${details
                  .map(
                    ([label, val]) =>
                      `<div><dt>${escapeHtml(label)}</dt><dd>${escapeHtml(val)}</dd></div>`,
                  )
                  .join("")}
              </dl>
            </li>`;
        })
        .join("")}
    </ul>`;
  resultsBox.focus();
}

sendOtpBtn.addEventListener("click", async () => {
  clearStatusError();
  const mobile = mobileInput.value.trim();
  if (!MOBILE_PATTERN.test(mobile)) {
    showStatusError("Enter a valid 10-digit mobile number starting with 6, 7, 8 or 9.");
    mobileInput.focus();
    return;
  }

  sendOtpBtn.disabled = true;
  sendOtpBtn.textContent = "Sending…";
  try {
    const response = await fetch("/api/v1/otp/send", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ mobile }),
    });
    const payload = await response.json().catch(() => ({}));
    if (!response.ok) {
      throw new Error(payload.message || "Could not send OTP. Try again.");
    }
    otpGroup.hidden = false;
    resultsBox.hidden = true;
    otpHint.textContent = payload.debugCode
      ? `Local test OTP: ${payload.debugCode}`
      : "OTP sent to your mobile number.";
    otpHint.hidden = false;
    otpInput.focus();
  } catch (error) {
    showStatusError(error.message || "Could not send OTP. Try again.");
  } finally {
    sendOtpBtn.disabled = false;
    sendOtpBtn.textContent = "Resend OTP";
  }
});

statusForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  clearStatusError();
  const mobile = mobileInput.value.trim();
  const code = otpInput.value.trim();
  if (!MOBILE_PATTERN.test(mobile)) {
    showStatusError("Enter a valid 10-digit mobile number.");
    mobileInput.focus();
    return;
  }
  if (!/^\d{4,6}$/.test(code)) {
    showStatusError("Enter the OTP sent to your mobile.");
    otpInput.focus();
    return;
  }

  checkBtn.disabled = true;
  checkBtn.textContent = "Checking…";
  try {
    const response = await fetch("/api/v1/claims/status", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ mobile, code }),
    });
    const payload = await response.json().catch(() => ({}));
    if (!response.ok || !payload.ok) {
      throw new Error(payload.message || "Could not verify OTP.");
    }
    renderClaims(payload.claims || []);
  } catch (error) {
    showStatusError(error.message || "Could not verify OTP.");
  } finally {
    checkBtn.disabled = false;
    checkBtn.innerHTML =
      'Check Status <svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M5 12h12m0 0-4.5-4.5M17 12l-4.5 4.5" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>';
  }
});
