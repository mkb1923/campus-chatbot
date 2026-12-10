const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const errs=[];
for(const [n,w,h] of [[1440,1440,900],[390,390,844]]){const p=await b.newPage({viewport:{width:w,height:h}});p.on('console',m=>{if(m.type()==='error')errs.push(m.text())});p.on('pageerror',e=>errs.push(e.message));
await p.goto('http://localhost:5077/map?lang=en');await p.waitForSelector('#mapSvg .place');
await p.click('#mapSvg .place >> nth=2');await p.fill('#mapSearch','shuttle');await p.waitForTimeout(300);
console.log(n,'list',await p.locator('#placeList li').count(),'dim',await p.locator('.place.dim').count(),'info',(await p.textContent('#info')).slice(0,60));
await p.screenshot({path:`/tmp/qa/map-${n}.png`});
await p.click('#info a');await p.waitForTimeout(2500);console.log(n,'chat msgs',await p.locator('.msg').count(), p.url());await p.close()}
console.log(errs);await b.close()})()
