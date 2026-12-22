module.exports=[(()=>{"use strict";return["[project]/src/app/api/claim/route.ts [app-route] (ecmascript)",((__turbopack_context__) => {


__turbopack_context__.s([
    "POST",
    ()=>POST
]);
var __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$next$2f$server$2e$js__$5b$app$2d$route$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/node_modules/next/server.js [app-route] (ecmascript)");
var __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$otp$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/src/lib/otp.ts [app-route] (ecmascript)");
var __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$submissions$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/src/lib/submissions.ts [app-route] (ecmascript)");
;
;
;
async function POST(request) {
    try {
        const form = await request.formData();
        const farmerName = String(form.get("farmerName") ?? "").trim();
        const pinCode = String(form.get("pinCode") ?? "").trim();
        const mobile = String(form.get("mobile") ?? "").trim();
        const otp = String(form.get("otp") ?? "").trim();
        const source = String(form.get("source") ?? "").trim() || null;
        const ref = String(form.get("ref") ?? "").trim() || null;
        const campaign = String(form.get("campaign") ?? "").trim() || null;
        const typedReferral = String(form.get("typedReferral") ?? "").trim() || null;
        const file = form.get("invoice");
        if (!farmerName || !pinCode || !mobile || !otp) {
            return __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$next$2f$server$2e$js__$5b$app$2d$route$5d$__$28$ecmascript$29$__["NextResponse"].json({
                ok: false,
                message: "Name, PIN code, mobile and OTP are required."
            }, {
                status: 400
            });
        }
        if (!/^\d{6}$/.test(pinCode)) {
            return __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$next$2f$server$2e$js__$5b$app$2d$route$5d$__$28$ecmascript$29$__["NextResponse"].json({
                ok: false,
                message: "PIN code must be 6 digits."
            }, {
                status: 400
            });
        }
        if (!(file instanceof File) || file.size === 0) {
            return __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$next$2f$server$2e$js__$5b$app$2d$route$5d$__$28$ecmascript$29$__["NextResponse"].json({
                ok: false,
                message: "Upload a clear photo or PDF of the invoice."
            }, {
                status: 400
            });
        }
        const otpResult = await (0, __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$otp$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__["assertMobileVerified"])(mobile, otp);
        if (!otpResult.ok) {
            return __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$next$2f$server$2e$js__$5b$app$2d$route$5d$__$28$ecmascript$29$__["NextResponse"].json({
                ok: false,
                message: "Verify your mobile with a valid OTP before submitting."
            }, {
                status: 400
            });
        }
        const submission = await (0, __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$submissions$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__["createSubmission"])({
            farmerName,
            pinCode,
            mobile: otpResult.mobile,
            source,
            ref,
            campaign,
            typedReferral,
            file
        });
        return __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$next$2f$server$2e$js__$5b$app$2d$route$5d$__$28$ecmascript$29$__["NextResponse"].json({
            ok: true,
            submission: {
                id: submission.id,
                status: submission.status,
                rejectionReason: submission.rejectionReason,
                points: submission.pointsCalculated,
                transactionId: submission.reward?.transactionId ?? null,
                referralId: submission.referralId,
                channel: submission.channel,
                invoiceNumber: submission.invoice?.invoiceNumber ?? null,
                confidence: submission.invoice?.confidence ?? null
            }
        });
    } catch (error) {
        console.error(error);
        const message = error instanceof Error ? error.message : "Submission failed.";
        return __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$next$2f$server$2e$js__$5b$app$2d$route$5d$__$28$ecmascript$29$__["NextResponse"].json({
            ok: false,
            message
        }, {
            status: 500
        });
    }
}
}),"[project]/src/lib/audit.ts [app-route] (ecmascript)",((__turbopack_context__) => {


__turbopack_context__.s([
    "writeAudit",
    ()=>writeAudit
]);
var __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$prisma$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/src/lib/prisma.ts [app-route] (ecmascript)");
;
async function writeAudit(input) {
    return __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$prisma$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__["prisma"].auditEvent.create({
        data: {
            submissionId: input.submissionId,
            action: input.action,
            detail: input.detail,
            actor: input.actor ?? "system"
        }
    });
}
}),"[project]/src/lib/config.ts [app-route] (ecmascript)",((__turbopack_context__) => {


__turbopack_context__.s([
    "appConfig",
    ()=>appConfig,
    "claimUrl",
    ()=>claimUrl
]);
const appConfig = {
    baseUrl: process.env.APP_BASE_URL ?? "http://localhost:3000",
    whatsappVerifyToken: process.env.WHATSAPP_VERIFY_TOKEN ?? "mahadhan-dev-verify",
    otpDevMode: process.env.OTP_DEV_MODE !== "false",
    aiConfidenceThreshold: Number(process.env.AI_CONFIDENCE_THRESHOLD ?? "0.7"),
    mahadhanApiMock: process.env.MAHADHAN_API_MOCK !== "false"
};
function claimUrl(params) {
    const url = new URL("/claim", appConfig.baseUrl);
    if (params.source) url.searchParams.set("source", params.source);
    if (params.ref) url.searchParams.set("ref", params.ref);
    if (params.campaign) url.searchParams.set("campaign", params.campaign);
    return url.toString();
}
}),"[project]/src/lib/mahadhan.ts [app-route] (ecmascript)",((__turbopack_context__) => {


__turbopack_context__.s([
    "creditRewardPoints",
    ()=>creditRewardPoints
]);
var __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$config$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/src/lib/config.ts [app-route] (ecmascript)");
var __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$nanoid$2f$index$2e$js__$5b$app$2d$route$5d$__$28$ecmascript$29$__$3c$locals$3e$__ = __turbopack_context__.i("[project]/node_modules/nanoid/index.js [app-route] (ecmascript) <locals>");
;
;
async function creditRewardPoints(input) {
    if (!__TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$config$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__["appConfig"].mahadhanApiMock) {
        throw new Error("Mahadhan API is not configured yet.");
    }
    // Simulate a short network hop.
    await new Promise((resolve)=>setTimeout(resolve, 150));
    return {
        ok: true,
        transactionId: `MDH-${(0, __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$nanoid$2f$index$2e$js__$5b$app$2d$route$5d$__$28$ecmascript$29$__$3c$locals$3e$__["nanoid"])(10).toUpperCase()}`,
        mobile: input.mobile,
        points: input.points,
        message: "Points credited to the registered Mahadhan account."
    };
}
}),"[project]/src/lib/ocr.ts [app-route] (ecmascript)",((__turbopack_context__) => {


/**
 * Phase 1 OCR stub.
 * Replace extractInvoiceFromFile with a real vision/OCR provider in production.
 * The stub invents plausible Mahadhan line items so the validation pipeline can be tested.
 */ __turbopack_context__.s([
    "extractInvoiceFromFile",
    ()=>extractInvoiceFromFile
]);
function hashSeed(input) {
    let hash = 0;
    for(let i = 0; i < input.length; i += 1){
        hash = hash * 31 + input.charCodeAt(i) >>> 0;
    }
    return hash;
}
async function extractInvoiceFromFile(input) {
    const seed = hashSeed(`${input.fileName}:${input.fileSize}`);
    const invoiceNumber = `INV-${String(seed % 1000000).padStart(6, "0")}`;
    // Deterministic scenarios from file name for demos / tests.
    const lower = input.fileName.toLowerCase();
    if (lower.includes("reject") || lower.includes("invalid")) {
        return {
            invoiceNumber,
            invoiceDate: new Date().toISOString().slice(0, 10),
            dealerName: "Unknown Dealer",
            amount: 500,
            confidence: 0.42,
            lines: [
                {
                    productName: "Generic Fertilizer Mix",
                    quantity: 2,
                    amount: 500
                }
            ]
        };
    }
    if (lower.includes("review") || lower.includes("blurry")) {
        return {
            invoiceNumber,
            invoiceDate: new Date().toISOString().slice(0, 10),
            dealerName: "Shree Agro Agency",
            amount: 3200,
            confidence: 0.55,
            lines: [
                {
                    productName: "Mahadhan NPK 50kg",
                    quantity: 2,
                    amount: 3200
                }
            ]
        };
    }
    const catalog = [
        {
            productName: "Mahadhan Urea 45kg",
            quantity: 4,
            amount: 2400,
            pointsHint: 25
        },
        {
            productName: "Mahadhan DAP 50kg",
            quantity: 2,
            amount: 2800,
            pointsHint: 35
        },
        {
            productName: "Mahadhan NPK 50kg",
            quantity: 3,
            amount: 4500,
            pointsHint: 40
        }
    ];
    const pick = catalog[seed % catalog.length];
    return {
        invoiceNumber,
        invoiceDate: new Date().toISOString().slice(0, 10),
        dealerName: "Mahadhan Authorised Dealer",
        amount: pick.amount,
        confidence: 0.88 + seed % 10 / 100,
        lines: [
            {
                productName: pick.productName,
                quantity: pick.quantity,
                amount: pick.amount
            }
        ]
    };
}
}),"[project]/src/lib/otp.ts [app-route] (ecmascript)",((__turbopack_context__) => {


__turbopack_context__.s([
    "assertMobileVerified",
    ()=>assertMobileVerified,
    "isValidIndianMobile",
    ()=>isValidIndianMobile,
    "issueOtp",
    ()=>issueOtp,
    "verifyOtp",
    ()=>verifyOtp
]);
var __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$prisma$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/src/lib/prisma.ts [app-route] (ecmascript)");
var __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$config$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/src/lib/config.ts [app-route] (ecmascript)");
;
;
function normalizeMobile(mobile) {
    return mobile.replace(/\D/g, "").slice(-10);
}
function isValidIndianMobile(mobile) {
    return /^[6-9]\d{9}$/.test(normalizeMobile(mobile));
}
async function issueOtp(mobileRaw) {
    const mobile = normalizeMobile(mobileRaw);
    if (!isValidIndianMobile(mobile)) {
        throw new Error("Enter a valid 10-digit mobile number.");
    }
    const code = __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$config$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__["appConfig"].otpDevMode ? "123456" : String(Math.floor(100000 + Math.random() * 900000));
    const expiresAt = new Date(Date.now() + 10 * 60 * 1000);
    await __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$prisma$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__["prisma"].otpChallenge.create({
        data: {
            mobile,
            code,
            expiresAt
        }
    });
    return {
        mobile,
        expiresAt,
        // Exposed only in dev so the claim page can be tested without SMS.
        debugCode: __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$config$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__["appConfig"].otpDevMode ? code : undefined
    };
}
async function verifyOtp(mobileRaw, code) {
    const mobile = normalizeMobile(mobileRaw);
    const normalizedCode = code.replace(/\s+/g, "").trim();
    const latest = await __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$prisma$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__["prisma"].otpChallenge.findFirst({
        where: {
            mobile
        },
        orderBy: {
            createdAt: "desc"
        }
    });
    if (!latest) {
        return {
            ok: false,
            mobile,
            message: "Send OTP first, then enter the code."
        };
    }
    if (latest.expiresAt.getTime() <= Date.now()) {
        return {
            ok: false,
            mobile,
            message: "OTP expired. Click Send OTP again."
        };
    }
    if (latest.code !== normalizedCode) {
        return {
            ok: false,
            mobile,
            message: __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$config$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__["appConfig"].otpDevMode ? "Wrong OTP. In local dev use 123456." : "Invalid OTP."
        };
    }
    const challenge = latest;
    if (!challenge.verified) {
        await __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$prisma$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__["prisma"].otpChallenge.update({
            where: {
                id: challenge.id
            },
            data: {
                verified: true
            }
        });
    }
    return {
        ok: true,
        mobile,
        message: "Mobile verified."
    };
}
async function assertMobileVerified(mobileRaw, code) {
    const mobile = normalizeMobile(mobileRaw);
    if (code) {
        const byCode = await verifyOtp(mobile, code);
        if (byCode.ok) return byCode;
    }
    const recent = await __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$prisma$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__["prisma"].otpChallenge.findFirst({
        where: {
            mobile,
            verified: true,
            createdAt: {
                gt: new Date(Date.now() - 15 * 60 * 1000)
            }
        },
        orderBy: {
            createdAt: "desc"
        }
    });
    if (!recent) {
        return {
            ok: false,
            mobile,
            message: "Verify your mobile with a valid OTP before submitting."
        };
    }
    return {
        ok: true,
        mobile,
        message: "Mobile verified."
    };
}
}),"[project]/src/lib/prisma.ts [app-route] (ecmascript)",((__turbopack_context__) => {


__turbopack_context__.s([
    "prisma",
    ()=>prisma
]);
var __TURBOPACK__imported__module__$5b$externals$5d2f40$prisma$2f$client__$5b$external$5d$__$2840$prisma$2f$client$2c$__cjs$2c$__$5b$project$5d2f$node_modules$2f40$prisma$2f$client$29$__ = __turbopack_context__.i("[externals]/@prisma/client [external] (@prisma/client, cjs, [project]/node_modules/@prisma/client)");
;
const globalForPrisma = globalThis;
const prisma = globalForPrisma.prisma ?? new __TURBOPACK__imported__module__$5b$externals$5d2f40$prisma$2f$client__$5b$external$5d$__$2840$prisma$2f$client$2c$__cjs$2c$__$5b$project$5d2f$node_modules$2f40$prisma$2f$client$29$__["PrismaClient"]({
    log: ("TURBOPACK compile-time truthy", 1) ? [
        "error",
        "warn"
    ] : "TURBOPACK unreachable"
});
if ("TURBOPACK compile-time truthy", 1) {
    globalForPrisma.prisma = prisma;
}
}),"[project]/src/lib/referral.ts [app-route] (ecmascript)",((__turbopack_context__) => {


__turbopack_context__.s([
    "resolveReferral",
    ()=>resolveReferral
]);
var __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$prisma$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/src/lib/prisma.ts [app-route] (ecmascript)");
;
async function resolveReferral(input) {
    const linkRef = input.refFromUrl?.trim().toUpperCase() || null;
    const typed = input.typedReferral?.trim().toUpperCase() || null;
    let referralId = linkRef;
    let referralConflict = false;
    if (linkRef && typed && linkRef !== typed) {
        referralConflict = true;
        referralId = linkRef;
    } else if (!linkRef && typed) {
        referralId = typed;
    }
    const influencer = referralId ? await __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$prisma$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__["prisma"].influencer.findFirst({
        where: {
            referralId,
            active: true
        }
    }) : null;
    return {
        referralId: influencer?.referralId ?? referralId,
        influencerId: influencer?.id ?? null,
        typedReferral: typed,
        referralConflict
    };
}
}),"[project]/src/lib/submissions.ts [app-route] (ecmascript)",((__turbopack_context__) => {


__turbopack_context__.s([
    "createSubmission",
    ()=>createSubmission
]);
var __TURBOPACK__imported__module__$5b$externals$5d2f$fs$2f$promises__$5b$external$5d$__$28$fs$2f$promises$2c$__cjs$29$__ = __turbopack_context__.i("[externals]/fs/promises [external] (fs/promises, cjs)");
var __TURBOPACK__imported__module__$5b$externals$5d2f$path__$5b$external$5d$__$28$path$2c$__cjs$29$__ = __turbopack_context__.i("[externals]/path [external] (path, cjs)");
var __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$prisma$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/src/lib/prisma.ts [app-route] (ecmascript)");
var __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$ocr$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/src/lib/ocr.ts [app-route] (ecmascript)");
var __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$validation$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/src/lib/validation.ts [app-route] (ecmascript)");
var __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$referral$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/src/lib/referral.ts [app-route] (ecmascript)");
var __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$mahadhan$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/src/lib/mahadhan.ts [app-route] (ecmascript)");
var __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$audit$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/src/lib/audit.ts [app-route] (ecmascript)");
;
;
;
;
;
;
;
;
async function createSubmission(input) {
    const referral = await (0, __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$referral$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__["resolveReferral"])({
        refFromUrl: input.ref,
        typedReferral: input.typedReferral
    });
    const channel = referral.influencerId ? "influencer" : input.source?.trim() || "direct";
    const farmer = await __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$prisma$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__["prisma"].farmer.upsert({
        where: {
            mobile: input.mobile
        },
        update: {
            name: input.farmerName,
            pinCode: input.pinCode
        },
        create: {
            mobile: input.mobile,
            name: input.farmerName,
            pinCode: input.pinCode
        }
    });
    const bytes = Buffer.from(await input.file.arrayBuffer());
    const uploadsDir = __TURBOPACK__imported__module__$5b$externals$5d2f$path__$5b$external$5d$__$28$path$2c$__cjs$29$__["default"].join(process.cwd(), "uploads");
    await (0, __TURBOPACK__imported__module__$5b$externals$5d2f$fs$2f$promises__$5b$external$5d$__$28$fs$2f$promises$2c$__cjs$29$__["mkdir"])(uploadsDir, {
        recursive: true
    });
    const safeName = input.file.name.replace(/[^a-zA-Z0-9._-]/g, "_");
    const storedName = `${Date.now()}-${safeName}`;
    const filePath = __TURBOPACK__imported__module__$5b$externals$5d2f$path__$5b$external$5d$__$28$path$2c$__cjs$29$__["default"].join(uploadsDir, storedName);
    await (0, __TURBOPACK__imported__module__$5b$externals$5d2f$fs$2f$promises__$5b$external$5d$__$28$fs$2f$promises$2c$__cjs$29$__["writeFile"])(filePath, bytes);
    const submission = await __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$prisma$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__["prisma"].submission.create({
        data: {
            channel,
            campaignId: input.campaign || null,
            referralId: referral.referralId,
            typedReferral: referral.typedReferral,
            referralConflict: referral.referralConflict,
            status: "SUBMITTED",
            farmerName: input.farmerName,
            pinCode: input.pinCode,
            mobile: input.mobile,
            farmerId: farmer.id,
            influencerId: referral.influencerId,
            invoice: {
                create: {
                    filePath: `/api/uploads/${storedName}`,
                    fileName: input.file.name,
                    mimeType: input.file.type || "application/octet-stream"
                }
            }
        },
        include: {
            invoice: true
        }
    });
    await (0, __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$audit$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__["writeAudit"])({
        submissionId: submission.id,
        action: "SUBMITTED",
        detail: `channel=${channel}; referral=${referral.referralId ?? "none"}`
    });
    const extracted = await (0, __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$ocr$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__["extractInvoiceFromFile"])({
        fileName: input.file.name,
        fileSize: bytes.length
    });
    const validation = await (0, __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$validation$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__["validateExtractedInvoice"])(extracted);
    await __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$prisma$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__["prisma"].invoice.update({
        where: {
            id: submission.invoice.id
        },
        data: {
            invoiceNumber: extracted.invoiceNumber,
            invoiceDate: extracted.invoiceDate,
            dealerName: extracted.dealerName,
            amount: extracted.amount,
            confidence: extracted.confidence,
            extractedJson: JSON.stringify(extracted),
            duplicateOfId: validation.duplicateOfId,
            lines: {
                create: validation.lines.map((line)=>({
                        productName: line.productName,
                        quantity: line.quantity,
                        amount: line.amount,
                        matchedSku: line.matchedSku,
                        eligible: line.eligible
                    }))
            }
        }
    });
    await (0, __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$audit$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__["writeAudit"])({
        submissionId: submission.id,
        action: "EXTRACTED",
        detail: `invoice=${extracted.invoiceNumber}; confidence=${extracted.confidence}`
    });
    let status = validation.status;
    let rejectionReason = validation.rejectionReason ?? null;
    let points = validation.points;
    if (status === "APPROVED") {
        const credit = await (0, __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$mahadhan$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__["creditRewardPoints"])({
            mobile: input.mobile,
            points,
            submissionId: submission.id
        });
        await __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$prisma$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__["prisma"].reward.create({
            data: {
                submissionId: submission.id,
                points,
                transactionId: credit.transactionId,
                status: "CREDITED",
                creditedAt: new Date()
            }
        });
        status = "CREDITED";
        await (0, __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$audit$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__["writeAudit"])({
            submissionId: submission.id,
            action: "CREDITED",
            detail: `points=${points}; txn=${credit.transactionId}`
        });
    } else {
        if (points > 0) {
            await __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$prisma$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__["prisma"].reward.create({
                data: {
                    submissionId: submission.id,
                    points,
                    status: status === "MANUAL_REVIEW" ? "PENDING" : "BLOCKED"
                }
            });
        }
        await (0, __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$audit$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__["writeAudit"])({
            submissionId: submission.id,
            action: status,
            detail: rejectionReason ?? undefined
        });
    }
    const updated = await __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$prisma$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__["prisma"].submission.update({
        where: {
            id: submission.id
        },
        data: {
            status,
            rejectionReason,
            pointsCalculated: points
        },
        include: {
            invoice: {
                include: {
                    lines: true
                }
            },
            reward: true,
            influencer: true
        }
    });
    return updated;
}
}),"[project]/src/lib/validation.ts [app-route] (ecmascript)",((__turbopack_context__) => {


__turbopack_context__.s([
    "validateExtractedInvoice",
    ()=>validateExtractedInvoice
]);
var __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$prisma$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/src/lib/prisma.ts [app-route] (ecmascript)");
var __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$config$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/src/lib/config.ts [app-route] (ecmascript)");
;
;
function normalize(text) {
    return text.toLowerCase().replace(/[^a-z0-9]+/g, " ").trim();
}
async function validateExtractedInvoice(extracted) {
    const products = await __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$prisma$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__["prisma"].product.findMany({
        where: {
            active: true
        }
    });
    const lines = extracted.lines.map((line)=>{
        const hay = normalize(line.productName);
        const match = products.find((product)=>{
            const keys = product.keywords.split(",").map((k)=>normalize(k));
            return keys.some((key)=>hay.includes(key) || key.includes(hay));
        });
        return {
            productName: line.productName,
            quantity: line.quantity,
            amount: line.amount,
            matchedSku: match?.sku ?? null,
            eligible: Boolean(match),
            pointsPerUnit: match?.pointsPerUnit ?? 0
        };
    });
    const eligibleLines = lines.filter((line)=>line.eligible);
    if (eligibleLines.length === 0) {
        return {
            status: "REJECTED",
            rejectionReason: "No eligible Mahadhan / Deepak product found on the invoice.",
            points: 0,
            lines
        };
    }
    const lineTotal = eligibleLines.reduce((sum, line)=>sum + (line.amount ?? 0), 0);
    if (extracted.amount && Math.abs(lineTotal - extracted.amount) > 1) {
        return {
            status: "MANUAL_REVIEW",
            rejectionReason: "Line amounts do not match the invoice total.",
            points: 0,
            lines
        };
    }
    if (extracted.invoiceNumber) {
        const duplicate = await __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$prisma$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__["prisma"].invoice.findFirst({
            where: {
                invoiceNumber: extracted.invoiceNumber,
                submission: {
                    status: {
                        in: [
                            "APPROVED",
                            "CREDITED",
                            "MANUAL_REVIEW"
                        ]
                    }
                }
            },
            include: {
                submission: true
            }
        });
        if (duplicate) {
            return {
                status: "REJECTED",
                rejectionReason: `Duplicate invoice. Already claimed under submission ${duplicate.submissionId}.`,
                points: 0,
                lines,
                duplicateOfId: duplicate.id
            };
        }
    }
    const points = eligibleLines.reduce((sum, line)=>{
        const qty = line.quantity ?? 0;
        return sum + Math.round(qty * line.pointsPerUnit);
    }, 0);
    if (extracted.confidence < __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$config$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__["appConfig"].aiConfidenceThreshold) {
        return {
            status: "MANUAL_REVIEW",
            rejectionReason: "AI confidence is below the approval threshold.",
            points,
            lines
        };
    }
    return {
        status: "APPROVED",
        points,
        lines
    };
}
})]})(),"[externals]/crypto [external] (crypto, cjs)",((__turbopack_context__, module, exports) => {

var mod = __turbopack_context__.x("crypto", () => require("crypto"));

module.exports = mod;
}),"[externals]/fs/promises [external] (fs/promises, cjs)",((__turbopack_context__, module, exports) => {

var mod = __turbopack_context__.x("fs/promises", () => require("fs/promises"));

module.exports = mod;
}),"[externals]/next/dist/compiled/@opentelemetry/api [external] (next/dist/compiled/@opentelemetry/api, cjs)",((__turbopack_context__, module, exports) => {

var mod = __turbopack_context__.x("next/dist/compiled/@opentelemetry/api", () => require("next/dist/compiled/@opentelemetry/api"));

module.exports = mod;
}),"[externals]/next/dist/compiled/next-server/app-page-turbo.runtime.dev.js [external] (next/dist/compiled/next-server/app-page-turbo.runtime.dev.js, cjs)",((__turbopack_context__, module, exports) => {

var mod = __turbopack_context__.x("next/dist/compiled/next-server/app-page-turbo.runtime.dev.js", () => require("next/dist/compiled/next-server/app-page-turbo.runtime.dev.js"));

module.exports = mod;
}),"[externals]/next/dist/compiled/next-server/app-route-turbo.runtime.dev.js [external] (next/dist/compiled/next-server/app-route-turbo.runtime.dev.js, cjs)",((__turbopack_context__, module, exports) => {

var mod = __turbopack_context__.x("next/dist/compiled/next-server/app-route-turbo.runtime.dev.js", () => require("next/dist/compiled/next-server/app-route-turbo.runtime.dev.js"));

module.exports = mod;
}),"[externals]/next/dist/server/app-render/action-async-storage.external.js [external] (next/dist/server/app-render/action-async-storage.external.js, cjs)",((__turbopack_context__, module, exports) => {

var mod = __turbopack_context__.x("next/dist/server/app-render/action-async-storage.external.js", () => require("next/dist/server/app-render/action-async-storage.external.js"));

module.exports = mod;
}),"[externals]/next/dist/server/app-render/after-task-async-storage.external.js [external] (next/dist/server/app-render/after-task-async-storage.external.js, cjs)",((__turbopack_context__, module, exports) => {

var mod = __turbopack_context__.x("next/dist/server/app-render/after-task-async-storage.external.js", () => require("next/dist/server/app-render/after-task-async-storage.external.js"));

module.exports = mod;
}),"[externals]/next/dist/server/app-render/work-async-storage.external.js [external] (next/dist/server/app-render/work-async-storage.external.js, cjs)",((__turbopack_context__, module, exports) => {

var mod = __turbopack_context__.x("next/dist/server/app-render/work-async-storage.external.js", () => require("next/dist/server/app-render/work-async-storage.external.js"));

module.exports = mod;
}),"[externals]/next/dist/server/app-render/work-unit-async-storage.external.js [external] (next/dist/server/app-render/work-unit-async-storage.external.js, cjs)",((__turbopack_context__, module, exports) => {

var mod = __turbopack_context__.x("next/dist/server/app-render/work-unit-async-storage.external.js", () => require("next/dist/server/app-render/work-unit-async-storage.external.js"));

module.exports = mod;
}),"[externals]/next/dist/server/runtime-reacts.external.js [external] (next/dist/server/runtime-reacts.external.js, cjs)",((__turbopack_context__, module, exports) => {

var mod = __turbopack_context__.x("next/dist/server/runtime-reacts.external.js", () => require("next/dist/server/runtime-reacts.external.js"));

module.exports = mod;
}),"[externals]/next/dist/shared/lib/no-fallback-error.external.js [external] (next/dist/shared/lib/no-fallback-error.external.js, cjs)",((__turbopack_context__, module, exports) => {

var mod = __turbopack_context__.x("next/dist/shared/lib/no-fallback-error.external.js", () => require("next/dist/shared/lib/no-fallback-error.external.js"));

module.exports = mod;
}),"[externals]/node:stream [external] (node:stream, cjs)",((__turbopack_context__, module, exports) => {

var mod = __turbopack_context__.x("node:stream", () => require("node:stream"));

module.exports = mod;
}),"[externals]/path [external] (path, cjs)",((__turbopack_context__, module, exports) => {

var mod = __turbopack_context__.x("path", () => require("path"));

module.exports = mod;
})];

//# sourceMappingURL=%5Broot-of-the-server%5D__1-0mzfu2xcmg3._.js.map