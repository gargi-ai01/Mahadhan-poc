module.exports=[(()=>{"use strict";return["[project]/src/app/api/claim/route.ts [app-route] (ecmascript)",((__turbopack_context__) => {


__turbopack_context__.s([
    "POST",
    ()=>POST
]);
var __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$next$2f$server$2e$js__$5b$app$2d$route$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/node_modules/next/server.js [app-route] (ecmascript)");
var __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$config$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/src/lib/config.ts [app-route] (ecmascript)");
var __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$otp$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/src/lib/otp.ts [app-route] (ecmascript)");
var __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$submissions$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/src/lib/submissions.ts [app-route] (ecmascript)");
;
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
        if (!farmerName || !pinCode || !mobile) {
            return __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$next$2f$server$2e$js__$5b$app$2d$route$5d$__$28$ecmascript$29$__["NextResponse"].json({
                ok: false,
                message: "Name, phone number and PIN code are required."
            }, {
                status: 400
            });
        }
        if (!(0, __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$otp$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__["isValidIndianMobile"])(mobile)) {
            return __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$next$2f$server$2e$js__$5b$app$2d$route$5d$__$28$ecmascript$29$__["NextResponse"].json({
                ok: false,
                message: "Enter a valid 10-digit mobile number."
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
        // Farmer form no longer shows OTP. In local/dev mode we issue it on submit.
        let otpToUse = otp;
        if (!otpToUse && __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$config$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__["appConfig"].otpDevMode) {
            const issued = await (0, __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$otp$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__["issueOtp"])(mobile);
            otpToUse = issued.debugCode ?? "123456";
        }
        if (!otpToUse) {
            return __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$next$2f$server$2e$js__$5b$app$2d$route$5d$__$28$ecmascript$29$__["NextResponse"].json({
                ok: false,
                message: "Mobile OTP is required. Enable OTP_DEV_MODE or send an OTP first."
            }, {
                status: 400
            });
        }
        const otpResult = await (0, __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$otp$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__["assertMobileVerified"])(mobile, otpToUse);
        if (!otpResult.ok) {
            return __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$next$2f$server$2e$js__$5b$app$2d$route$5d$__$28$ecmascript$29$__["NextResponse"].json({
                ok: false,
                message: otpResult.message ?? "Could not verify this mobile number."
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
    whatsappSendEnabled: process.env.WHATSAPP_SEND_ENABLED === "true",
    otpDevMode: process.env.OTP_DEV_MODE !== "false",
    smsProviderUrl: process.env.SMS_PROVIDER_URL ?? "",
    smsProviderToken: process.env.SMS_PROVIDER_TOKEN ?? "",
    aiConfidenceThreshold: Number(process.env.AI_CONFIDENCE_THRESHOLD ?? "0.7"),
    mahadhanApiMock: process.env.MAHADHAN_API_MOCK !== "false",
    geminiApiKey: process.env.GEMINI_API_KEY ?? "",
    geminiModel: process.env.GEMINI_MODEL ?? "gemini-2.0-flash",
    adminPassword: process.env.ADMIN_PASSWORD ?? "mahadhan-admin",
    adminSessionSecret: process.env.ADMIN_SESSION_SECRET ?? "mahadhan-dev-session-secret-change-me"
};
function claimUrl(params) {
    const url = new URL("/claim", appConfig.baseUrl);
    if (params.source) url.searchParams.set("source", params.source);
    if (params.ref) url.searchParams.set("ref", params.ref);
    if (params.campaign) url.searchParams.set("campaign", params.campaign);
    return url.toString();
}
}),"[project]/src/lib/fraud.ts [app-route] (ecmascript)",((__turbopack_context__) => {


__turbopack_context__.s([
    "applyHardRejects",
    ()=>applyHardRejects,
    "detectAmountAnomaly",
    ()=>detectAmountAnomaly,
    "detectRapidResubmits",
    ()=>detectRapidResubmits,
    "detectSuspiciousFile",
    ()=>detectSuspiciousFile,
    "validatePinCode",
    ()=>validatePinCode
]);
var __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$prisma$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/src/lib/prisma.ts [app-route] (ecmascript)");
;
const VALID_PIN_PREFIXES = new Set([
    "40",
    "41",
    "42",
    "43",
    "44",
    "13",
    "12",
    "56",
    "57",
    "58",
    "59",
    "60",
    "70",
    "71",
    "72",
    "73",
    "74",
    "75",
    "76",
    "77",
    "78",
    "79",
    "80",
    "81",
    "82",
    "83",
    "84",
    "85"
]);
function validatePinCode(pinCode) {
    if (!/^\d{6}$/.test(pinCode)) {
        return {
            code: "PIN_FORMAT",
            severity: "reject",
            message: "PIN code must be exactly 6 digits."
        };
    }
    if (/^(\d)\1{5}$/.test(pinCode)) {
        return {
            code: "PIN_REPEATED",
            severity: "reject",
            message: "PIN code looks invalid."
        };
    }
    const prefix = pinCode.slice(0, 2);
    if (!VALID_PIN_PREFIXES.has(prefix)) {
        return {
            code: "PIN_UNKNOWN_REGION",
            severity: "review",
            message: "PIN code is outside the usual operating regions."
        };
    }
    return null;
}
async function detectRapidResubmits(mobile) {
    const since = new Date(Date.now() - 15 * 60 * 1000);
    const recent = await __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$prisma$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__["prisma"].submission.count({
        where: {
            mobile,
            createdAt: {
                gt: since
            }
        }
    });
    if (recent >= 3) {
        return {
            code: "RAPID_RESUBMIT",
            severity: "review",
            message: "Multiple invoices submitted from this mobile in the last 15 minutes."
        };
    }
    return null;
}
function detectSuspiciousFile(input) {
    if (input.fileSize < 800) {
        return {
            code: "FILE_TOO_SMALL",
            severity: "review",
            message: "Uploaded file is unusually small for an invoice photo."
        };
    }
    if (input.fileSize > 12 * 1024 * 1024) {
        return {
            code: "FILE_TOO_LARGE",
            severity: "reject",
            message: "Uploaded file is larger than 12 MB."
        };
    }
    return null;
}
function detectAmountAnomaly(amount) {
    if (amount == null) return null;
    if (amount <= 0) {
        return {
            code: "AMOUNT_ZERO",
            severity: "reject",
            message: "Invoice amount must be greater than zero."
        };
    }
    if (amount > 250000) {
        return {
            code: "AMOUNT_HIGH",
            severity: "review",
            message: "Invoice amount is unusually high."
        };
    }
    return null;
}
function applyHardRejects(current, signals) {
    if (current.status === "REJECTED") return current;
    const hard = signals.find((s)=>s.severity === "reject");
    if (hard) {
        return {
            status: "REJECTED",
            rejectionReason: hard.message
        };
    }
    return current;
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
}),"[project]/src/lib/messaging.ts [app-route] (ecmascript)",((__turbopack_context__) => {


__turbopack_context__.s([
    "enqueueWhatsAppMessage",
    ()=>enqueueWhatsAppMessage,
    "rewardCreditMessage",
    ()=>rewardCreditMessage,
    "welcomeClaimMessage",
    ()=>welcomeClaimMessage
]);
var __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$prisma$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/src/lib/prisma.ts [app-route] (ecmascript)");
var __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$config$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/src/lib/config.ts [app-route] (ecmascript)");
var __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$audit$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/src/lib/audit.ts [app-route] (ecmascript)");
;
;
;
function normalizeMobile(mobile) {
    return mobile.replace(/\D/g, "").slice(-10);
}
async function enqueueWhatsAppMessage(input) {
    const toMobile = normalizeMobile(input.toMobile);
    const message = await __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$prisma$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__["prisma"].outboundMessage.create({
        data: {
            channel: "whatsapp",
            toMobile,
            templateKey: input.templateKey,
            body: input.body,
            submissionId: input.submissionId,
            status: __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$config$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__["appConfig"].whatsappSendEnabled ? "QUEUED" : "LOGGED"
        }
    });
    if (__TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$config$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__["appConfig"].whatsappSendEnabled) {
        // Placeholder for Cloud API send. Keep LOGGED/QUEUED until credentials land.
        console.info("[whatsapp] queued for provider send", {
            id: message.id,
            to: toMobile,
            template: input.templateKey
        });
    } else {
        console.info("[whatsapp] logged outbound (provider not configured)", {
            id: message.id,
            to: toMobile,
            template: input.templateKey
        });
    }
    if (input.submissionId) {
        await (0, __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$audit$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__["writeAudit"])({
            submissionId: input.submissionId,
            action: "WHATSAPP_QUEUED",
            detail: `${input.templateKey} → ${toMobile}; status=${message.status}`
        });
    }
    return message;
}
function welcomeClaimMessage(link) {
    return `Welcome to Mahadhan.\n\n` + `Earn reward points on your Mahadhan fertilizer purchases.\n\n` + `Open the link, upload your purchase invoice, and submit your details.\n\n` + `${link}`;
}
function rewardCreditMessage(input) {
    return `Thank you for choosing Mahadhan.\n\n` + `Your invoice is verified. ${input.points} reward points are credited to your Mahadhan account on this mobile number.\n\n` + `Transaction ID: ${input.transactionId}`;
}
}),"[project]/src/lib/ocr.ts [app-route] (ecmascript)",((__turbopack_context__) => {


__turbopack_context__.s([
    "extractInvoiceFromFile",
    ()=>extractInvoiceFromFile
]);
var __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$zod$2f$v4$2f$classic$2f$external$2e$js__$5b$app$2d$route$5d$__$28$ecmascript$29$__$3c$export__$2a$__as__z__$2e$object$3e$__ = __turbopack_context__.i("[project]/node_modules/zod/v4/classic/external.js [app-route] (ecmascript) <export * as z .object>");
var __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$zod$2f$v4$2f$classic$2f$external$2e$js__$5b$app$2d$route$5d$__$28$ecmascript$29$__$3c$export__$2a$__as__z__$2e$string$3e$__ = __turbopack_context__.i("[project]/node_modules/zod/v4/classic/external.js [app-route] (ecmascript) <export * as z .string>");
var __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$zod$2f$v4$2f$classic$2f$external$2e$js__$5b$app$2d$route$5d$__$28$ecmascript$29$__$3c$export__$2a$__as__z__$2e$number$3e$__ = __turbopack_context__.i("[project]/node_modules/zod/v4/classic/external.js [app-route] (ecmascript) <export * as z .number>");
var __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$zod$2f$v4$2f$classic$2f$external$2e$js__$5b$app$2d$route$5d$__$28$ecmascript$29$__$3c$export__$2a$__as__z__$2e$array$3e$__ = __turbopack_context__.i("[project]/node_modules/zod/v4/classic/external.js [app-route] (ecmascript) <export * as z .array>");
var __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$config$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/src/lib/config.ts [app-route] (ecmascript)");
;
;
const extractedSchema = __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$zod$2f$v4$2f$classic$2f$external$2e$js__$5b$app$2d$route$5d$__$28$ecmascript$29$__$3c$export__$2a$__as__z__$2e$object$3e$__["z"].object({
    invoiceNumber: __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$zod$2f$v4$2f$classic$2f$external$2e$js__$5b$app$2d$route$5d$__$28$ecmascript$29$__$3c$export__$2a$__as__z__$2e$string$3e$__["z"].string().min(1),
    invoiceDate: __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$zod$2f$v4$2f$classic$2f$external$2e$js__$5b$app$2d$route$5d$__$28$ecmascript$29$__$3c$export__$2a$__as__z__$2e$string$3e$__["z"].string().min(4),
    dealerName: __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$zod$2f$v4$2f$classic$2f$external$2e$js__$5b$app$2d$route$5d$__$28$ecmascript$29$__$3c$export__$2a$__as__z__$2e$string$3e$__["z"].string().min(1),
    amount: __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$zod$2f$v4$2f$classic$2f$external$2e$js__$5b$app$2d$route$5d$__$28$ecmascript$29$__$3c$export__$2a$__as__z__$2e$number$3e$__["z"].number().nonnegative(),
    confidence: __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$zod$2f$v4$2f$classic$2f$external$2e$js__$5b$app$2d$route$5d$__$28$ecmascript$29$__$3c$export__$2a$__as__z__$2e$number$3e$__["z"].number().min(0).max(1),
    lines: __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$zod$2f$v4$2f$classic$2f$external$2e$js__$5b$app$2d$route$5d$__$28$ecmascript$29$__$3c$export__$2a$__as__z__$2e$array$3e$__["z"].array(__TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$zod$2f$v4$2f$classic$2f$external$2e$js__$5b$app$2d$route$5d$__$28$ecmascript$29$__$3c$export__$2a$__as__z__$2e$object$3e$__["z"].object({
        productName: __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$zod$2f$v4$2f$classic$2f$external$2e$js__$5b$app$2d$route$5d$__$28$ecmascript$29$__$3c$export__$2a$__as__z__$2e$string$3e$__["z"].string().min(1),
        quantity: __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$zod$2f$v4$2f$classic$2f$external$2e$js__$5b$app$2d$route$5d$__$28$ecmascript$29$__$3c$export__$2a$__as__z__$2e$number$3e$__["z"].number().nonnegative(),
        amount: __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$zod$2f$v4$2f$classic$2f$external$2e$js__$5b$app$2d$route$5d$__$28$ecmascript$29$__$3c$export__$2a$__as__z__$2e$number$3e$__["z"].number().nonnegative()
    })).min(1)
});
function hashSeed(input) {
    let hash = 0;
    for(let i = 0; i < input.length; i += 1){
        hash = hash * 31 + input.charCodeAt(i) >>> 0;
    }
    return hash;
}
function stubExtract(input) {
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
            provider: "stub",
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
            amount: 2400
        },
        {
            productName: "Mahadhan DAP 50kg",
            quantity: 2,
            amount: 2800
        },
        {
            productName: "Mahadhan NPK 50kg",
            quantity: 3,
            amount: 4500
        }
    ];
    const pick = catalog[seed % catalog.length];
    return {
        invoiceNumber,
        invoiceDate: new Date().toISOString().slice(0, 10),
        dealerName: "Mahadhan Authorised Dealer",
        amount: pick.amount,
        confidence: 0.88 + seed % 10 / 100,
        provider: "stub",
        lines: [
            {
                productName: pick.productName,
                quantity: pick.quantity,
                amount: pick.amount
            }
        ]
    };
}
function extractJsonObject(text) {
    const fenced = text.match(/```(?:json)?\s*([\s\S]*?)```/i);
    const candidate = fenced?.[1]?.trim() ?? text.trim();
    const start = candidate.indexOf("{");
    const end = candidate.lastIndexOf("}");
    if (start < 0 || end <= start) {
        throw new Error("OCR response did not contain JSON.");
    }
    return JSON.parse(candidate.slice(start, end + 1));
}
function resolveMimeType(fileName, mimeType) {
    if (mimeType && mimeType !== "application/octet-stream") return mimeType;
    const lower = fileName.toLowerCase();
    if (lower.endsWith(".png")) return "image/png";
    if (lower.endsWith(".webp")) return "image/webp";
    if (lower.endsWith(".gif")) return "image/gif";
    if (lower.endsWith(".pdf")) return "application/pdf";
    return "image/jpeg";
}
async function geminiExtract(input) {
    const mimeType = resolveMimeType(input.fileName, input.mimeType);
    const model = __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$config$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__["appConfig"].geminiModel;
    const url = `https://generativelanguage.googleapis.com/v1beta/models/` + `${encodeURIComponent(model)}:generateContent?key=${encodeURIComponent(__TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$config$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__["appConfig"].geminiApiKey)}`;
    const prompt = "Extract fertilizer purchase invoice fields for Mahadhan / Deepak Fertilisers. " + "Return ONLY JSON with keys: invoiceNumber, invoiceDate (YYYY-MM-DD if possible), " + "dealerName, amount (number), confidence (0-1), lines (array of {productName, quantity, amount}). " + "Prefer product names as printed. Include purchase lines only. " + "If a field is unreadable, still return best effort and lower confidence.";
    const response = await fetch(url, {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify({
            contents: [
                {
                    role: "user",
                    parts: [
                        {
                            text: prompt
                        },
                        {
                            inline_data: {
                                mime_type: mimeType,
                                data: input.bytes.toString("base64")
                            }
                        }
                    ]
                }
            ],
            generationConfig: {
                temperature: 0,
                responseMimeType: "application/json"
            }
        })
    });
    if (!response.ok) {
        const detail = await response.text();
        throw new Error(`Gemini OCR failed (${response.status}): ${detail.slice(0, 300)}`);
    }
    const payload = await response.json();
    const content = payload.candidates?.[0]?.content?.parts?.map((part)=>part.text ?? "").join("\n").trim();
    if (!content) {
        throw new Error("Gemini OCR returned an empty response.");
    }
    const parsed = extractedSchema.parse(extractJsonObject(content));
    return {
        ...parsed,
        provider: "gemini"
    };
}
async function extractInvoiceFromFile(input) {
    if (__TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$config$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__["appConfig"].geminiApiKey && input.bytes && input.bytes.length > 0) {
        try {
            return await geminiExtract({
                fileName: input.fileName,
                mimeType: input.mimeType || "image/jpeg",
                bytes: input.bytes
            });
        } catch (error) {
            console.error("[ocr] Gemini extraction failed, using stub", error);
            const stub = stubExtract(input);
            return {
                ...stub,
                confidence: Math.min(stub.confidence, 0.45),
                dealerName: `${stub.dealerName} (OCR fallback)`
            };
        }
    }
    return stubExtract(input);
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
var __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$sms$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/src/lib/sms.ts [app-route] (ecmascript)");
;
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
    const since = new Date(Date.now() - 10 * 60 * 1000);
    const recentCount = await __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$prisma$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__["prisma"].otpChallenge.count({
        where: {
            mobile,
            createdAt: {
                gt: since
            }
        }
    });
    if (recentCount >= 5) {
        throw new Error("Too many OTP requests. Wait a few minutes and try again.");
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
    const sms = await (0, __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$sms$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__["sendOtpSms"])({
        mobile,
        code
    });
    if (!sms.ok) {
        throw new Error(sms.error ?? "Could not send OTP SMS.");
    }
    return {
        mobile,
        expiresAt,
        provider: sms.provider,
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
    if (!latest.verified) {
        await __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$prisma$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__["prisma"].otpChallenge.update({
            where: {
                id: latest.id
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
}),"[project]/src/lib/sms.ts [app-route] (ecmascript)",((__turbopack_context__) => {


__turbopack_context__.s([
    "sendOtpSms",
    ()=>sendOtpSms
]);
var __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$config$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/src/lib/config.ts [app-route] (ecmascript)");
;
async function sendOtpSms(input) {
    if (__TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$config$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__["appConfig"].otpDevMode) {
        return {
            ok: true,
            provider: "dev",
            providerRef: "dev-local"
        };
    }
    if (!__TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$config$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__["appConfig"].smsProviderUrl) {
        return {
            ok: false,
            provider: "http",
            error: "SMS_PROVIDER_URL is not configured."
        };
    }
    try {
        const response = await fetch(__TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$config$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__["appConfig"].smsProviderUrl, {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                ...__TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$config$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__["appConfig"].smsProviderToken ? {
                    Authorization: `Bearer ${__TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$config$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__["appConfig"].smsProviderToken}`
                } : {}
            },
            body: JSON.stringify({
                mobile: input.mobile,
                code: input.code,
                message: `Your Mahadhan verification code is ${input.code}. Valid for 10 minutes.`
            })
        });
        if (!response.ok) {
            return {
                ok: false,
                provider: "http",
                error: `SMS provider returned ${response.status}`
            };
        }
        const data = await response.json().catch(()=>({}));
        return {
            ok: true,
            provider: "http",
            providerRef: data.id ?? `http-${Date.now()}`
        };
    } catch (error) {
        return {
            ok: false,
            provider: "http",
            error: error instanceof Error ? error.message : "SMS send failed."
        };
    }
}
}),"[project]/src/lib/submissions.ts [app-route] (ecmascript)",((__turbopack_context__) => {


__turbopack_context__.s([
    "createSubmission",
    ()=>createSubmission
]);
var __TURBOPACK__imported__module__$5b$externals$5d2f$fs$2f$promises__$5b$external$5d$__$28$fs$2f$promises$2c$__cjs$29$__ = __turbopack_context__.i("[externals]/fs/promises [external] (fs/promises, cjs)");
var __TURBOPACK__imported__module__$5b$externals$5d2f$path__$5b$external$5d$__$28$path$2c$__cjs$29$__ = __turbopack_context__.i("[externals]/path [external] (path, cjs)");
var __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$prisma$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/src/lib/prisma.ts [app-route] (ecmascript)");
var __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$config$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/src/lib/config.ts [app-route] (ecmascript)");
var __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$ocr$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/src/lib/ocr.ts [app-route] (ecmascript)");
var __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$validation$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/src/lib/validation.ts [app-route] (ecmascript)");
var __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$referral$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/src/lib/referral.ts [app-route] (ecmascript)");
var __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$mahadhan$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/src/lib/mahadhan.ts [app-route] (ecmascript)");
var __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$audit$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/src/lib/audit.ts [app-route] (ecmascript)");
var __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$messaging$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/src/lib/messaging.ts [app-route] (ecmascript)");
;
;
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
    const absolutePath = __TURBOPACK__imported__module__$5b$externals$5d2f$path__$5b$external$5d$__$28$path$2c$__cjs$29$__["default"].join(uploadsDir, storedName);
    await (0, __TURBOPACK__imported__module__$5b$externals$5d2f$fs$2f$promises__$5b$external$5d$__$28$fs$2f$promises$2c$__cjs$29$__["writeFile"])(absolutePath, bytes);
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
        fileSize: bytes.length,
        mimeType: input.file.type || "application/octet-stream",
        bytes
    });
    const validation = await (0, __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$validation$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__["validateExtractedInvoice"])(extracted, {
        mobile: input.mobile,
        pinCode: input.pinCode,
        fileName: input.file.name,
        fileSize: bytes.length
    });
    if (validation.fraudSignals.length > 0) {
        await (0, __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$audit$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__["writeAudit"])({
            submissionId: submission.id,
            action: "FRAUD_SIGNALS",
            detail: validation.fraudSignals.map((s)=>`${s.code}:${s.severity}`).join(", ")
        });
    }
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
        detail: `provider=${extracted.provider}; invoice=${extracted.invoiceNumber}; confidence=${extracted.confidence}`
    });
    let status = validation.status;
    let rejectionReason = validation.rejectionReason ?? null;
    let points = validation.points;
    if (status === "APPROVED") {
        // High confidence + all checks passed → auto-approve and credit immediately.
        await (0, __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$audit$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__["writeAudit"])({
            submissionId: submission.id,
            action: "AUTO_APPROVED",
            detail: `confidence=${extracted.confidence}; threshold=${__TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$config$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__["appConfig"].aiConfidenceThreshold}`
        });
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
        await (0, __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$messaging$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__["enqueueWhatsAppMessage"])({
            toMobile: input.mobile,
            templateKey: "reward_credit",
            body: (0, __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$messaging$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__["rewardCreditMessage"])({
                points,
                transactionId: credit.transactionId
            }),
            submissionId: submission.id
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
var __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$fraud$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/src/lib/fraud.ts [app-route] (ecmascript)");
;
;
;
function normalize(text) {
    return text.toLowerCase().replace(/[^a-z0-9]+/g, " ").trim();
}
async function validateExtractedInvoice(extracted, context) {
    const products = await __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$prisma$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__["prisma"].product.findMany({
        where: {
            active: true
        }
    });
    const fraudSignals = [];
    const pinSignal = (0, __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$fraud$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__["validatePinCode"])(context.pinCode);
    if (pinSignal) fraudSignals.push(pinSignal);
    const fileSignal = (0, __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$fraud$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__["detectSuspiciousFile"])({
        fileName: context.fileName,
        fileSize: context.fileSize
    });
    if (fileSignal) fraudSignals.push(fileSignal);
    const rapidSignal = await (0, __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$fraud$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__["detectRapidResubmits"])(context.mobile);
    if (rapidSignal) fraudSignals.push(rapidSignal);
    const amountSignal = (0, __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$fraud$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__["detectAmountAnomaly"])(extracted.amount);
    if (amountSignal) fraudSignals.push(amountSignal);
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
            lines,
            fraudSignals
        };
    }
    const lineTotal = eligibleLines.reduce((sum, line)=>sum + (line.amount ?? 0), 0);
    if (extracted.amount && Math.abs(lineTotal - extracted.amount) > 1) {
        fraudSignals.push({
            code: "AMOUNT_MISMATCH",
            severity: "review",
            message: "Line amounts do not match the invoice total."
        });
    }
    let duplicateOfId;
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
                duplicateOfId: duplicate.id,
                fraudSignals
            };
        }
    }
    const points = eligibleLines.reduce((sum, line)=>{
        const qty = line.quantity ?? 0;
        return sum + Math.round(qty * line.pointsPerUnit);
    }, 0);
    // Manual review ONLY when AI confidence is below threshold.
    let decision = extracted.confidence < __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$config$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__["appConfig"].aiConfidenceThreshold ? {
        status: "MANUAL_REVIEW",
        rejectionReason: `AI confidence is below the approval threshold (${__TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$config$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__["appConfig"].aiConfidenceThreshold}).`
    } : {
        status: "APPROVED"
    };
    decision = (0, __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$fraud$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__["applyHardRejects"])(decision, fraudSignals);
    return {
        status: decision.status,
        rejectionReason: decision.rejectionReason,
        points,
        lines,
        duplicateOfId,
        fraudSignals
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

//# sourceMappingURL=%5Broot-of-the-server%5D__06_0e8p61aof7._.js.map