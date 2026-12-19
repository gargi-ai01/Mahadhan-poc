import { prisma } from "@/lib/prisma";

export async function resolveReferral(input: {
  refFromUrl?: string | null;
  typedReferral?: string | null;
}) {
  const linkRef = input.refFromUrl?.trim().toUpperCase() || null;
  const typed = input.typedReferral?.trim().toUpperCase() || null;

  let referralId = linkRef;
  let referralConflict = false;

  if (linkRef && typed && linkRef !== typed) {
    referralConflict = true;
    referralId = linkRef;
  } else if (!linkRef && typed) {
    referralId = typed;
  }

  const influencer = referralId
    ? await prisma.influencer.findFirst({
        where: { referralId, active: true },
      })
    : null;

  return {
    referralId: influencer?.referralId ?? referralId,
    influencerId: influencer?.id ?? null,
    typedReferral: typed,
    referralConflict,
  };
}
