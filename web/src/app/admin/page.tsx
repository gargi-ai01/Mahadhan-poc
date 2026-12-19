import Link from "next/link";
import { AdminLogoutButton } from "@/components/AdminLogoutButton";
import { prisma } from "@/lib/prisma";
import { statusBadgeClass, statusLabel } from "@/lib/status";

export const dynamic = "force-dynamic";

export default async function AdminPage() {
  const [submissions, counts, influencers, clicks, outbound] = await Promise.all([
    prisma.submission.findMany({
      orderBy: { createdAt: "desc" },
      take: 50,
      include: {
        invoice: true,
        reward: true,
        influencer: true,
      },
    }),
    prisma.submission.groupBy({
      by: ["status"],
      _count: { _all: true },
    }),
    prisma.influencer.findMany({
      where: { active: true },
      orderBy: { referralId: "asc" },
      include: {
        _count: { select: { submissions: true, linkClicks: true } },
      },
    }),
    prisma.linkClick.groupBy({
      by: ["referralId"],
      _count: { _all: true },
    }),
    prisma.outboundMessage.findMany({
      orderBy: { createdAt: "desc" },
      take: 20,
    }),
  ]);

  const countMap = Object.fromEntries(
    counts.map((row) => [row.status, row._count._all]),
  );

  const creditedByInfluencer = await prisma.submission.groupBy({
    by: ["referralId"],
    where: { status: "CREDITED", referralId: { not: null } },
    _count: { _all: true },
    _sum: { pointsCalculated: true },
  });

  const creditedMap = Object.fromEntries(
    creditedByInfluencer.map((row) => [
      row.referralId ?? "",
      {
        approved: row._count._all,
        points: row._sum.pointsCalculated ?? 0,
      },
    ]),
  );

  const clickMap = Object.fromEntries(
    clicks.map((row) => [row.referralId ?? "", row._count._all]),
  );

  return (
    <main className="mx-auto w-full max-w-6xl flex-1 px-4 py-8 sm:py-10">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-sm font-semibold uppercase tracking-[0.16em] text-[var(--accent)]">
            Admin dashboard
          </p>
          <h1 className="mt-2 text-3xl font-semibold tracking-tight">Invoice pipeline</h1>
          <p className="mt-2 text-[var(--muted)]">
            Submissions, validation results, reward credits, and influencer attribution.
          </p>
        </div>
        <div className="flex flex-wrap gap-3">
          <Link href="/claim?source=whatsapp" className="btn btn-secondary">
            Open claim page
          </Link>
          <AdminLogoutButton />
        </div>
      </div>

      <section className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {[
          ["Total", Object.values(countMap).reduce((a, b) => a + b, 0)],
          ["Credited", countMap.CREDITED ?? 0],
          ["Manual review", countMap.MANUAL_REVIEW ?? 0],
          ["Rejected", countMap.REJECTED ?? 0],
        ].map(([label, value]) => (
          <div key={String(label)} className="card p-5">
            <p className="text-sm text-[var(--muted)]">{label}</p>
            <p className="mt-2 text-3xl font-semibold">{value}</p>
          </div>
        ))}
      </section>

      <section className="mt-10">
        <h2 className="text-xl font-semibold">Recent submissions</h2>
        <div className="card mt-4 overflow-x-auto">
          <table className="min-w-full text-left text-sm">
            <thead className="border-b border-[var(--border)] text-[var(--muted)]">
              <tr>
                <th className="px-4 py-3 font-medium">Farmer</th>
                <th className="px-4 py-3 font-medium">Channel</th>
                <th className="px-4 py-3 font-medium">Invoice</th>
                <th className="px-4 py-3 font-medium">Points</th>
                <th className="px-4 py-3 font-medium">Status</th>
                <th className="px-4 py-3 font-medium"></th>
              </tr>
            </thead>
            <tbody>
              {submissions.length === 0 ? (
                <tr>
                  <td className="px-4 py-6 text-[var(--muted)]" colSpan={6}>
                    No submissions yet. Open the claim page and upload a test invoice.
                  </td>
                </tr>
              ) : (
                submissions.map((item) => (
                  <tr key={item.id} className="border-b border-[var(--border)] last:border-0">
                    <td className="px-4 py-3">
                      <div className="font-medium">{item.farmerName}</div>
                      <div className="text-[var(--muted)]">{item.mobile}</div>
                    </td>
                    <td className="px-4 py-3">
                      <div>{item.channel}</div>
                      <div className="text-[var(--muted)]">
                        {item.referralId ?? "—"}
                      </div>
                    </td>
                    <td className="px-4 py-3">
                      {item.invoice?.invoiceNumber ?? "—"}
                    </td>
                    <td className="px-4 py-3">{item.pointsCalculated ?? "—"}</td>
                    <td className="px-4 py-3">
                      <span className={statusBadgeClass(item.status)}>
                        {statusLabel(item.status)}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-right">
                      <Link
                        href={`/admin/submissions/${item.id}`}
                        className="font-medium text-[var(--accent)]"
                      >
                        Open
                      </Link>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </section>

      <section className="mt-10">
        <h2 className="text-xl font-semibold">WhatsApp outbox</h2>
        <p className="mt-1 text-sm text-[var(--muted)]">
          Welcome links and credit confirmations are logged here until the WhatsApp
          provider is connected.
        </p>
        <div className="card mt-4 overflow-x-auto">
          <table className="min-w-full text-left text-sm">
            <thead className="border-b border-[var(--border)] text-[var(--muted)]">
              <tr>
                <th className="px-4 py-3 font-medium">To</th>
                <th className="px-4 py-3 font-medium">Template</th>
                <th className="px-4 py-3 font-medium">Status</th>
                <th className="px-4 py-3 font-medium">When</th>
              </tr>
            </thead>
            <tbody>
              {outbound.length === 0 ? (
                <tr>
                  <td className="px-4 py-6 text-[var(--muted)]" colSpan={4}>
                    No outbound messages yet.
                  </td>
                </tr>
              ) : (
                outbound.map((msg) => (
                  <tr key={msg.id} className="border-b border-[var(--border)] last:border-0">
                    <td className="px-4 py-3">{msg.toMobile}</td>
                    <td className="px-4 py-3">{msg.templateKey}</td>
                    <td className="px-4 py-3">
                      <span className="badge badge-neutral">{msg.status}</span>
                    </td>
                    <td className="px-4 py-3">
                      {msg.createdAt.toLocaleString("en-IN")}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </section>

      <section className="mt-10">
        <h2 className="text-xl font-semibold">Influencer leaderboard</h2>
        <div className="card mt-4 overflow-x-auto">
          <table className="min-w-full text-left text-sm">
            <thead className="border-b border-[var(--border)] text-[var(--muted)]">
              <tr>
                <th className="px-4 py-3 font-medium">Influencer</th>
                <th className="px-4 py-3 font-medium">Link</th>
                <th className="px-4 py-3 font-medium">Opens</th>
                <th className="px-4 py-3 font-medium">Submissions</th>
                <th className="px-4 py-3 font-medium">Credited</th>
                <th className="px-4 py-3 font-medium">Points</th>
              </tr>
            </thead>
            <tbody>
              {influencers.map((inf) => {
                const credited = creditedMap[inf.referralId] ?? {
                  approved: 0,
                  points: 0,
                };
                return (
                  <tr key={inf.id} className="border-b border-[var(--border)] last:border-0">
                    <td className="px-4 py-3">
                      <div className="font-medium">{inf.name}</div>
                      <div className="text-[var(--muted)]">{inf.referralId}</div>
                    </td>
                    <td className="px-4 py-3">
                      <Link
                        className="text-[var(--accent)]"
                        href={`/claim?ref=${inf.referralId}`}
                      >
                        /claim?ref={inf.referralId}
                      </Link>
                    </td>
                    <td className="px-4 py-3">
                      {clickMap[inf.referralId] ?? inf._count.linkClicks}
                    </td>
                    <td className="px-4 py-3">{inf._count.submissions}</td>
                    <td className="px-4 py-3">{credited.approved}</td>
                    <td className="px-4 py-3">{credited.points}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </section>
    </main>
  );
}
