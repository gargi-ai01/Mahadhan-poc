import { z } from "zod";
import { appConfig } from "@/lib/config";

export type ExtractedLine = {
  productName: string;
  quantity: number;
  amount: number;
};

export type ExtractedInvoice = {
  invoiceNumber: string;
  invoiceDate: string;
  dealerName: string;
  amount: number;
  confidence: number;
  lines: ExtractedLine[];
  provider: "gemini" | "stub";
};

const extractedSchema = z.object({
  invoiceNumber: z.string().min(1),
  invoiceDate: z.string().min(4),
  dealerName: z.string().min(1),
  amount: z.number().nonnegative(),
  confidence: z.number().min(0).max(1),
  lines: z
    .array(
      z.object({
        productName: z.string().min(1),
        quantity: z.number().nonnegative(),
        amount: z.number().nonnegative(),
      }),
    )
    .min(1),
});

function hashSeed(input: string) {
  let hash = 0;
  for (let i = 0; i < input.length; i += 1) {
    hash = (hash * 31 + input.charCodeAt(i)) >>> 0;
  }
  return hash;
}

function stubExtract(input: {
  fileName: string;
  fileSize: number;
}): ExtractedInvoice {
  const seed = hashSeed(`${input.fileName}:${input.fileSize}`);
  const invoiceNumber = `INV-${String(seed % 1000000).padStart(6, "0")}`;
  const lower = input.fileName.toLowerCase();

  if (lower.includes("reject") || lower.includes("invalid")) {
    return {
      invoiceNumber,
      invoiceDate: new Date().toISOString().slice(0, 10),
      dealerName: "Unknown Dealer",
      amount: 500,
      confidence: 0.42,
      provider: "stub",
      lines: [
        { productName: "Generic Fertilizer Mix", quantity: 2, amount: 500 },
      ],
    };
  }

  if (lower.includes("review") || lower.includes("blurry")) {
    return {
      invoiceNumber,
      invoiceDate: new Date().toISOString().slice(0, 10),
      dealerName: "Shree Agro Agency",
      amount: 3200,
      confidence: 0.55,
      provider: "stub",
      lines: [
        { productName: "Mahadhan NPK 50kg", quantity: 2, amount: 3200 },
      ],
    };
  }

  const catalog = [
    { productName: "Mahadhan Urea 45kg", quantity: 4, amount: 2400 },
    { productName: "Mahadhan DAP 50kg", quantity: 2, amount: 2800 },
    { productName: "Mahadhan NPK 50kg", quantity: 3, amount: 4500 },
  ];
  const pick = catalog[seed % catalog.length];

  return {
    invoiceNumber,
    invoiceDate: new Date().toISOString().slice(0, 10),
    dealerName: "Mahadhan Authorised Dealer",
    amount: pick.amount,
    confidence: 0.88 + (seed % 10) / 100,
    provider: "stub",
    lines: [
      {
        productName: pick.productName,
        quantity: pick.quantity,
        amount: pick.amount,
      },
    ],
  };
}

function extractJsonObject(text: string) {
  const fenced = text.match(/```(?:json)?\s*([\s\S]*?)```/i);
  const candidate = fenced?.[1]?.trim() ?? text.trim();
  const start = candidate.indexOf("{");
  const end = candidate.lastIndexOf("}");
  if (start < 0 || end <= start) {
    throw new Error("OCR response did not contain JSON.");
  }
  return JSON.parse(candidate.slice(start, end + 1));
}

function resolveMimeType(fileName: string, mimeType?: string) {
  if (mimeType && mimeType !== "application/octet-stream") return mimeType;
  const lower = fileName.toLowerCase();
  if (lower.endsWith(".png")) return "image/png";
  if (lower.endsWith(".webp")) return "image/webp";
  if (lower.endsWith(".gif")) return "image/gif";
  if (lower.endsWith(".pdf")) return "application/pdf";
  return "image/jpeg";
}

async function geminiExtract(input: {
  fileName: string;
  mimeType: string;
  bytes: Buffer;
}): Promise<ExtractedInvoice> {
  const mimeType = resolveMimeType(input.fileName, input.mimeType);
  const model = appConfig.geminiModel;
  const url =
    `https://generativelanguage.googleapis.com/v1beta/models/` +
    `${encodeURIComponent(model)}:generateContent?key=${encodeURIComponent(appConfig.geminiApiKey)}`;

  const prompt =
    "Extract fertilizer purchase invoice fields for Mahadhan / Deepak Fertilisers. " +
    "Return ONLY JSON with keys: invoiceNumber, invoiceDate (YYYY-MM-DD if possible), " +
    "dealerName, amount (number), confidence (0-1), lines (array of {productName, quantity, amount}). " +
    "Prefer product names as printed. Include purchase lines only. " +
    "If a field is unreadable, still return best effort and lower confidence.";

  const response = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      contents: [
        {
          role: "user",
          parts: [
            { text: prompt },
            {
              inline_data: {
                mime_type: mimeType,
                data: input.bytes.toString("base64"),
              },
            },
          ],
        },
      ],
      generationConfig: {
        temperature: 0,
        responseMimeType: "application/json",
      },
    }),
  });

  if (!response.ok) {
    const detail = await response.text();
    throw new Error(`Gemini OCR failed (${response.status}): ${detail.slice(0, 300)}`);
  }

  const payload = (await response.json()) as {
    candidates?: Array<{
      content?: { parts?: Array<{ text?: string }> };
    }>;
  };
  const content = payload.candidates?.[0]?.content?.parts
    ?.map((part) => part.text ?? "")
    .join("\n")
    .trim();

  if (!content) {
    throw new Error("Gemini OCR returned an empty response.");
  }

  const parsed = extractedSchema.parse(extractJsonObject(content));
  return {
    ...parsed,
    provider: "gemini",
  };
}

/**
 * Extract invoice fields from an uploaded file.
 * Uses Gemini when GEMINI_API_KEY is set; otherwise the deterministic stub.
 */
export async function extractInvoiceFromFile(input: {
  fileName: string;
  fileSize: number;
  mimeType?: string;
  bytes?: Buffer;
}): Promise<ExtractedInvoice> {
  if (appConfig.geminiApiKey && input.bytes && input.bytes.length > 0) {
    try {
      return await geminiExtract({
        fileName: input.fileName,
        mimeType: input.mimeType || "image/jpeg",
        bytes: input.bytes,
      });
    } catch (error) {
      console.error("[ocr] Gemini extraction failed, using stub", error);
      const stub = stubExtract(input);
      return {
        ...stub,
        confidence: Math.min(stub.confidence, 0.45),
        dealerName: `${stub.dealerName} (OCR fallback)`,
      };
    }
  }

  return stubExtract(input);
}
