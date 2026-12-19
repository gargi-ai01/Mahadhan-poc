import Link from "next/link";

export default function HomePage() {
  return (
    <main className="mx-auto flex w-full max-w-5xl flex-1 flex-col justify-center px-4 py-16">
      <p className="text-sm font-semibold uppercase tracking-[0.2em] text-[var(--accent)]">
        Mahadhan · Deepak Fertilisers
      </p>
      <h1 className="mt-4 max-w-3xl text-4xl font-semibold tracking-tight sm:text-5xl">
        Invoice rewards for farmers, with WhatsApp entry and influencer tracking.
      </h1>
      <p className="mt-5 max-w-2xl text-lg leading-relaxed text-[var(--muted)]">
        Farmers send Hi on WhatsApp, open the claim link, upload a purchase invoice, and
        receive points on their Mahadhan account. The same page powers influencer bio links.
      </p>
      <div className="mt-8 flex flex-wrap gap-3">
        <Link href="/claim?source=whatsapp" className="btn btn-primary">
          Farmer claim page
        </Link>
        <Link href="/claim?ref=INF001" className="btn btn-secondary">
          Sample influencer link
        </Link>
        <Link href="/admin" className="btn btn-secondary">
          Admin dashboard
        </Link>
      </div>
      <div className="card mt-12 grid gap-4 p-6 sm:grid-cols-3">
        <div>
          <p className="text-sm text-[var(--muted)]">Phase 1</p>
          <p className="mt-2 font-medium">OTP, upload, AI checks, dashboard</p>
        </div>
        <div>
          <p className="text-sm text-[var(--muted)]">Dev OTP</p>
          <p className="mt-2 font-medium">Always 123456</p>
        </div>
        <div>
          <p className="text-sm text-[var(--muted)]">WhatsApp webhook</p>
          <p className="mt-2 font-medium">/api/whatsapp/webhook</p>
        </div>
      </div>
    </main>
  );
}
