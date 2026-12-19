import { prisma } from "@/lib/prisma";
import { appConfig } from "@/lib/config";
import { writeAudit } from "@/lib/audit";

function normalizeMobile(mobile: string) {
  return mobile.replace(/\D/g, "").slice(-10);
}

/**
 * Queues WhatsApp / SMS outbound messages.
 * When WhatsApp credentials exist, mark QUEUED → SENT via the provider.
 * Until then, messages stay visible in the admin outbox as QUEUED/LOGGED.
 */
export async function enqueueWhatsAppMessage(input: {
  toMobile: string;
  templateKey: string;
  body: string;
  submissionId?: string;
}) {
  const toMobile = normalizeMobile(input.toMobile);
  const message = await prisma.outboundMessage.create({
    data: {
      channel: "whatsapp",
      toMobile,
      templateKey: input.templateKey,
      body: input.body,
      submissionId: input.submissionId,
      status: appConfig.whatsappSendEnabled ? "QUEUED" : "LOGGED",
    },
  });

  if (appConfig.whatsappSendEnabled) {
    // Placeholder for Cloud API send. Keep LOGGED/QUEUED until credentials land.
    console.info("[whatsapp] queued for provider send", {
      id: message.id,
      to: toMobile,
      template: input.templateKey,
    });
  } else {
    console.info("[whatsapp] logged outbound (provider not configured)", {
      id: message.id,
      to: toMobile,
      template: input.templateKey,
    });
  }

  if (input.submissionId) {
    await writeAudit({
      submissionId: input.submissionId,
      action: "WHATSAPP_QUEUED",
      detail: `${input.templateKey} → ${toMobile}; status=${message.status}`,
    });
  }

  return message;
}

export function welcomeClaimMessage(link: string) {
  return (
    `Welcome to Mahadhan.\n\n` +
    `Earn reward points on your Mahadhan fertilizer purchases.\n\n` +
    `Open the link, upload your purchase invoice, and submit your details.\n\n` +
    `${link}`
  );
}

export function rewardCreditMessage(input: {
  points: number;
  transactionId: string;
}) {
  return (
    `Thank you for choosing Mahadhan.\n\n` +
    `Your invoice is verified. ${input.points} reward points are credited to your Mahadhan account on this mobile number.\n\n` +
    `Transaction ID: ${input.transactionId}`
  );
}
