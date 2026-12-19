const form = document.getElementById("claim-form");
const resultBox = document.getElementById("claim-result");
const errorBox = document.getElementById("claim-error");
const submitButton = document.getElementById("claim-submit");

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function renderResult(result) {
  const success = result.status === "CREDITED" || result.status === "APPROVED";
  const review = result.status === "MANUAL_REVIEW";
  const title = success
    ? "Thank you. Your points are credited."
    : review
      ? "Thank you. Your invoice is under review."
      : "We could not approve this invoice.";
  const copy = success
    ? `Invoice auto-approved. ${result.points ?? 0} reward points have been credited to your registered Mahadhan account on this mobile number.`
    : review
      ? "Confidence was low, so this invoice needs a quick manual check. Our team will update you."
      : result.rejectionReason ||
        "Please upload a clear invoice for an eligible Mahadhan product.";

  const rows = [
    ["Status", success ? "AUTO APPROVED · CREDITED" : String(result.status).replaceAll("_", " ")],
  ];
  if (result.confidence != null) {
    rows.push(["Confidence", `${(result.confidence * 100).toFixed(0)}%`]);
  }
  if (result.invoiceNumber) {
    rows.push(["Invoice", result.invoiceNumber]);
  }
  if (result.transactionId) {
    rows.push(["Transaction ID", result.transactionId]);
  }
  if (result.referralId) {
    rows.push(["Referral", result.referralId]);
  }

  resultBox.innerHTML = `
    <p class="result-kicker">Submission ${escapeHtml(result.id.slice(0, 8))}</p>
    <h2 class="result-title">${escapeHtml(title)}</h2>
    <p class="result-copy">${escapeHtml(copy)}</p>
    <dl class="result-list">
      ${rows
        .map(
          ([label, value]) => `
            <div class="result-row">
              <dt>${escapeHtml(label)}</dt>
              <dd>${escapeHtml(value)}</dd>
            </div>
          `,
        )
        .join("")}
    </dl>
  `;
  form.hidden = true;
  resultBox.hidden = false;
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  errorBox.hidden = true;
  submitButton.disabled = true;
  submitButton.textContent = "Submitting…";

  try {
    const data = new FormData(form);
    data.set("farmerName", form.farmerName.value.trim());
    data.set("pinCode", form.pinCode.value.trim());
    data.set("mobile", form.mobile.value.trim());
    if (form.dataset.source) data.set("source", form.dataset.source);
    if (form.dataset.ref) data.set("ref", form.dataset.ref);
    if (form.dataset.campaign) data.set("campaign", form.dataset.campaign);
    if (form.typedReferral.value.trim()) {
      data.set("typedReferral", form.typedReferral.value.trim());
    }

    const response = await fetch("/api/claim", { method: "POST", body: data });
    const payload = await response.json();
    if (!response.ok || !payload.ok) {
      throw new Error(payload.message || "Submission failed.");
    }
    renderResult(payload.submission);
  } catch (error) {
    errorBox.textContent = error instanceof Error ? error.message : "Submission failed.";
    errorBox.hidden = false;
  } finally {
    submitButton.disabled = false;
    submitButton.textContent = "Submit";
  }
});
