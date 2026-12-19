import { NextResponse } from "next/server";
import { z } from "zod";
import { createAdminSession, verifyAdminPassword } from "@/lib/auth";

const bodySchema = z.object({
  password: z.string().min(1),
});

export async function POST(request: Request) {
  try {
    const json = await request.json();
    const { password } = bodySchema.parse(json);
    if (!verifyAdminPassword(password)) {
      return NextResponse.json(
        { ok: false, message: "Incorrect password." },
        { status: 401 },
      );
    }
    await createAdminSession();
    return NextResponse.json({ ok: true });
  } catch (error) {
    const message = error instanceof Error ? error.message : "Login failed.";
    return NextResponse.json({ ok: false, message }, { status: 400 });
  }
}
