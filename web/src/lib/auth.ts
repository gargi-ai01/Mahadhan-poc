import { createHmac, timingSafeEqual } from "crypto";
import { cookies } from "next/headers";
import { appConfig } from "@/lib/config";

const COOKIE = "mahadhan_admin";

function sign(value: string) {
  return createHmac("sha256", appConfig.adminSessionSecret).update(value).digest("hex");
}

export function verifyAdminPassword(password: string) {
  const expected = appConfig.adminPassword;
  const a = Buffer.from(password);
  const b = Buffer.from(expected);
  if (a.length !== b.length) return false;
  return timingSafeEqual(a, b);
}

export async function createAdminSession() {
  const issuedAt = String(Date.now());
  const token = `${issuedAt}.${sign(issuedAt)}`;
  const jar = await cookies();
  jar.set(COOKIE, token, {
    httpOnly: true,
    sameSite: "lax",
    secure: process.env.NODE_ENV === "production",
    path: "/",
    maxAge: 60 * 60 * 12,
  });
}

export async function clearAdminSession() {
  const jar = await cookies();
  jar.delete(COOKIE);
}

export async function isAdminAuthenticated() {
  const jar = await cookies();
  const raw = jar.get(COOKIE)?.value;
  if (!raw) return false;
  const [issuedAt, signature] = raw.split(".");
  if (!issuedAt || !signature) return false;
  const expected = sign(issuedAt);
  const a = Buffer.from(signature);
  const b = Buffer.from(expected);
  if (a.length !== b.length || !timingSafeEqual(a, b)) return false;
  const ageMs = Date.now() - Number(issuedAt);
  return Number.isFinite(ageMs) && ageMs >= 0 && ageMs < 60 * 60 * 12 * 1000;
}

export async function requireAdminApi() {
  if (!(await isAdminAuthenticated())) {
    return Response.json({ ok: false, message: "Unauthorized." }, { status: 401 });
  }
  return null;
}
