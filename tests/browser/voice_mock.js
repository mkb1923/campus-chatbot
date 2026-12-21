const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const out=[];const errs=[];
async function page(init){const c=await b.newContext({viewport:{width:1280,height:800},locale:'en-US'});const p=await c.newPage();p.on('pageerror',e=>errs.push(e.message));p.on('console',m=>{if(m.type()==='error')errs.push(m.text())});if(init)await p.addInitScript(init);await p.goto('http://localhost:5077/');await p.waitForSelector('#micBtn');return p}
// 1 mocked SR: consent -> listening -> result -> stop
const MOCK=`window.__spoken=[];
window.SpeechRecognition=function(){this.start=()=>{window.__rec=this;setTimeout(()=>{this.onresult&&this.onresult({results:[[{transcript:'library hours'}]]})},50)};this.stop=()=>{this.onend&&this.onend()}};
window.SpeechSynthesisUtterance=function(t){this.text=t};
Object.defineProperty(window,'speechSynthesis',{value:{cancel(){},getVoices(){return []},speak(u){window.__spoken.push(u.text+'|'+u.lang);setTimeout(()=>u.onend&&u.onend(),20)}}});`;
let p=await page(MOCK);
await p.click('#micBtn');out.push(['consent shown',await p.isVisible('#voiceNote .btn.primary')]);
out.push(['privacy text',(await p.textContent('#voiceNote')).includes('browser')]);
await p.click('#voiceNote .btn.primary');await p.waitForTimeout(200);
out.push(['listening class',await p.locator('#micBtn.listening').count()===1]);
out.push(['aria-pressed',await p.getAttribute('#micBtn','aria-pressed')]);
out.push(['input filled',await p.inputValue('#message')]);
await p.click('#micBtn');await p.waitForTimeout(100);
out.push(['stopped',await p.locator('#micBtn.listening').count()===0]);
out.push(['lang en-US? (rec.lang)',await p.evaluate(()=>window.__rec.lang)]);
await p.press('#message','Enter');await p.waitForSelector('.msg.bot:not(.typing)');await p.waitForTimeout(300);
await p.click('.msg.bot .tool:has-text("Listen")');await p.waitForTimeout(200);
out.push(['spoken',await p.evaluate(()=>window.__spoken.map(s=>s.slice(0,40)+'..'+s.split('|').pop()))]);
await p.screenshot({path:'/tmp/qa/voice-1.png'});
// 2 permission denied
const DENY=MOCK.replace("this.onresult&&this.onresult({results:[[{transcript:'library hours'}]]})","this.onerror&&this.onerror({error:'not-allowed'});this.onend&&this.onend()");
p=await page(DENY);await p.evaluate(()=>localStorage.setItem('campusbot.voiceOk','1'));await p.click('#micBtn');await p.waitForTimeout(250);
out.push(['denied msg',await p.textContent('#voiceNote')]);
// 3 unsupported
p=await page('delete window.SpeechRecognition;delete window.webkitSpeechRecognition;');
await p.click('#micBtn');out.push(['unsupported msg',await p.textContent('#voiceNote')]);
out.push(['typing still works',await (async()=>{await p.fill('#message','wifi');return !(await p.isDisabled('#sendBtn'))})()]);
// 4 mobile layout
const c=await b.newContext({viewport:{width:390,height:844}});const m=await c.newPage();await m.addInitScript(MOCK);await m.goto('http://localhost:5077/');await m.waitForSelector('#micBtn');await m.screenshot({path:'/tmp/qa/voice-390.png'});
out.forEach(o=>console.log(JSON.stringify(o)));console.log('errors',errs);await b.close()})()
