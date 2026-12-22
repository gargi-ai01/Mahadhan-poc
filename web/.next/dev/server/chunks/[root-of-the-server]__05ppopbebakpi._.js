module.exports=[(()=>{"use strict";return["[project]/src/app/api/admin/submissions/[id]/review/route.ts [app-route] (ecmascript)",((__turbopack_context__) => {


__turbopack_context__.s([
    "POST",
    ()=>POST
]);
var __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$next$2f$server$2e$js__$5b$app$2d$route$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/node_modules/next/server.js [app-route] (ecmascript)");
var __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$zod$2f$v4$2f$classic$2f$external$2e$js__$5b$app$2d$route$5d$__$28$ecmascript$29$__$3c$export__$2a$__as__z__$2e$object$3e$__ = __turbopack_context__.i("[project]/node_modules/zod/v4/classic/external.js [app-route] (ecmascript) <export * as z .object>");
var __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$zod$2f$v4$2f$classic$2f$external$2e$js__$5b$app$2d$route$5d$__$28$ecmascript$29$__$3c$export__$2a$__as__z__$2e$enum$3e$__ = __turbopack_context__.i("[project]/node_modules/zod/v4/classic/external.js [app-route] (ecmascript) <export * as z .enum>");
var __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$zod$2f$v4$2f$classic$2f$external$2e$js__$5b$app$2d$route$5d$__$28$ecmascript$29$__$3c$export__$2a$__as__z__$2e$string$3e$__ = __turbopack_context__.i("[project]/node_modules/zod/v4/classic/external.js [app-route] (ecmascript) <export * as z .string>");
var __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$prisma$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/src/lib/prisma.ts [app-route] (ecmascript)");
var __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$mahadhan$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/src/lib/mahadhan.ts [app-route] (ecmascript)");
var __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$audit$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/src/lib/audit.ts [app-route] (ecmascript)");
var __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$auth$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/src/lib/auth.ts [app-route] (ecmascript)");
var __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$messaging$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/src/lib/messaging.ts [app-route] (ecmascript)");
;
;
;
;
;
;
;
const bodySchema = __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$zod$2f$v4$2f$classic$2f$external$2e$js__$5b$app$2d$route$5d$__$28$ecmascript$29$__$3c$export__$2a$__as__z__$2e$object$3e$__["z"].object({
    decision: __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$zod$2f$v4$2f$classic$2f$external$2e$js__$5b$app$2d$route$5d$__$28$ecmascript$29$__$3c$export__$2a$__as__z__$2e$enum$3e$__["z"].enum([
        "approve",
        "reject"
    ]),
    note: __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$zod$2f$v4$2f$classic$2f$external$2e$js__$5b$app$2d$route$5d$__$28$ecmascript$29$__$3c$export__$2a$__as__z__$2e$string$3e$__["z"].string().max(500).optional()
});
async function POST(request, context) {
    try {
        const unauthorized = await (0, __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$auth$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__["requireAdminApi"])();
        if (unauthorized) return unauthorized;
        const { id } = await context.params;
        const json = await request.json();
        const { decision, note } = bodySchema.parse(json);
        const submission = await __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$prisma$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__["prisma"].submission.findUnique({
            where: {
                id
            },
            include: {
                reward: true
            }
        });
        if (!submission) {
            return __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$next$2f$server$2e$js__$5b$app$2d$route$5d$__$28$ecmascript$29$__["NextResponse"].json({
                ok: false,
                message: "Not found."
            }, {
                status: 404
            });
        }
        if (submission.status !== "MANUAL_REVIEW") {
            return __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$next$2f$server$2e$js__$5b$app$2d$route$5d$__$28$ecmascript$29$__["NextResponse"].json({
                ok: false,
                message: "Only manual-review cases can be decided here."
            }, {
                status: 400
            });
        }
        if (decision === "reject") {
            const updated = await __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$prisma$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__["prisma"].submission.update({
                where: {
                    id
                },
                data: {
                    status: "REJECTED",
                    reviewNote: note ?? "Rejected by admin.",
                    rejectionReason: note ?? "Rejected after manual review."
                }
            });
            if (submission.reward) {
                await __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$prisma$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__["prisma"].reward.update({
                    where: {
                        submissionId: id
                    },
                    data: {
                        status: "BLOCKED"
                    }
                });
            }
            await (0, __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$audit$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__["writeAudit"])({
                submissionId: id,
                action: "ADMIN_REJECTED",
                detail: note,
                actor: "admin"
            });
            return __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$next$2f$server$2e$js__$5b$app$2d$route$5d$__$28$ecmascript$29$__["NextResponse"].json({
                ok: true,
                submission: updated
            });
        }
        const points = submission.pointsCalculated ?? 0;
        const credit = await (0, __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$mahadhan$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__["creditRewardPoints"])({
            mobile: submission.mobile,
            points,
            submissionId: id
        });
        if (submission.reward) {
            await __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$prisma$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__["prisma"].reward.update({
                where: {
                    submissionId: id
                },
                data: {
                    points,
                    status: "CREDITED",
                    transactionId: credit.transactionId,
                    creditedAt: new Date()
                }
            });
        } else {
            await __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$prisma$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__["prisma"].reward.create({
                data: {
                    submissionId: id,
                    points,
                    status: "CREDITED",
                    transactionId: credit.transactionId,
                    creditedAt: new Date()
                }
            });
        }
        const updated = await __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$prisma$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__["prisma"].submission.update({
            where: {
                id
            },
            data: {
                status: "CREDITED",
                reviewNote: note ?? "Approved by admin.",
                rejectionReason: null
            },
            include: {
                reward: true
            }
        });
        await (0, __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$audit$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__["writeAudit"])({
            submissionId: id,
            action: "ADMIN_APPROVED",
            detail: `points=${points}; txn=${credit.transactionId}`,
            actor: "admin"
        });
        await (0, __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$messaging$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__["enqueueWhatsAppMessage"])({
            toMobile: submission.mobile,
            templateKey: "reward_credit",
            body: (0, __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$messaging$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__["rewardCreditMessage"])({
                points,
                transactionId: credit.transactionId
            }),
            submissionId: id
        });
        return __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$next$2f$server$2e$js__$5b$app$2d$route$5d$__$28$ecmascript$29$__["NextResponse"].json({
            ok: true,
            submission: updated
        });
    } catch (error) {
        const message = error instanceof Error ? error.message : "Review failed.";
        return __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$next$2f$server$2e$js__$5b$app$2d$route$5d$__$28$ecmascript$29$__["NextResponse"].json({
            ok: false,
            message
        }, {
            status: 400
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
}),"[project]/src/lib/auth.ts [app-route] (ecmascript)",((__turbopack_context__) => {


__turbopack_context__.s([
    "clearAdminSession",
    ()=>clearAdminSession,
    "createAdminSession",
    ()=>createAdminSession,
    "isAdminAuthenticated",
    ()=>isAdminAuthenticated,
    "requireAdminApi",
    ()=>requireAdminApi,
    "verifyAdminPassword",
    ()=>verifyAdminPassword
]);
var __TURBOPACK__imported__module__$5b$externals$5d2f$crypto__$5b$external$5d$__$28$crypto$2c$__cjs$29$__ = __turbopack_context__.i("[externals]/crypto [external] (crypto, cjs)");
var __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$next$2f$headers$2e$js__$5b$app$2d$route$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/node_modules/next/headers.js [app-route] (ecmascript)");
var __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$config$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/src/lib/config.ts [app-route] (ecmascript)");
;
;
;
const COOKIE = "mahadhan_admin";
function sign(value) {
    return (0, __TURBOPACK__imported__module__$5b$externals$5d2f$crypto__$5b$external$5d$__$28$crypto$2c$__cjs$29$__["createHmac"])("sha256", __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$config$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__["appConfig"].adminSessionSecret).update(value).digest("hex");
}
function verifyAdminPassword(password) {
    const expected = __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$config$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__["appConfig"].adminPassword;
    const a = Buffer.from(password);
    const b = Buffer.from(expected);
    if (a.length !== b.length) return false;
    return (0, __TURBOPACK__imported__module__$5b$externals$5d2f$crypto__$5b$external$5d$__$28$crypto$2c$__cjs$29$__["timingSafeEqual"])(a, b);
}
async function createAdminSession() {
    const issuedAt = String(Date.now());
    const token = `${issuedAt}.${sign(issuedAt)}`;
    const jar = await (0, __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$next$2f$headers$2e$js__$5b$app$2d$route$5d$__$28$ecmascript$29$__["cookies"])();
    jar.set(COOKIE, token, {
        httpOnly: true,
        sameSite: "lax",
        secure: ("TURBOPACK compile-time value", "development") === "production",
        path: "/",
        maxAge: 60 * 60 * 12
    });
}
async function clearAdminSession() {
    const jar = await (0, __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$next$2f$headers$2e$js__$5b$app$2d$route$5d$__$28$ecmascript$29$__["cookies"])();
    jar.delete(COOKIE);
}
async function isAdminAuthenticated() {
    const jar = await (0, __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$next$2f$headers$2e$js__$5b$app$2d$route$5d$__$28$ecmascript$29$__["cookies"])();
    const raw = jar.get(COOKIE)?.value;
    if (!raw) return false;
    const [issuedAt, signature] = raw.split(".");
    if (!issuedAt || !signature) return false;
    const expected = sign(issuedAt);
    const a = Buffer.from(signature);
    const b = Buffer.from(expected);
    if (a.length !== b.length || !(0, __TURBOPACK__imported__module__$5b$externals$5d2f$crypto__$5b$external$5d$__$28$crypto$2c$__cjs$29$__["timingSafeEqual"])(a, b)) return false;
    const ageMs = Date.now() - Number(issuedAt);
    return Number.isFinite(ageMs) && ageMs >= 0 && ageMs < 60 * 60 * 12 * 1000;
}
async function requireAdminApi() {
    if (!await isAdminAuthenticated()) {
        return Response.json({
            ok: false,
            message: "Unauthorized."
        }, {
            status: 401
        });
    }
    return null;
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
    openAiApiKey: process.env.OPENAI_API_KEY ?? "",
    openAiVisionModel: process.env.OPENAI_VISION_MODEL ?? "gpt-4o-mini",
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
})]})(),"[externals]/crypto [external] (crypto, cjs)",((__turbopack_context__, module, exports) => {

var mod = __turbopack_context__.x("crypto", () => require("crypto"));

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

//# sourceMappingURL=%5Broot-of-the-server%5D__05ppopbebakpi._.js.map