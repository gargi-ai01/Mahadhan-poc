import { appConfig } from "@/lib/config";
import { nanoid } from "nanoid";

/**
 * Phase 2 will call the real Mahadhan API.
 * Phase 1 mocks a successful credit so the website can show a transaction id.
 */
export async function creditRewardPoints(input: {
  mobile: string;
  points: number;
  submissionId: string;
}) {
  if (!appConfig.mahadhanApiMock) {
    throw new Error("Mahadhan API is not configured yet.");
  }

  // Simulate a short network hop.
  await new Promise((resolve) => setTimeout(resolve, 150));

  return {
    ok: true as const,
    transactionId: `MDH-${nanoid(10).toUpperCase()}`,
    mobile: input.mobile,
    points: input.points,
    message: "Points credited to the registered Mahadhan account.",
  };
}
