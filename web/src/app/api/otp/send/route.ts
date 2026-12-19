import { NextResponse } from "next/server";
import { z } from "zod";
import { issueOtp } from "@/lib/otp";

const bodySchema = z.object({
  mobile: z.string().min(10).max(20),
});

export async function POST(request: Request) {
  try {
    const json = await request.json();
    const { mobile } = bodySchema.parse(json);
    const result = await issueOtp(mobile);
    return NextResponse.json({
      ok: true,
      mobile: result.mobile,
      expiresAt: result.expiresAt,
      debugCode: result.debugCode,
      message: result.debugCode
        ? `Dev OTP is ${result.debugCode}`
        : "OTP sent to your mobile number.",
    });
  } catch (error) {
    const message = error instanceof Error ? error.message : "Could not send OTP.";
    return NextResponse.json({ ok: false, message }, { status: 400 });
  }
}
