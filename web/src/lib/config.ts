export const appConfig = {
  baseUrl: process.env.APP_BASE_URL ?? "http://localhost:3000",
  whatsappVerifyToken: process.env.WHATSAPP_VERIFY_TOKEN ?? "mahadhan-dev-verify",
  whatsappSendEnabled: process.env.WHATSAPP_SEND_ENABLED === "true",
  otpDevMode: process.env.OTP_DEV_MODE !== "false",
  smsProviderUrl: process.env.SMS_PROVIDER_URL ?? "",
  smsProviderToken: process.env.SMS_PROVIDER_TOKEN ?? "",
  aiConfidenceThreshold: Number(process.env.AI_CONFIDENCE_THRESHOLD ?? "0.7"),
  mahadhanApiMock: process.env.MAHADHAN_API_MOCK !== "false",
  geminiApiKey: process.env.GEMINI_API_KEY ?? "",
  geminiModel: process.env.GEMINI_MODEL ?? "gemini-2.0-flash",
  adminPassword: process.env.ADMIN_PASSWORD ?? "mahadhan-admin",
  adminSessionSecret:
    process.env.ADMIN_SESSION_SECRET ?? "mahadhan-dev-session-secret-change-me",
};

export function claimUrl(params: {
  source?: string | null;
  ref?: string | null;
  campaign?: string | null;
}) {
  const url = new URL("/claim", appConfig.baseUrl);
  if (params.source) url.searchParams.set("source", params.source);
  if (params.ref) url.searchParams.set("ref", params.ref);
  if (params.campaign) url.searchParams.set("campaign", params.campaign);
  return url.toString();
}
