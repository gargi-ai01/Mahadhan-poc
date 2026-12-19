import { appConfig } from "@/lib/config";

export type SmsSendResult = {
  ok: boolean;
  provider: "dev" | "http";
  providerRef?: string;
  error?: string;
};

/**
 * SMS OTP provider hook.
 * - OTP_DEV_MODE=true → no SMS, code stays 123456 locally.
 * - Set SMS_PROVIDER_URL (+ optional SMS_PROVIDER_TOKEN) to POST { mobile, message, code }.
 */
export async function sendOtpSms(input: {
  mobile: string;
  code: string;
}): Promise<SmsSendResult> {
  if (appConfig.otpDevMode) {
    return { ok: true, provider: "dev", providerRef: "dev-local" };
  }

  if (!appConfig.smsProviderUrl) {
    return {
      ok: false,
      provider: "http",
      error: "SMS_PROVIDER_URL is not configured.",
    };
  }

  try {
    const response = await fetch(appConfig.smsProviderUrl, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        ...(appConfig.smsProviderToken
          ? { Authorization: `Bearer ${appConfig.smsProviderToken}` }
          : {}),
      },
      body: JSON.stringify({
        mobile: input.mobile,
        code: input.code,
        message: `Your Mahadhan verification code is ${input.code}. Valid for 10 minutes.`,
      }),
    });

    if (!response.ok) {
      return {
        ok: false,
        provider: "http",
        error: `SMS provider returned ${response.status}`,
      };
    }

    const data = (await response.json().catch(() => ({}))) as { id?: string };
    return {
      ok: true,
      provider: "http",
      providerRef: data.id ?? `http-${Date.now()}`,
    };
  } catch (error) {
    return {
      ok: false,
      provider: "http",
      error: error instanceof Error ? error.message : "SMS send failed.",
    };
  }
}
