"use client";

import { FormEvent, useMemo, useState } from "react";

type ClaimFormProps = {
  source: string | null;
  refCode: string | null;
  campaign: string | null;
  influencerName: string | null;
};

type ResultState = {
  id: string;
  status: string;
  rejectionReason: string | null;
  points: number | null;
  transactionId: string | null;
  referralId: string | null;
  channel: string;
  invoiceNumber: string | null;
  confidence: number | null;
};

export function ClaimForm({
  source,
  refCode,
  campaign,
  influencerName,
}: ClaimFormProps) {
  const [farmerName, setFarmerName] = useState("");
  const [pinCode, setPinCode] = useState("");
  const [mobile, setMobile] = useState("");
  const [typedReferral, setTypedReferral] = useState(refCode ?? "");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<ResultState | null>(null);

  const channelLabel = useMemo(() => {
    if (influencerName) return `Influencer: ${influencerName}`;
    if (refCode) return `Referral ${refCode}`;
    if (source === "whatsapp") return "WhatsApp";
    if (source === "qr") return "QR campaign";
    return "Direct visit";
  }, [influencerName, refCode, source]);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setBusy(true);

    try {
      const form = event.currentTarget;
      const data = new FormData(form);
      data.set("farmerName", farmerName.trim());
      data.set("pinCode", pinCode.trim());
      data.set("mobile", mobile.trim());
      if (source) data.set("source", source);
      if (refCode) data.set("ref", refCode);
      if (campaign) data.set("campaign", campaign);
      if (typedReferral.trim()) data.set("typedReferral", typedReferral.trim());

      const res = await fetch("/api/claim", { method: "POST", body: data });
      const payload = await res.json();
      if (!res.ok || !payload.ok) {
        throw new Error(payload.message ?? "Submission failed.");
      }
      setResult(payload.submission);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Submission failed.");
    } finally {
      setBusy(false);
    }
  }

  if (result) {
    const success = result.status === "CREDITED" || result.status === "APPROVED";
    const review = result.status === "MANUAL_REVIEW";
    return (
      <div className="card p-6 sm:p-8">
        <p className="text-sm font-semibold uppercase tracking-[0.14em] text-[var(--muted)]">
          Submission {result.id.slice(0, 8)}
        </p>
        <h2 className="mt-3 text-2xl font-semibold">
          {success
            ? "Thank you. Your points are credited."
            : review
              ? "Thank you. Your invoice is under review."
              : "We could not approve this invoice."}
        </h2>
        <p className="mt-3 text-[var(--muted)] leading-relaxed">
          {success
            ? `Invoice auto-approved. ${result.points ?? 0} reward points have been credited to your registered Mahadhan account on this mobile number.`
            : review
              ? "Confidence was low, so this invoice needs a quick manual check. Our team will update you."
              : result.rejectionReason ??
                "Please upload a clear invoice for an eligible Mahadhan product."}
        </p>
        <dl className="mt-6 grid gap-3 text-sm">
          <div className="flex justify-between gap-4 border-b border-[var(--border)] pb-2">
            <dt className="text-[var(--muted)]">Status</dt>
            <dd className="font-semibold">
              {success ? "AUTO APPROVED · CREDITED" : result.status.replaceAll("_", " ")}
            </dd>
          </div>
          {result.confidence != null ? (
            <div className="flex justify-between gap-4 border-b border-[var(--border)] pb-2">
              <dt className="text-[var(--muted)]">Confidence</dt>
              <dd className="font-semibold">{(result.confidence * 100).toFixed(0)}%</dd>
            </div>
          ) : null}
          {result.invoiceNumber ? (
            <div className="flex justify-between gap-4 border-b border-[var(--border)] pb-2">
              <dt className="text-[var(--muted)]">Invoice</dt>
              <dd className="font-semibold">{result.invoiceNumber}</dd>
            </div>
          ) : null}
          {result.transactionId ? (
            <div className="flex justify-between gap-4 border-b border-[var(--border)] pb-2">
              <dt className="text-[var(--muted)]">Transaction ID</dt>
              <dd className="font-semibold">{result.transactionId}</dd>
            </div>
          ) : null}
          {result.referralId ? (
            <div className="flex justify-between gap-4 border-b border-[var(--border)] pb-2">
              <dt className="text-[var(--muted)]">Referral</dt>
              <dd className="font-semibold">{result.referralId}</dd>
            </div>
          ) : null}
        </dl>
      </div>
    );
  }

  return (
    <form className="card p-6 sm:p-8" onSubmit={onSubmit}>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <p className="text-sm font-semibold uppercase tracking-[0.14em] text-[var(--muted)]">
            Mahadhan
          </p>
          <h1 className="mt-2 text-3xl font-semibold tracking-tight">Claim reward points</h1>
        </div>
        <span className="badge badge-neutral">{channelLabel}</span>
      </div>

      <p className="mt-4 max-w-2xl text-[var(--muted)] leading-relaxed">
        Enter your details and upload your fertilizer purchase invoice.
      </p>

      <div className="mt-8 grid gap-5">
        <div className="field">
          <label htmlFor="farmerName">Name</label>
          <input
            id="farmerName"
            name="farmerName"
            value={farmerName}
            onChange={(e) => setFarmerName(e.target.value)}
            required
            placeholder="Full name"
          />
        </div>

        <div className="field">
          <label htmlFor="mobile">Phone number</label>
          <input
            id="mobile"
            name="mobile"
            inputMode="numeric"
            value={mobile}
            onChange={(e) => setMobile(e.target.value)}
            required
            placeholder="10-digit mobile"
          />
        </div>

        <div className="field">
          <label htmlFor="pinCode">PIN code</label>
          <input
            id="pinCode"
            name="pinCode"
            inputMode="numeric"
            pattern="\d{6}"
            maxLength={6}
            value={pinCode}
            onChange={(e) => setPinCode(e.target.value)}
            required
            placeholder="6-digit PIN"
          />
        </div>

        <div className="field">
          <label htmlFor="typedReferral">Referral</label>
          <input
            id="typedReferral"
            name="typedReferral"
            value={typedReferral}
            onChange={(e) => setTypedReferral(e.target.value)}
            placeholder="INF001"
            readOnly={Boolean(refCode)}
          />
          {refCode ? (
            <p className="text-xs text-[var(--muted)]">
              Filled from your link
              {influencerName ? ` (${influencerName})` : ""}.
            </p>
          ) : null}
        </div>

        <div className="field">
          <label htmlFor="invoice">Invoice</label>
          <input
            id="invoice"
            name="invoice"
            type="file"
            accept="image/*,application/pdf"
            required
          />
        </div>
      </div>

      {error ? <p className="mt-4 text-sm text-[var(--danger)]">{error}</p> : null}

      <button
        type="submit"
        className="btn btn-primary mt-8 w-full sm:w-auto"
        disabled={busy}
      >
        {busy ? "Submitting…" : "Submit"}
      </button>
    </form>
  );
}
