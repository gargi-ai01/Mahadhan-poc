const box = document.getElementById("review-box");
const errorBox = document.getElementById("review-error");
const noteField = document.getElementById("note");
const buttons = box.querySelectorAll("button[data-decision]");

async function decide(decision) {
  errorBox.hidden = true;
  buttons.forEach((button) => {
    button.disabled = true;
  });
  try {
    const response = await fetch(`/api/admin/submissions/${box.dataset.id}/review`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ decision, note: noteField.value }),
    });
    const payload = await response.json();
    if (!response.ok || !payload.ok) {
      throw new Error(payload.message || "Review failed.");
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
