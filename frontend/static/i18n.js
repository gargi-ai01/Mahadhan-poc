// Page text in the farmer's language, sent with the page (frontend/i18n/*.json).
const MESSAGES = JSON.parse(document.getElementById("messages").textContent);

function t(key, values = {}) {
  let text = MESSAGES[key] ?? key;
  for (const [name, value] of Object.entries(values)) text = text.replace(`{${name}}`, value);
  return text;
}

// Server errors carry a stable code; anything unknown gets the general message.
function errorText(code) {
  return MESSAGES[`error.${code}`] ?? MESSAGES["error.generic"];
}

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

// What each claim status means to a farmer. Shared by the claim and status pages.
function claimView(claim) {
  switch (claim.status) {
    case "CREDITED":
      return { badge: t("result.credited_badge"), cls: "status-credited", title: t("result.credited_title"), next: [t("result.credited_next")] };
    case "APPROVED":
    case "CREDIT_FAILED":
      return { badge: t("result.pending_badge"), cls: "status-credit-failed", title: t("result.pending_title"), next: [t("result.pending_next")] };
    case "MANUAL_REVIEW": {
      const days = Number(document.body.dataset.reviewDays);
      return {
        badge: t("result.review_badge"),
        cls: "status-manual-review",
        title: t("result.review_title"),
        why: t(`reason.${claim.reason || "being_checked"}`),
        next: [
          t(days === 1 ? "result.review_time.one" : "result.review_time.other", { days }),
          t("result.review_status"),
          t("result.review_keep"),
        ],
      };
    }
    case "REJECTED":
      return { badge: t("result.rejected_badge"), cls: "status-rejected", title: t("result.rejected_title"), next: [t(`reason.${claim.reason || "not_accepted"}`)], retry: true };
    default:
      return { badge: t("result.received_badge"), cls: "status-submitted", title: t("result.review_title"), next: [t("result.review_status")] };
  }
}
