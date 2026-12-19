import { NextResponse } from "next/server";
import { z } from "zod";
import { prisma } from "@/lib/prisma";
import { creditRewardPoints } from "@/lib/mahadhan";
import { writeAudit } from "@/lib/audit";
import { requireAdminApi } from "@/lib/auth";
import { enqueueWhatsAppMessage, rewardCreditMessage } from "@/lib/messaging";

const bodySchema = z.object({
  decision: z.enum(["approve", "reject"]),
  note: z.string().max(500).optional(),
});

export async function POST(
  request: Request,
  context: { params: Promise<{ id: string }> },
) {
  try {
    const unauthorized = await requireAdminApi();
    if (unauthorized) return unauthorized;

    const { id } = await context.params;
    const json = await request.json();
    const { decision, note } = bodySchema.parse(json);

    const submission = await prisma.submission.findUnique({
      where: { id },
      include: { reward: true },
    });

    if (!submission) {
      return NextResponse.json({ ok: false, message: "Not found." }, { status: 404 });
    }

    if (submission.status !== "MANUAL_REVIEW") {
      return NextResponse.json(
        { ok: false, message: "Only manual-review cases can be decided here." },
        { status: 400 },
      );
    }

    if (decision === "reject") {
      const updated = await prisma.submission.update({
        where: { id },
        data: {
          status: "REJECTED",
          reviewNote: note ?? "Rejected by admin.",
          rejectionReason: note ?? "Rejected after manual review.",
        },
      });

      if (submission.reward) {
        await prisma.reward.update({
          where: { submissionId: id },
          data: { status: "BLOCKED" },
        });
      }

      await writeAudit({
        submissionId: id,
        action: "ADMIN_REJECTED",
        detail: note,
        actor: "admin",
      });

      return NextResponse.json({ ok: true, submission: updated });
    }

    const points = submission.pointsCalculated ?? 0;
    const credit = await creditRewardPoints({
      mobile: submission.mobile,
      points,
      submissionId: id,
    });

    if (submission.reward) {
      await prisma.reward.update({
        where: { submissionId: id },
        data: {
          points,
          status: "CREDITED",
          transactionId: credit.transactionId,
          creditedAt: new Date(),
        },
      });
    } else {
      await prisma.reward.create({
        data: {
          submissionId: id,
          points,
          status: "CREDITED",
          transactionId: credit.transactionId,
          creditedAt: new Date(),
        },
      });
    }

    const updated = await prisma.submission.update({
      where: { id },
      data: {
        status: "CREDITED",
        reviewNote: note ?? "Approved by admin.",
        rejectionReason: null,
      },
      include: { reward: true },
    });

    await writeAudit({
      submissionId: id,
      action: "ADMIN_APPROVED",
      detail: `points=${points}; txn=${credit.transactionId}`,
      actor: "admin",
    });

    await enqueueWhatsAppMessage({
      toMobile: submission.mobile,
      templateKey: "reward_credit",
      body: rewardCreditMessage({
        points,
        transactionId: credit.transactionId,
      }),
      submissionId: id,
    });

    return NextResponse.json({ ok: true, submission: updated });
  } catch (error) {
    const message = error instanceof Error ? error.message : "Review failed.";
    return NextResponse.json({ ok: false, message }, { status: 400 });
  }
}
