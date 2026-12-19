import { NextResponse } from "next/server";
import { appConfig } from "@/lib/config";
import { assertMobileVerified, issueOtp, isValidIndianMobile } from "@/lib/otp";
import { createSubmission } from "@/lib/submissions";

export async function POST(request: Request) {
  try {
    const form = await request.formData();
    const farmerName = String(form.get("farmerName") ?? "").trim();
    const pinCode = String(form.get("pinCode") ?? "").trim();
    const mobile = String(form.get("mobile") ?? "").trim();
    const otp = String(form.get("otp") ?? "").trim();
    const source = String(form.get("source") ?? "").trim() || null;
    const ref = String(form.get("ref") ?? "").trim() || null;
    const campaign = String(form.get("campaign") ?? "").trim() || null;
    const typedReferral = String(form.get("typedReferral") ?? "").trim() || null;
    const file = form.get("invoice");

    if (!farmerName || !pinCode || !mobile) {
      return NextResponse.json(
        { ok: false, message: "Name, phone number and PIN code are required." },
        { status: 400 },
      );
    }

    if (!isValidIndianMobile(mobile)) {
      return NextResponse.json(
        { ok: false, message: "Enter a valid 10-digit mobile number." },
        { status: 400 },
      );
    }

    if (!/^\d{6}$/.test(pinCode)) {
      return NextResponse.json(
        { ok: false, message: "PIN code must be 6 digits." },
        { status: 400 },
      );
    }

    if (!(file instanceof File) || file.size === 0) {
      return NextResponse.json(
        { ok: false, message: "Upload a clear photo or PDF of the invoice." },
        { status: 400 },
      );
    }

    // Farmer form no longer shows OTP. In local/dev mode we issue it on submit.
    let otpToUse = otp;
    if (!otpToUse && appConfig.otpDevMode) {
      const issued = await issueOtp(mobile);
      otpToUse = issued.debugCode ?? "123456";
    }

    if (!otpToUse) {
      return NextResponse.json(
        {
          ok: false,
          message: "Mobile OTP is required. Enable OTP_DEV_MODE or send an OTP first.",
        },
        { status: 400 },
      );
    }

    const otpResult = await assertMobileVerified(mobile, otpToUse);
    if (!otpResult.ok) {
      return NextResponse.json(
        {
          ok: false,
          message: otpResult.message ?? "Could not verify this mobile number.",
        },
        { status: 400 },
      );
    }

    const submission = await createSubmission({
      farmerName,
      pinCode,
      mobile: otpResult.mobile,
      source,
      ref,
      campaign,
      typedReferral,
      file,
    });

    return NextResponse.json({
      ok: true,
      submission: {
        id: submission.id,
        status: submission.status,
        rejectionReason: submission.rejectionReason,
        points: submission.pointsCalculated,
        transactionId: submission.reward?.transactionId ?? null,
        referralId: submission.referralId,
        channel: submission.channel,
        invoiceNumber: submission.invoice?.invoiceNumber ?? null,
        confidence: submission.invoice?.confidence ?? null,
      },
    });
  } catch (error) {
    console.error(error);
    const message = error instanceof Error ? error.message : "Submission failed.";
    return NextResponse.json({ ok: false, message }, { status: 500 });
  }
}
