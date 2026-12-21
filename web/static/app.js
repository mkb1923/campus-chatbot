"use strict";
const $=id=>document.getElementById(id);
const uu=document.body.dataset.edition==="uu";
document.querySelectorAll("a[data-resource]").forEach(a=>{a.href="https://"+a.dataset.resource;});
const storage=(key,value)=>{
 if(uu&&key==="history")key="uu.history";
 try{
  if(value===undefined)return localStorage.getItem("campus."+key);
  if(value===null)localStorage.removeItem("campus."+key);
  else localStorage.setItem("campus."+key,value);
 }catch{$("error").textContent="Storage unavailable";}
};
function element(parent,tag,text,cls){
 const node=document.createElement(tag);
 node.textContent=text;
 if(cls)node.className=cls;
 parent.append(node);
 return node;
}
function button(parent,text,fn){
 const b=element(parent,"button",text);
 b.onclick=fn;
 return b;
}
const mobile=()=>matchMedia("(max-width:760px)").matches;
const Recognition=window.SpeechRecognition||window.webkitSpeechRecognition;
const fresh=()=>({title:"",turns:[],state:""});
let chats=[],chat,dict,lang,t,busy=false;
const persist=()=>storage("history",$("save").checked?JSON.stringify(chats):null);
function select(c){
 chat=c;
 if(mobile())drawer(false);
 render();
}
function create(){
 if(!chat||chat.turns.length){chats.unshift(fresh());chats.length=Math.min(chats.length,30);}
 select(chats[0]);
 persist();
}
function sidebar(){
 $("list").replaceChildren();
 for(const c of chats){
  if(!(c.title+" "+c.turns.map(m=>m.question+" "+m.text).join(" ")).toLocaleLowerCase(lang).includes($("search").value.toLocaleLowerCase(lang)))continue;
  const b=button($("list"),c.title||t.new,()=>select(c));
  if(chat===c)b.className="active";
 }
}
async function post(path,data){
 const res=await fetch("/api/"+path,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(data),signal:AbortSignal.timeout(15000)});
 if(!res.ok)throw Error(res.status);
 return res.json();
}
function render(){
 sidebar();
 $("name").textContent=chat.title;
 $("welcome").hidden=!!chat.turns.length;
 const list=$("messages");
 list.replaceChildren();
 for(const m of chat.turns){
  element(list,"div",m.question,"user").dir="auto";
  const box=element(list,"div","","response");
  element(box,"strong","Campus");
  element(box,"div",m.text||"…").dir="auto";
  for(const s of m.sources||[]){
   const d=element(box,"details","");
   if(uu)d.open=true;
   element(d,"summary",t.source+" · "+s.title+" · "+s.locator);
   if(!uu)element(d,"div","v"+s.revision+" · "+s.facet+" · "+new Intl.DateTimeFormat(lang).format(new Date(s.expires+"T00:00:00")));
   if(/^https:\/\//.test(s.url)){
    const a=element(d,"a",uu?new URL(s.url).hostname+" ↗":s.url);a.href=s.url;a.target="_blank";a.rel="noopener noreferrer";
   }
  }
  const tools=element(box,"div","","tools");
  if(m.text&&!m.failed){
   button(tools,t.copy,async e=>{try{await navigator.clipboard.writeText(m.text);e.target.textContent="✓";}catch{$("error").textContent=t.error;}});
   if(window.speechSynthesis&&$("tts").checked)button(tools,t.listen,()=>speak(m));
   if(m.token)for(const rating of [1,-1]){
    const b=button(tools,rating===1?t.yes:t.no,async()=>{
     try{await post("feedback",{token:m.token,rating});m.rating=rating;persist();render();}catch{$("error").textContent=t.error;}
    });
    b.setAttribute("aria-pressed",String(m.rating===rating));
   }
  }
  if(m===chat.turns.at(-1)&&m.text){
   button(tools,t.retry,()=>ask(m.question,m));
   const chips=element(box,"div","","chips");
   for(const s of m.suggestions||[])button(chips,s,()=>ask(s));
  }
 }
 $("stream").scrollTop=$("stream").scrollHeight;
}
async function ask(text,previous){
 const question=text.trim();
 if(!question||busy)return;
 if($("sound").checked&&window.AudioContext){
  try{audio||=new AudioContext();void audio.resume();}catch{}
 }
 busy=true;$("send").disabled=true;$("error").textContent="";
 const c=chat;
 const m={question,before:previous?previous.before:c.state,lang};
 if(previous)c.turns.pop();
 c.turns.push(m);c.turns=c.turns.slice(-50);c.title||=question.slice(0,50);
 $("question").value="";render();
 try{
  const data=await post("chat",{message:question,language:lang,auto_lang:uu&&!storage("lang"),state:m.before,private:!$("save").checked});
  Object.assign(m,data.reply,{token:data.feedback_token});
  c.state=data.state;
  if(c===chat&&m.text&&$("read").checked)speak(m);
  if(audio&&$("sound").checked){
   const tone=audio.createOscillator(),gain=audio.createGain();
   tone.frequency.value=620;gain.gain.value=.04;
   gain.gain.exponentialRampToValueAtTime(.001,audio.currentTime+.15);
   tone.connect(gain).connect(audio.destination);tone.start();tone.stop(audio.currentTime+.16);
  }
  if(uu && data.reply.engine==="lexical")void runtime();
 }catch{m.failed=true;m.text=t.error;c.state="";}
 finally{busy=false;$("send").disabled=false;persist();render();}
}
function language(code){
 lang=code;void runtime();t=dict[code];$("lang").value=code;
 document.documentElement.lang=code;
 document.documentElement.dir=code==="ar"?"rtl":"ltr";
 document.querySelectorAll("[data-t]").forEach(n=>n.textContent=t[n.dataset.t]);
 for(const [id,label] of [["question",t.ask],["search",t.search]]){
  $(id).placeholder=label;$(id).setAttribute("aria-label",label);
 }
 $("send").setAttribute("aria-label",t.send);portal();
 $("topics").replaceChildren();
 const options=uu&&lang==="tr"?["Staj nasıl yapılır?","MDBF finalleri","Kütüphane saatleri","Transkript","OBS şifremi unuttum","Erasmus"]:uu&&lang==="en"?["Internships","Final exams","Library hours","Transcript","OBS password","Erasmus"]:[t.library,t.exams,t.aid];
 for(const label of options)button($("topics"),label,()=>ask(label));
 render();
}
async function runtime(){
 if(!uu)return;
 const label=$("runtime");
 try{
  const d=await (await fetch("/api/diagnostics",{cache:"no-store"})).json();
  if(d.application!=="Campus V8"||!d.ready)throw Error();
  label.textContent=d.model_ready?"V8 FINAL · MiniLM + BM25":(lang==="en"?"V8 FINAL · Lexical search":"V8 FINAL · Sözcük araması");
  label.title=d.model_ready?"":String(d.model_issue||"");
 }catch{label.textContent="V8 FINAL · Sunucu sürümü doğrulanamadı / Version check failed";}
}
const labels={
 portal:["Öğrenci Destek Portalı","Student Support Portal"],
 assistant:["Öğrenci asistanı","Student assistant"],systems:["Öğrenci sistemleri","Student systems"],
 calendar:["Akademik takvim","Academic calendar"],library:["Kütüphane","Library"],contact:["İletişim","Contact"],
 academic:["Akademik konular","Academic topics"],history:["Görüşmeler","Conversations"],
 support:["Destek görüşmesi","Support conversation"],welcome:["Size nasıl yardımcı olabiliriz?","How can we help you?"],
 hint:["Bir konu seçin veya sorunuzu aşağıya yazın.","Choose a topic or enter your question below."],
 faq:["Sık sorulan sorular","Frequently asked questions"],admin:["Yönetim","Administration"],
 notice:["Bağımsız ders projesidir. Üniversitenin resmî hizmeti değildir. Kişisel OBS verilerine erişmez.","Independent course project. Unofficial and unaffiliated with the university. No access to personal OBS records."],
 appearance:["Görünüm","Theme"],light:["Açık","Light"],dark:["Koyu","Dark"],auto:["Sistem","System"],
 font:["Yazı boyutu","Font size"],language:["Dil","Language"],sound:["Yanıt sesi","Reply sound"],
 tts:["Sesli okuma","Text to speech"],read:["Yanıtları otomatik oku","Read replies aloud"],reset:["Varsayılana dön","Restore defaults"]
};
const categories=[
 ["Sınavlar","Exams","Finaller ne zaman?","Final exams"],
 ["Ders kaydı","Course registration"],["Staj","Internships","Staj nasıl yapılır?"],
 ["Erasmus","Erasmus"],["Mezuniyet","Graduation"],["Öğrenci işleri","Student affairs"],
 ["Burslar","Scholarships"],["Kütüphane","Library"],["Teknik destek","Technical support","OBS şifremi unuttum","OBS password"]
];
function portal(){
 const col=lang==="tr"?0:1;
 document.querySelectorAll("[data-ui]").forEach(node=>node.textContent=labels[node.dataset.ui][col]);
 document.querySelectorAll("#categories button").forEach((node,n)=>{
  const item=categories[n];
  node.querySelector("span").textContent=item[col];
  node.onclick=()=>{drawer(false);ask(item[col+2]||item[col]);};
 });
 $("locale").value=lang;
 $("mic").title=t.speak;
 $("mic").setAttribute("aria-label",t.speak);
}
function drawer(open){
 document.body.classList.toggle("collapsed",open);
 $("menu").setAttribute("aria-expanded",String(open));
 if(open)$("categories").firstElementChild.focus();
}
let audio;
function speak(m){
 if(!window.speechSynthesis||!$("tts").checked)return;
 speechSynthesis.cancel();
 const u=new SpeechSynthesisUtterance(m.text);
 u.lang=m.lang;
 u.onerror=e=>{if(!["interrupted","canceled"].includes(e.error))$("error").textContent=t.error;};
 speechSynthesis.speak(u);
}
function preferences(){
 $("mode").value=storage("theme")||"auto";
 $("size").value=storage("size")||"100";
 for(const key of ["sound","tts","read"]){
  $(key).checked=storage(key)===null?key==="tts":storage(key)==="true";
  $(key).onchange=()=>{
   storage(key,String($(key).checked));
   if(!$("tts").checked)window.speechSynthesis?.cancel();
   $("read").disabled=!$("tts").checked;
   render();
  };
 }
 $("read").disabled=!$("tts").checked;
 $("mode").onchange=()=>{storage("theme",$("mode").value);applyTheme();};
 $("size").onchange=()=>{storage("size",$("size").value);applyTheme();};
 $("locale").onchange=()=>{storage("lang",$("locale").value);language($("locale").value);};
 $("reset").onclick=()=>{
  for(const key of ["size","lang","sound","tts","read"])storage(key,null);
  storage("theme","auto");applyTheme();preferences();language(uu?"tr":"en");
 };
}

async function start(){
 dict=await (await fetch("/locales")).json();
 for(const [code,d] of Object.entries(dict))element($("lang"),"option",d.name).value=code;
 $("locale").innerHTML=$("lang").innerHTML;
 preferences();
 try{chats=JSON.parse(storage("history")||"[]");}catch{}
 if(!Array.isArray(chats))chats=[];
 chats=chats.filter(c=>c&&Array.isArray(c.turns)&&typeof c.title==="string").slice(0,30);
 $("save").checked=!!chats.length;
 if(!chats.length)chats.push(fresh());
 chat=chats[0];
 language([storage("lang"),uu?"tr":navigator.language.split("-")[0],"en"].find(code=>Object.hasOwn(dict,code)));
 $("lang").onchange=e=>{storage("lang",e.target.value);language(e.target.value);};
 $("theme").onclick=()=>{const d=document.documentElement.dataset;d.theme=d.theme==="dark"?"light":"dark";storage("theme",d.theme);$("mode").value=d.theme;};
 $("menu").onclick=()=>drawer(!document.body.classList.contains("collapsed"));
 document.addEventListener("click",e=>{if(mobile()&&!e.target.closest("aside,#menu"))drawer(false);});
 document.addEventListener("keydown",e=>{if(e.key==="Escape"&&mobile())drawer(false);});
 document.addEventListener("focusin",e=>{if(mobile()&&!e.target.closest("aside,#menu,dialog"))drawer(false);});
 $("new").onclick=create;$("search").oninput=sidebar;$("save").onchange=persist;
 $("prefs").onclick=()=>{$("title").value=chat.title;$("settings").showModal();};
 $("title").onchange=e=>{chat.title=e.target.value.trim();persist();render();};
 $("remove").onclick=()=>{
  if(!confirm(t.delete+"?"))return;
  chats=chats.filter(c=>c!==chat);$("settings").close();
  if(!chats.length)chats.push(fresh());
  select(chats[0]);persist();
 };
 $("composer").onsubmit=e=>{e.preventDefault();ask($("question").value);};
 $("question").onkeydown=e=>{if(e.key==="Enter"&&!e.shiftKey&&!e.isComposing){e.preventDefault();ask(e.target.value);}};
 $("mic").hidden=!Recognition;
 $("mic").onclick=()=>{
  const rec=new Recognition();rec.lang=lang;rec.onstart=()=>$("mic").setAttribute("aria-pressed","true");
  rec.onresult=e=>{$("question").value=e.results[0][0].transcript.slice(0,300);};
  rec.onerror=()=>{$("error").textContent=t.error;};
  rec.onend=()=>$("mic").setAttribute("aria-pressed","false");rec.start();
 };
 $("send").disabled=false;
}
start().catch(()=>{$("error").textContent="Unable to load Campus. Reload the page."});
