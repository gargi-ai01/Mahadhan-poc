export function statusBadgeClass(status: string) {
  switch (status) {
    case "CREDITED":
    case "APPROVED":
      return "badge badge-success";
    case "MANUAL_REVIEW":
      return "badge badge-warning";
    case "REJECTED":
    case "CREDIT_FAILED":
      return "badge badge-danger";
    default:
      return "badge badge-neutral";
  }
}

export function statusLabel(status: string) {
  return status.replaceAll("_", " ");
}
