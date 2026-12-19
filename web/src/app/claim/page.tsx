import { ClaimForm } from "@/components/ClaimForm";
import { prisma } from "@/lib/prisma";
import { writeAudit } from "@/lib/audit";

export const dynamic = "force-dynamic";

type SearchParams = Promise<{
  source?: string;
  ref?: string;
  campaign?: string;
}>;

export default async function ClaimPage({
  searchParams,
}: {
  searchParams: SearchParams;
}) {
  const params = await searchParams;
  const source = params.source?.trim() || null;
  const refCode = params.ref?.trim().toUpperCase() || null;
  const campaign = params.campaign?.trim() || null;

  const influencer = refCode
    ? await prisma.influencer.findFirst({
        where: { referralId: refCode, active: true },
      })
    : null;

  await prisma.linkClick.create({
    data: {
      referralId: refCode,
      source,
      campaignId: campaign,
      influencerId: influencer?.id,
    },
  });

  await writeAudit({
    action: "LINK_OPEN",
    detail: `source=${source ?? "direct"}; ref=${refCode ?? "none"}; campaign=${campaign ?? "none"}`,
  });

  return (
    <main className="mx-auto flex w-full max-w-3xl flex-1 flex-col px-4 py-8 sm:py-12">
      <div className="mb-6 flex items-center justify-between gap-4">
        <div>
          <p className="text-sm font-semibold tracking-[0.18em] text-[var(--accent)] uppercase">
            Mahadhan
          </p>
          <p className="text-sm text-[var(--muted)]">Deepak Fertilisers reward claim</p>
        </div>
        <a href="/admin" className="text-sm font-medium text-[var(--muted)] hover:text-[var(--accent)]">
          Admin
        </a>
      </div>
      <ClaimForm
        source={source}
        refCode={refCode}
        campaign={campaign}
        influencerName={influencer?.name ?? null}
      />
    </main>
  );
}
