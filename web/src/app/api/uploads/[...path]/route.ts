import { readFile } from "fs/promises";
import path from "path";
import { NextResponse } from "next/server";

export async function GET(
  _request: Request,
  context: { params: Promise<{ path: string[] }> },
) {
  const { path: parts } = await context.params;
  const fileName = parts.join("/");
  if (fileName.includes("..")) {
    return NextResponse.json({ ok: false }, { status: 400 });
  }

  try {
    const absolute = path.join(process.cwd(), "uploads", fileName);
    const data = await readFile(absolute);
    const ext = path.extname(fileName).toLowerCase();
    const type =
      ext === ".pdf"
        ? "application/pdf"
        : ext === ".png"
          ? "image/png"
          : ext === ".webp"
            ? "image/webp"
            : "image/jpeg";
    return new NextResponse(data, {
      headers: {
        "Content-Type": type,
        "Cache-Control": "private, max-age=3600",
      },
    });
  } catch {
    return NextResponse.json({ ok: false, message: "File not found." }, { status: 404 });
  }
}
