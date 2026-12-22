module.exports=[35758,24285,a=>{"use strict";var b=a.i(98043),c=a.i(98003);async function d(a){return b.f.auditEvent.create({data:{submissionId:a.submissionId,action:a.action,detail:a.detail,actor:a.actor??"system"}})}a.s(["f",0,d],24285),a.s(["A",0,function(a){return`Welcome to Mahadhan.

Earn reward points on your Mahadhan fertilizer purchases.

Open the link, upload your purchase invoice, and submit your details.

${a}`},"V",0,function(a){return`Thank you for choosing Mahadhan.

Your invoice is verified. ${a.points} reward points are credited to your Mahadhan account on this mobile number.

Transaction ID: ${a.transactionId}`},"X",0,async function(a){let e=a.toMobile.replace(/\D/g,"").slice(-10),f=await b.f.outboundMessage.create({data:{channel:"whatsapp",toMobile:e,templateKey:a.templateKey,body:a.body,submissionId:a.submissionId,status:c.z.whatsappSendEnabled?"QUEUED":"LOGGED"}});return c.z.whatsappSendEnabled?console.info("[whatsapp] queued for provider send",{id:f.id,to:e,template:a.templateKey}):console.info("[whatsapp] logged outbound (provider not configured)",{id:f.id,to:e,template:a.templateKey}),a.submissionId&&await d({submissionId:a.submissionId,action:"WHATSAPP_QUEUED",detail:`${a.templateKey} → ${e}; status=${f.status}`}),f}],35758)},98043,a=>{"use strict";var b=a.i(63021);let c=globalThis.prisma??new b.PrismaClient({log:["error"]});a.s(["f",0,c])},63021,(a,b,c)=>{b.exports=a.x("@prisma/client-2c3a283f134fdcb6",()=>require("@prisma/client-2c3a283f134fdcb6"))}];

//# sourceMappingURL=%5Broot-of-the-server%5D__1zuazfamek89j._.js.map