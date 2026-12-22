module.exports=["[project]/node_modules/nanoid/index.js [app-route] (ecmascript) <locals>",((__turbopack_context__) => {
"use strict";

__turbopack_context__.s([
    "customAlphabet",
    ()=>customAlphabet,
    "customRandom",
    ()=>customRandom,
    "nanoid",
    ()=>nanoid,
    "random",
    ()=>random
]);
var __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$nanoid$2f$url$2d$alphabet$2f$index$2e$js__$5b$app$2d$route$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/node_modules/nanoid/url-alphabet/index.js [app-route] (ecmascript)");
;
;
const GET_RANDOM_LIMIT = 65536;
function fillRandom(buffer) {
    let from = 0;
    while(from < buffer.length){
        let to = Math.min(from + GET_RANDOM_LIMIT, buffer.length);
        crypto.getRandomValues(buffer.subarray(from, to));
        from = to;
    }
}
function random(bytes) {
    bytes |= 0;
    if (bytes < 0) throw new RangeError('Wrong ID size');
    let buffer = Buffer.allocUnsafe(bytes);
    fillRandom(buffer);
    return buffer;
}
function customRandom(alphabet, defaultSize, getRandom) {
    let safeByteCutoff = 256 - 256 % alphabet.length;
    if (safeByteCutoff === 256) {
        let mask = alphabet.length - 1;
        return (size = defaultSize)=>{
            if (!size) return '';
            let id = '';
            while(true){
                let bytes = getRandom(size);
                let i = size |= 0;
                while(i--){
                    id += alphabet[bytes[i] & mask];
                    if (id.length >= size) return id;
                }
            }
        };
    }
    return (size = defaultSize)=>{
        if (!size) return '';
        let id = '';
        let step = Math.ceil(1.6 * 256 * size / safeByteCutoff);
        while(true){
            let bytes = getRandom(step);
            let i = step;
            while(i--){
                if (bytes[i] < safeByteCutoff) {
                    id += alphabet[bytes[i] % alphabet.length];
                    if (id.length >= size) return id;
                }
            }
        }
    };
}
const POOL_MAX = GET_RANDOM_LIMIT / 2;
function customAlphabet(alphabet, defaultSize = 21) {
    if (typeof alphabet !== 'string' || !alphabet || alphabet.length > 256) {
        return customRandom(alphabet, defaultSize, random);
    }
    for(let i = 0; i < alphabet.length; i++){
        if (alphabet.charCodeAt(i) > 255) {
            return customRandom(alphabet, defaultSize, random);
        }
    }
    let charCodes = Uint8Array.from(alphabet, (str)=>{
        return str.charCodeAt(0);
    });
    let alphabetLen = alphabet.length;
    let mask = (2 << 31 - Math.clz32(alphabetLen - 1 | 1)) - 1;
    let pool = '';
    let poolOffset = 0;
    let poolNext = 0;
    return (size = defaultSize)=>{
        size |= 0;
        if (size < 0) throw new RangeError('Wrong ID size');
        if (size === 0) return '';
        if (poolOffset + size > pool.length) {
            let target = Math.max(poolNext, size);
            poolNext = Math.min(target * 16, POOL_MAX);
            let buffer = Buffer.allocUnsafe(target);
            if (mask === alphabetLen - 1) {
                fillRandom(buffer);
                for(let i = 0; i < target; i++){
                    buffer[i] = charCodes[buffer[i] & mask];
                }
            } else {
                let randomBytes = Buffer.allocUnsafe(Math.ceil(1.6 * (mask + 1) * target / alphabetLen));
                let accepted = 0;
                while(accepted < target){
                    fillRandom(randomBytes);
                    for(let i = 0; i < randomBytes.length; i++){
                        let index = randomBytes[i] & mask;
                        if (index < alphabetLen) {
                            buffer[accepted++] = charCodes[index];
                            if (accepted === target) break;
                        }
                    }
                }
            }
            pool = buffer.toString('latin1');
            poolOffset = 0;
        }
        poolOffset += size;
        return pool.substring(poolOffset - size, poolOffset);
    };
}
const nanoid = customAlphabet(__TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$nanoid$2f$url$2d$alphabet$2f$index$2e$js__$5b$app$2d$route$5d$__$28$ecmascript$29$__["urlAlphabet"]);
}),"[project]/node_modules/nanoid/url-alphabet/index.js [app-route] (ecmascript)",((__turbopack_context__) => {
"use strict";

__turbopack_context__.s([
    "urlAlphabet",
    ()=>urlAlphabet
]);
let urlAlphabet = '57X6y3wQZNzYjJB2L_10pxbackgroundhimselfUTF-8DEMOGRAPHICSVqvt4KW9';
}),"[externals]/@prisma/client [external] (@prisma/client, cjs, [project]/node_modules/@prisma/client)",((__turbopack_context__, module, exports) => {

var mod = __turbopack_context__.x("@prisma/client-2c3a283f134fdcb6", () => require("@prisma/client-2c3a283f134fdcb6"));

module.exports = mod;
})];

//# sourceMappingURL=%5Broot-of-the-server%5D__1me_uh52w1h70._.js.map