module.exports=[(()=>{"use strict";return["[project]/src/app/api/whatsapp/webhook/route.ts [app-route] (ecmascript)",((__turbopack_context__) => {


__turbopack_context__.s([
    "GET",
    ()=>GET,
    "POST",
    ()=>POST
]);
var __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$next$2f$server$2e$js__$5b$app$2d$route$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/node_modules/next/server.js [app-route] (ecmascript)");
var __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$config$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/src/lib/config.ts [app-route] (ecmascript)");
var __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$messaging$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/src/lib/messaging.ts [app-route] (ecmascript)");
;
;
;
async function GET(request) {
    const { searchParams } = new URL(request.url);
    const mode = searchParams.get("hub.mode");
    const token = searchParams.get("hub.verify_token");
    const challenge = searchParams.get("hub.challenge");
    if (mode === "subscribe" && token === __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$config$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__["appConfig"].whatsappVerifyToken && challenge) {
        return new __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$next$2f$server$2e$js__$5b$app$2d$route$5d$__$28$ecmascript$29$__["NextResponse"](challenge, {
            status: 200
        });
    }
    return __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$next$2f$server$2e$js__$5b$app$2d$route$5d$__$28$ecmascript$29$__["NextResponse"].json({
        ok: false
    }, {
        status: 403
    });
}
async function POST(request) {
    const body = await request.json().catch(()=>null);
    const entries = body?.entry ?? [];
    const replies = [];
    for (const entry of entries){
        for (const change of entry.changes ?? []){
            const messages = change?.value?.messages ?? [];
            for (const message of messages){
                const text = message.text?.body?.trim().toLowerCase() ?? "";
                if (!message.from || !text) continue;
                if (text === "hi" || text === "hello" || text === "hii") {
                    const link = (0, __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$config$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__["claimUrl"])({
                        source: "whatsapp"
                    });
                    const reply = (0, __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$messaging$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__["welcomeClaimMessage"])(link);
                    const logged = await (0, __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$messaging$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__["enqueueWhatsAppMessage"])({
                        toMobile: message.from,
                        templateKey: "welcome_claim_link",
                        body: reply
                    });
                    replies.push({
                        to: message.from,
                        text: reply,
                        link,
                        messageId: logged.id
                    });
                }
            }
        }
    }
    return __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$next$2f$server$2e$js__$5b$app$2d$route$5d$__$28$ecmascript$29$__["NextResponse"].json({
        ok: true,
        replies
    });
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

//# sourceMappingURL=%5Broot-of-the-server%5D__170yj98pm760o._.js.map