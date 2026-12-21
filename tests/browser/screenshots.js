const { chromium } = require('playwright');
const VPS=[['1920',1920,1080],['1440',1440,900],['1280',1280,800],['768',768,1024],['390',390,844]];
(async()=>{const b=await chromium.launch();const errs=[];const tag=process.argv[2]||'a';const only=process.argv[3];
for(const [n,w,h] of VPS){ if(only&&only!==n)continue;
 for(const th of ['light','dark']){
 const c=await b.newContext({viewport:{width:w,height:h},colorScheme:th,locale:'en-US'});const p=await c.newPage();
 p.on('console',m=>{if(m.type()==='error')errs.push(n+' '+m.text())});p.on('pageerror',e=>errs.push(n+' '+e.message));
 await p.goto('http://localhost:5077/');await p.waitForSelector('.svc-card');await p.waitForTimeout(700);await p.screenshot({path:`/tmp/qa/${tag}-pub-${n}-${th}.png`});
 await p.fill('#message','burs başvurusu nasıl yapılır');await p.press('#message','Enter');await p.waitForSelector('.msg.bot:not(.typing)');await p.waitForTimeout(400);
 await p.fill('#message','kütüphane kaçta açılıyor');await p.press('#message','Enter');await p.waitForTimeout(900);
 await p.screenshot({path:`/tmp/qa/${tag}-chat-${n}-${th}.png`});
 const a=await c.newPage();a.on('console',m=>{if(m.type()==='error')errs.push('adm '+n+' '+m.text())});
 await a.goto('http://localhost:5077/admin/');await a.fill('[name=username]','admin1');await a.fill('[name=password]','correct horse battery');await a.click('button[type=submit]');await a.waitForSelector('.tiles');
 await a.screenshot({path:`/tmp/qa/${tag}-adm-${n}-${th}.png`});
 if(th==='light'){await a.goto('http://localhost:5077/admin/analytics');await a.screenshot({path:`/tmp/qa/${tag}-ana-${n}.png`});}
 await c.close();}}
console.log(errs);await b.close()})();
