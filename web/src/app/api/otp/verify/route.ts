import { NextResponse } from "next/server";
import { z } from "zod";
import { verifyOtp } from "@/lib/otp";

const bodySchema = z.object({
  mobile: z.string().min(10).max(20),
  code: z.string().min(4).max(12),
});

export async function POST(request: Request) {
  try {
    const json = await request.json();
    const { mobile, code } = bodySchema.parse(json);
    const result = await verifyOtp(mobile, code);
    if (!result.ok) {
      return NextResponse.json(
        { ok: false, message: result.message ?? "Invalid or expired OTP." },
        { status: 400 },
      );
    }
    return NextResponse.json({ ok: true, mobile: result.mobile });
  } catch (error) {
    const message = error instanceof Error ? error.message : "Could not verify OTP.";
    return NextResponse.json({ ok: false, message }, { status: 400 });
  }
}
