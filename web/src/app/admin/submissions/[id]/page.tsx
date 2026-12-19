import Link from "next/link";
import { notFound } from "next/navigation";
import { ReviewActions } from "@/components/ReviewActions";
import { prisma } from "@/lib/prisma";
import { statusBadgeClass, statusLabel } from "@/lib/status";

export const dynamic = "force-dynamic";

export default async function SubmissionDetailPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = await params;
  const submission = await prisma.submission.findUnique({
    where: { id },
    include: {
      invoice: { include: { lines: true } },
      reward: true,
      influencer: true,
      auditEvents: { orderBy: { createdAt: "asc" } },
    },
  });

  if (!submission) notFound();

  return (
    <main className="mx-auto w-full max-w-4xl flex-1 px-4 py-8 sm:py-10">
      <Link href="/admin" className="text-sm font-medium text-[var(--muted)]">
        ← Back to dashboard
      </Link>

      <div className="mt-4 flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-3xl font-semibold tracking-tight">{submission.farmerName}</h1>
          <p className="mt-2 text-[var(--muted)]">
            {submission.mobile} · PIN {submission.pinCode}
          </p>
        </div>
        <span className={statusBadgeClass(submission.status)}>
          {statusLabel(submission.status)}
        </span>
      </div>

      <section className="card mt-8 grid gap-4 p-5 sm:grid-cols-2">
        <div>
          <p className="text-sm text-[var(--muted)]">Channel</p>
          <p className="mt-1 font-medium">{submission.channel}</p>
        </div>
        <div>
          <p className="text-sm text-[var(--muted)]">Referral</p>
          <p className="mt-1 font-medium">
            {submission.referralId ?? "—"}
            {submission.influencer ? ` (${submission.influencer.name})` : ""}
          </p>
        </div>
        <div>
          <p className="text-sm text-[var(--muted)]">Points</p>
          <p className="mt-1 font-medium">{submission.pointsCalculated ?? "—"}</p>
        </div>
        <div>
          <p className="text-sm text-[var(--muted)]">Transaction</p>
          <p className="mt-1 font-medium">{submission.reward?.transactionId ?? "—"}</p>
        </div>
        {submission.rejectionReason ? (
          <div className="sm:col-span-2">
            <p className="text-sm text-[var(--muted)]">Reason</p>
            <p className="mt-1 font-medium">{submission.rejectionReason}</p>
          </div>
        ) : null}
      </section>

      {submission.invoice ? (
        <section className="card mt-6 p-5">
          <div className="flex flex-wrap items-start justify-between gap-4">
            <div>
              <h2 className="text-xl font-semibold">Invoice</h2>
              <p className="mt-1 text-sm text-[var(--muted)]">
                {submission.invoice.invoiceNumber ?? "Number pending"} · confidence{" "}
                {submission.invoice.confidence?.toFixed(2) ?? "—"}
                {(() => {
                  try {
                    const parsed = submission.invoice.extractedJson
                      ? (JSON.parse(submission.invoice.extractedJson) as {
                          provider?: string;
                        })
                      : null;
                    return parsed?.provider ? ` · OCR ${parsed.provider}` : "";
                  } catch {
                    return "";
                  }
                })()}
              </p>
            </div>
            <a
              href={submission.invoice.filePath}
              target="_blank"
              rel="noreferrer"
              className="btn btn-secondary"
            >
              Open file
            </a>
          </div>
          <dl className="mt-5 grid gap-3 text-sm sm:grid-cols-2">
            <div>
              <dt className="text-[var(--muted)]">Dealer</dt>
              <dd className="font-medium">{submission.invoice.dealerName ?? "—"}</dd>
            </div>
            <div>
              <dt className="text-[var(--muted)]">Date</dt>
              <dd className="font-medium">{submission.invoice.invoiceDate ?? "—"}</dd>
            </div>
            <div>
              <dt className="text-[var(--muted)]">Amount</dt>
              <dd className="font-medium">
                {submission.invoice.amount != null
                  ? `₹${submission.invoice.amount.toLocaleString("en-IN")}`
                  : "—"}
              </dd>
            </div>
            <div>
              <dt className="text-[var(--muted)]">File</dt>
              <dd className="font-medium">{submission.invoice.fileName}</dd>
            </div>
          </dl>

          <div className="mt-6 overflow-x-auto">
            <table className="min-w-full text-left text-sm">
              <thead className="border-b border-[var(--border)] text-[var(--muted)]">
                <tr>
                  <th className="py-2 pr-4 font-medium">Product</th>
                  <th className="py-2 pr-4 font-medium">Qty</th>
                  <th className="py-2 pr-4 font-medium">Amount</th>
                  <th className="py-2 font-medium">Match</th>
                </tr>
              </thead>
              <tbody>
                {submission.invoice.lines.map((line) => (
                  <tr key={line.id} className="border-b border-[var(--border)] last:border-0">
                    <td className="py-2 pr-4">{line.productName}</td>
                    <td className="py-2 pr-4">{line.quantity ?? "—"}</td>
                    <td className="py-2 pr-4">{line.amount ?? "—"}</td>
                    <td className="py-2">
                      {line.eligible ? line.matchedSku : "Not eligible"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      ) : null}

      {submission.status === "MANUAL_REVIEW" ? (
        <ReviewActions submissionId={submission.id} />
      ) : null}

      <section className="card mt-6 p-5">
        <h2 className="text-xl font-semibold">Audit trail</h2>
        <ol className="mt-4 space-y-3">
          {submission.auditEvents.map((event) => (
            <li key={event.id} className="border-b border-[var(--border)] pb-3 last:border-0">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="font-medium">{event.action}</span>
                <span className="text-xs text-[var(--muted)]">
                  {event.createdAt.toLocaleString("en-IN")} · {event.actor}
                </span>
              </div>
              {event.detail ? (
                <p className="mt-1 text-sm text-[var(--muted)]">{event.detail}</p>
              ) : null}
            </li>
          ))}
        </ol>
      </section>
    </main>
  );
}
