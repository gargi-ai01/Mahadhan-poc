import { prisma } from "@/lib/prisma";
import { appConfig } from "@/lib/config";
import type { ExtractedInvoice } from "@/lib/ocr";
import {
  applyHardRejects,
  detectAmountAnomaly,
  detectRapidResubmits,
  detectSuspiciousFile,
  validatePinCode,
  type FraudSignal,
} from "@/lib/fraud";

export type ValidationResult = {
  status: "APPROVED" | "REJECTED" | "MANUAL_REVIEW";
  rejectionReason?: string;
  points: number;
  lines: Array<{
    productName: string;
    quantity: number | null;
    amount: number | null;
    matchedSku: string | null;
    eligible: boolean;
  }>;
  duplicateOfId?: string;
  fraudSignals: FraudSignal[];
};

function normalize(text: string) {
  return text.toLowerCase().replace(/[^a-z0-9]+/g, " ").trim();
}

export async function validateExtractedInvoice(
  extracted: ExtractedInvoice,
  context: {
    mobile: string;
    pinCode: string;
    fileName: string;
    fileSize: number;
  },
): Promise<ValidationResult> {
  const products = await prisma.product.findMany({ where: { active: true } });
  const fraudSignals: FraudSignal[] = [];

  const pinSignal = validatePinCode(context.pinCode);
  if (pinSignal) fraudSignals.push(pinSignal);

  const fileSignal = detectSuspiciousFile({
    fileName: context.fileName,
    fileSize: context.fileSize,
  });
  if (fileSignal) fraudSignals.push(fileSignal);

  const rapidSignal = await detectRapidResubmits(context.mobile);
  if (rapidSignal) fraudSignals.push(rapidSignal);

  const amountSignal = detectAmountAnomaly(extracted.amount);
  if (amountSignal) fraudSignals.push(amountSignal);

  const lines = extracted.lines.map((line) => {
    const hay = normalize(line.productName);
    const match = products.find((product) => {
      const keys = product.keywords.split(",").map((k) => normalize(k));
      return keys.some((key) => hay.includes(key) || key.includes(hay));
    });

    return {
      productName: line.productName,
      quantity: line.quantity,
      amount: line.amount,
      matchedSku: match?.sku ?? null,
      eligible: Boolean(match),
      pointsPerUnit: match?.pointsPerUnit ?? 0,
    };
  });

  const eligibleLines = lines.filter((line) => line.eligible);
  if (eligibleLines.length === 0) {
    return {
      status: "REJECTED",
      rejectionReason: "No eligible Mahadhan / Deepak product found on the invoice.",
      points: 0,
      lines,
      fraudSignals,
    };
  }

  const lineTotal = eligibleLines.reduce((sum, line) => sum + (line.amount ?? 0), 0);
  if (extracted.amount && Math.abs(lineTotal - extracted.amount) > 1) {
    fraudSignals.push({
      code: "AMOUNT_MISMATCH",
      severity: "review",
      message: "Line amounts do not match the invoice total.",
    });
  }

  let duplicateOfId: string | undefined;
  if (extracted.invoiceNumber) {
    const duplicate = await prisma.invoice.findFirst({
      where: {
        invoiceNumber: extracted.invoiceNumber,
        submission: {
          status: { in: ["APPROVED", "CREDITED", "MANUAL_REVIEW"] },
        },
      },
      include: { submission: true },
    });

    if (duplicate) {
      return {
        status: "REJECTED",
        rejectionReason: `Duplicate invoice. Already claimed under submission ${duplicate.submissionId}.`,
        points: 0,
        lines,
        duplicateOfId: duplicate.id,
        fraudSignals,
      };
    }
  }

  const points = eligibleLines.reduce((sum, line) => {
    const qty = line.quantity ?? 0;
    return sum + Math.round(qty * line.pointsPerUnit);
  }, 0);

  // Manual review ONLY when AI confidence is below threshold.
  let decision: {
    status: "APPROVED" | "REJECTED" | "MANUAL_REVIEW";
    rejectionReason?: string;
  } =
    extracted.confidence < appConfig.aiConfidenceThreshold
      ? {
          status: "MANUAL_REVIEW",
          rejectionReason: `AI confidence is below the approval threshold (${appConfig.aiConfidenceThreshold}).`,
        }
      : { status: "APPROVED" };

  decision = applyHardRejects(decision, fraudSignals);

  return {
    status: decision.status,
    rejectionReason: decision.rejectionReason,
    points,
    lines,
    duplicateOfId,
    fraudSignals,
  };
}
