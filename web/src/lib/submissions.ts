import { mkdir, writeFile } from "fs/promises";
import path from "path";
import { prisma } from "@/lib/prisma";
import { appConfig } from "@/lib/config";
import { extractInvoiceFromFile } from "@/lib/ocr";
import { validateExtractedInvoice } from "@/lib/validation";
import { resolveReferral } from "@/lib/referral";
import { creditRewardPoints } from "@/lib/mahadhan";
import { writeAudit } from "@/lib/audit";
import { enqueueWhatsAppMessage, rewardCreditMessage } from "@/lib/messaging";

export async function createSubmission(input: {
  farmerName: string;
  pinCode: string;
  mobile: string;
  source?: string | null;
  ref?: string | null;
  campaign?: string | null;
  typedReferral?: string | null;
  file: File;
}) {
  const referral = await resolveReferral({
    refFromUrl: input.ref,
    typedReferral: input.typedReferral,
  });

  const channel = referral.influencerId
    ? "influencer"
    : input.source?.trim() || "direct";

  const farmer = await prisma.farmer.upsert({
    where: { mobile: input.mobile },
    update: {
      name: input.farmerName,
      pinCode: input.pinCode,
    },
    create: {
      mobile: input.mobile,
      name: input.farmerName,
      pinCode: input.pinCode,
    },
  });

  const bytes = Buffer.from(await input.file.arrayBuffer());
  const uploadsDir = path.join(process.cwd(), "uploads");
  await mkdir(uploadsDir, { recursive: true });
  const safeName = input.file.name.replace(/[^a-zA-Z0-9._-]/g, "_");
  const storedName = `${Date.now()}-${safeName}`;
  const absolutePath = path.join(uploadsDir, storedName);
  await writeFile(absolutePath, bytes);

  const submission = await prisma.submission.create({
    data: {
      channel,
      campaignId: input.campaign || null,
      referralId: referral.referralId,
      typedReferral: referral.typedReferral,
      referralConflict: referral.referralConflict,
      status: "SUBMITTED",
      farmerName: input.farmerName,
      pinCode: input.pinCode,
      mobile: input.mobile,
      farmerId: farmer.id,
      influencerId: referral.influencerId,
      invoice: {
        create: {
          filePath: `/api/uploads/${storedName}`,
          fileName: input.file.name,
          mimeType: input.file.type || "application/octet-stream",
        },
      },
    },
    include: { invoice: true },
  });

  await writeAudit({
    submissionId: submission.id,
    action: "SUBMITTED",
    detail: `channel=${channel}; referral=${referral.referralId ?? "none"}`,
  });

  const extracted = await extractInvoiceFromFile({
    fileName: input.file.name,
    fileSize: bytes.length,
    mimeType: input.file.type || "application/octet-stream",
    bytes,
  });

  const validation = await validateExtractedInvoice(extracted, {
    mobile: input.mobile,
    pinCode: input.pinCode,
    fileName: input.file.name,
    fileSize: bytes.length,
  });

  if (validation.fraudSignals.length > 0) {
    await writeAudit({
      submissionId: submission.id,
      action: "FRAUD_SIGNALS",
      detail: validation.fraudSignals
        .map((s) => `${s.code}:${s.severity}`)
        .join(", "),
    });
  }

  await prisma.invoice.update({
    where: { id: submission.invoice!.id },
    data: {
      invoiceNumber: extracted.invoiceNumber,
      invoiceDate: extracted.invoiceDate,
      dealerName: extracted.dealerName,
      amount: extracted.amount,
      confidence: extracted.confidence,
      extractedJson: JSON.stringify(extracted),
      duplicateOfId: validation.duplicateOfId,
      lines: {
        create: validation.lines.map((line) => ({
          productName: line.productName,
          quantity: line.quantity,
          amount: line.amount,
          matchedSku: line.matchedSku,
          eligible: line.eligible,
        })),
      },
    },
  });

  await writeAudit({
    submissionId: submission.id,
    action: "EXTRACTED",
    detail: `provider=${extracted.provider}; invoice=${extracted.invoiceNumber}; confidence=${extracted.confidence}`,
  });

  let status: string = validation.status;
  let rejectionReason = validation.rejectionReason ?? null;
  let points = validation.points;

  if (status === "APPROVED") {
    // High confidence + all checks passed → auto-approve and credit immediately.
    await writeAudit({
      submissionId: submission.id,
      action: "AUTO_APPROVED",
      detail: `confidence=${extracted.confidence}; threshold=${appConfig.aiConfidenceThreshold}`,
    });

    const credit = await creditRewardPoints({
      mobile: input.mobile,
      points,
      submissionId: submission.id,
    });

    await prisma.reward.create({
      data: {
        submissionId: submission.id,
        points,
        transactionId: credit.transactionId,
        status: "CREDITED",
        creditedAt: new Date(),
      },
    });

    status = "CREDITED";

    await writeAudit({
      submissionId: submission.id,
      action: "CREDITED",
      detail: `points=${points}; txn=${credit.transactionId}`,
    });

    await enqueueWhatsAppMessage({
      toMobile: input.mobile,
      templateKey: "reward_credit",
      body: rewardCreditMessage({
        points,
        transactionId: credit.transactionId,
      }),
      submissionId: submission.id,
    });
  } else {
    if (points > 0) {
      await prisma.reward.create({
        data: {
          submissionId: submission.id,
          points,
          status: status === "MANUAL_REVIEW" ? "PENDING" : "BLOCKED",
        },
      });
    }

    await writeAudit({
      submissionId: submission.id,
      action: status,
      detail: rejectionReason ?? undefined,
    });
  }

  const updated = await prisma.submission.update({
    where: { id: submission.id },
    data: {
      status,
      rejectionReason,
      pointsCalculated: points,
    },
    include: {
      invoice: { include: { lines: true } },
      reward: true,
      influencer: true,
    },
  });

  return updated;
}
