import { prisma } from "@/lib/prisma";

export async function writeAudit(input: {
  submissionId?: string;
  action: string;
  detail?: string;
  actor?: string;
}) {
  return prisma.auditEvent.create({
    data: {
      submissionId: input.submissionId,
      action: input.action,
      detail: input.detail,
      actor: input.actor ?? "system",
    },
  });
}
