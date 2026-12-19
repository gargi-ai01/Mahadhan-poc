import { prisma } from "@/lib/prisma";
import { appConfig } from "@/lib/config";
import { sendOtpSms } from "@/lib/sms";

function normalizeMobile(mobile: string) {
  return mobile.replace(/\D/g, "").slice(-10);
}

export function isValidIndianMobile(mobile: string) {
  return /^[6-9]\d{9}$/.test(normalizeMobile(mobile));
}

export async function issueOtp(mobileRaw: string) {
  const mobile = normalizeMobile(mobileRaw);
  if (!isValidIndianMobile(mobile)) {
    throw new Error("Enter a valid 10-digit mobile number.");
  }

  const since = new Date(Date.now() - 10 * 60 * 1000);
  const recentCount = await prisma.otpChallenge.count({
    where: { mobile, createdAt: { gt: since } },
  });
  if (recentCount >= 5) {
    throw new Error("Too many OTP requests. Wait a few minutes and try again.");
  }

  const code = appConfig.otpDevMode
    ? "123456"
    : String(Math.floor(100000 + Math.random() * 900000));

  const expiresAt = new Date(Date.now() + 10 * 60 * 1000);

  await prisma.otpChallenge.create({
    data: { mobile, code, expiresAt },
  });

  const sms = await sendOtpSms({ mobile, code });
  if (!sms.ok) {
    throw new Error(sms.error ?? "Could not send OTP SMS.");
  }

  return {
    mobile,
    expiresAt,
    provider: sms.provider,
    // Exposed only in dev so the claim page can be tested without SMS.
    debugCode: appConfig.otpDevMode ? code : undefined,
  };
}

export async function verifyOtp(mobileRaw: string, code: string) {
  const mobile = normalizeMobile(mobileRaw);
  const normalizedCode = code.replace(/\s+/g, "").trim();

  const latest = await prisma.otpChallenge.findFirst({
    where: { mobile },
    orderBy: { createdAt: "desc" },
  });

  if (!latest) {
    return {
      ok: false as const,
      mobile,
      message: "Send OTP first, then enter the code.",
    };
  }

  if (latest.expiresAt.getTime() <= Date.now()) {
    return {
      ok: false as const,
      mobile,
      message: "OTP expired. Click Send OTP again.",
    };
  }

  if (latest.code !== normalizedCode) {
    return {
      ok: false as const,
      mobile,
      message: appConfig.otpDevMode
        ? "Wrong OTP. In local dev use 123456."
        : "Invalid OTP.",
    };
  }

  if (!latest.verified) {
    await prisma.otpChallenge.update({
      where: { id: latest.id },
      data: { verified: true },
    });
  }

  return { ok: true as const, mobile, message: "Mobile verified." };
}

/** Accept a matching OTP, or a mobile that was verified in the last 15 minutes. */
export async function assertMobileVerified(mobileRaw: string, code?: string) {
  const mobile = normalizeMobile(mobileRaw);

  if (code) {
    const byCode = await verifyOtp(mobile, code);
    if (byCode.ok) return byCode;
  }

  const recent = await prisma.otpChallenge.findFirst({
    where: {
      mobile,
      verified: true,
      createdAt: { gt: new Date(Date.now() - 15 * 60 * 1000) },
    },
    orderBy: { createdAt: "desc" },
  });

  if (!recent) {
    return {
      ok: false as const,
      mobile,
      message: "Verify your mobile with a valid OTP before submitting.",
    };
  }

  return { ok: true as const, mobile, message: "Mobile verified." };
}
