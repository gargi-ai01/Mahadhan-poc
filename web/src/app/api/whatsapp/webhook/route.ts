import { NextResponse } from "next/server";
import { appConfig, claimUrl } from "@/lib/config";
import { enqueueWhatsAppMessage, welcomeClaimMessage } from "@/lib/messaging";

/**
 * WhatsApp Cloud API webhook.
 * GET: Meta verification handshake.
 * POST: Incoming messages. Replies to "hi" with the claim link.
 */

export async function GET(request: Request) {
  const { searchParams } = new URL(request.url);
  const mode = searchParams.get("hub.mode");
  const token = searchParams.get("hub.verify_token");
  const challenge = searchParams.get("hub.challenge");

  if (mode === "subscribe" && token === appConfig.whatsappVerifyToken && challenge) {
    return new NextResponse(challenge, { status: 200 });
  }

  return NextResponse.json({ ok: false }, { status: 403 });
}

type WaMessage = {
  from?: string;
  type?: string;
  text?: { body?: string };
};

export async function POST(request: Request) {
  const body = await request.json().catch(() => null);
  const entries = body?.entry ?? [];

  const replies: Array<{ to: string; text: string; link: string; messageId: string }> =
    [];

  for (const entry of entries) {
    for (const change of entry.changes ?? []) {
      const messages: WaMessage[] = change?.value?.messages ?? [];
      for (const message of messages) {
        const text = message.text?.body?.trim().toLowerCase() ?? "";
        if (!message.from || !text) continue;
        if (text === "hi" || text === "hello" || text === "hii") {
          const link = claimUrl({ source: "whatsapp" });
          const reply = welcomeClaimMessage(link);
          const logged = await enqueueWhatsAppMessage({
            toMobile: message.from,
            templateKey: "welcome_claim_link",
            body: reply,
          });
          replies.push({
            to: message.from,
            text: reply,
            link,
            messageId: logged.id,
          });
        }
      }
    }
  }

  return NextResponse.json({ ok: true, replies });
}
