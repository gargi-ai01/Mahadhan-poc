import { prisma } from "@/lib/prisma";

export type FraudSignal = {
  code: string;
  severity: "reject" | "review";
  message: string;
};

const VALID_PIN_PREFIXES = new Set([
  "40", "41", "42", "43", "44", "13", "12", "56", "57", "58", "59", "60", "70", "71", "72", "73", "74", "75", "76", "77", "78", "79", "80", "81", "82", "83", "84", "85",
]);

export function validatePinCode(pinCode: string): FraudSignal | null {
  if (!/^\d{6}$/.test(pinCode)) {
    return {
      code: "PIN_FORMAT",
      severity: "reject",
      message: "PIN code must be exactly 6 digits.",
    };
  }
  if (/^(\d)\1{5}$/.test(pinCode)) {
    return {
      code: "PIN_REPEATED",
      severity: "reject",
      message: "PIN code looks invalid.",
    };
  }
  const prefix = pinCode.slice(0, 2);
  if (!VALID_PIN_PREFIXES.has(prefix)) {
    return {
      code: "PIN_UNKNOWN_REGION",
      severity: "review",
      message: "PIN code is outside the usual operating regions.",
    };
  }
  return null;
}

export async function detectRapidResubmits(mobile: string): Promise<FraudSignal | null> {
  const since = new Date(Date.now() - 15 * 60 * 1000);
  const recent = await prisma.submission.count({
    where: {
      mobile,
      createdAt: { gt: since },
    },
  });

  if (recent >= 3) {
    return {
      code: "RAPID_RESUBMIT",
      severity: "review",
      message: "Multiple invoices submitted from this mobile in the last 15 minutes.",
    };
  }
  return null;
}

export function detectSuspiciousFile(input: {
  fileName: string;
  fileSize: number;
}): FraudSignal | null {
  if (input.fileSize < 800) {
    return {
      code: "FILE_TOO_SMALL",
      severity: "review",
      message: "Uploaded file is unusually small for an invoice photo.",
    };
  }
  if (input.fileSize > 12 * 1024 * 1024) {
    return {
      code: "FILE_TOO_LARGE",
      severity: "reject",
      message: "Uploaded file is larger than 12 MB.",
    };
  }
  return null;
}

export function detectAmountAnomaly(amount: number | null | undefined): FraudSignal | null {
  if (amount == null) return null;
  if (amount <= 0) {
    return {
      code: "AMOUNT_ZERO",
      severity: "reject",
      message: "Invoice amount must be greater than zero.",
    };
  }
  if (amount > 250000) {
    return {
      code: "AMOUNT_HIGH",
      severity: "review",
      message: "Invoice amount is unusually high.",
    };
  }
  return null;
}

/**
 * Soft "review" signals are logged only.
 * Manual review is decided solely by low AI confidence in validation.
 * Hard "reject" signals still block the claim.
 */
export function applyHardRejects(
  current: { status: "APPROVED" | "REJECTED" | "MANUAL_REVIEW"; rejectionReason?: string },
  signals: FraudSignal[],
) {
  if (current.status === "REJECTED") return current;

  const hard = signals.find((s) => s.severity === "reject");
  if (hard) {
    return { status: "REJECTED" as const, rejectionReason: hard.message };
  }

  return current;
}
