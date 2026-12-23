const box = document.getElementById("review-box");
const errorBox = document.getElementById("review-error");
const noteField = document.getElementById("note");
const buttons = box.querySelectorAll("button[data-decision]");

async function decide(decision) {
  const correction = document.getElementById("correction-form");
  if (correction && !correction.hidden) {
    errorBox.textContent = "Save or cancel your corrections first.";
    errorBox.hidden = false;
    return;
  }
  if (decision === "reject" && !window.confirm("Reject this invoice? The farmer gets no points.")) {
    return;
  }
  errorBox.hidden = true;
  buttons.forEach((button) => {
    button.disabled = true;
  });
  try {
    const response = await fetch(`/api/v1/admin/submissions/${encodeURIComponent(box.dataset.id)}/review`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ decision, note: noteField.value.trim() || null }),
    });
    const payload = await response.json().catch(() => ({}));
    if (!response.ok || !payload.ok) {
      throw new Error(payload.message || "Review failed. Reload the page and try again.");
    }
    window.location.reload();
  } catch (error) {
    errorBox.textContent = error instanceof Error ? error.message : "Review failed.";
    errorBox.hidden = false;
    buttons.forEach((button) => {
      button.disabled = false;
    });
  }
}

buttons.forEach((button) => {
  button.addEventListener("click", () => decide(button.dataset.decision));
});
