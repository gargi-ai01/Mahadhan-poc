module.exports=[(()=>{"use strict";return["[project]/src/app/api/otp/verify/route.ts [app-route] (ecmascript)",((__turbopack_context__) => {


__turbopack_context__.s([
    "POST",
    ()=>POST
]);
var __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$next$2f$server$2e$js__$5b$app$2d$route$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/node_modules/next/server.js [app-route] (ecmascript)");
var __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$zod$2f$v4$2f$classic$2f$external$2e$js__$5b$app$2d$route$5d$__$28$ecmascript$29$__$3c$export__$2a$__as__z__$2e$object$3e$__ = __turbopack_context__.i("[project]/node_modules/zod/v4/classic/external.js [app-route] (ecmascript) <export * as z .object>");
var __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$zod$2f$v4$2f$classic$2f$external$2e$js__$5b$app$2d$route$5d$__$28$ecmascript$29$__$3c$export__$2a$__as__z__$2e$string$3e$__ = __turbopack_context__.i("[project]/node_modules/zod/v4/classic/external.js [app-route] (ecmascript) <export * as z .string>");
var __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$otp$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/src/lib/otp.ts [app-route] (ecmascript)");
;
;
;
const bodySchema = __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$zod$2f$v4$2f$classic$2f$external$2e$js__$5b$app$2d$route$5d$__$28$ecmascript$29$__$3c$export__$2a$__as__z__$2e$object$3e$__["z"].object({
    mobile: __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$zod$2f$v4$2f$classic$2f$external$2e$js__$5b$app$2d$route$5d$__$28$ecmascript$29$__$3c$export__$2a$__as__z__$2e$string$3e$__["z"].string().min(10).max(20),
    code: __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$zod$2f$v4$2f$classic$2f$external$2e$js__$5b$app$2d$route$5d$__$28$ecmascript$29$__$3c$export__$2a$__as__z__$2e$string$3e$__["z"].string().min(4).max(12)
});
async function POST(request) {
    try {
        const json = await request.json();
        const { mobile, code } = bodySchema.parse(json);
        const result = await (0, __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$lib$2f$otp$2e$ts__$5b$app$2d$route$5d$__$28$ecmascript$29$__["verifyOtp"])(mobile, code);
        if (!result.ok) {
            return __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$next$2f$server$2e$js__$5b$app$2d$route$5d$__$28$ecmascript$29$__["NextResponse"].json({
                ok: false,
                message: result.message ?? "Invalid or expired OTP."
            }, {
                status: 400
            });
        }
        return __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$next$2f$server$2e$js__$5b$app$2d$route$5d$__$28$ecmascript$29$__["NextResponse"].json({
            ok: true,
            mobile: result.mobile
        });
    } catch (error) {
        const message = error instanceof Error ? error.message : "Could not verify OTP.";
        return __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$next$2f$server$2e$js__$5b$app$2d$route$5d$__$28$ecmascript$29$__["NextResponse"].json({
            ok: false,
            message
        }, {
            status: 400
        });
    }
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

//# sourceMappingURL=%5Broot-of-the-server%5D__0gjfjeet8balc._.js.map