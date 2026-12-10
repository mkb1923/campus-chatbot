/* Voice input (speech to text) and read-aloud (text to speech) with the browser's own Web Speech API.
   No library, no paid service. Recognised text only fills the message box; nothing is sent until the user presses Send.
   Where the browser has no support, the buttons explain it and typing keeps working. */
(function () {
  "use strict";
  var SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  var synth = "speechSynthesis" in window && typeof window.SpeechSynthesisUtterance === "function" ? window.speechSynthesis : null;
  var CONSENT = "campusbot.voiceOk";
  var TXT = {
    tr: {
      mic: "Sesle yaz", micStop: "Dinlemeyi durdur", listening: "Dinleniyor… Konuşun, bitirmek için mikrofon düğmesine basın.",
      unsupported: "Bu tarayıcı sesle yazmayı desteklemiyor. Sorunuzu yazabilirsiniz.",
      denied: "Mikrofon izni verilmedi. Tarayıcı ayarlarından bu site için mikrofonu açabilirsiniz.",
      nomic: "Mikrofon bulunamadı.", nospeech: "Ses algılanmadı. Tekrar deneyin.", network: "Konuşma tanıma hizmetine ulaşılamadı.", failed: "Sesle yazma başarısız oldu.",
      privacy: "Sesle yazma tarayıcınızın konuşma tanıma hizmetini kullanır. Bazı tarayıcılarda (ör. Chrome) ses, tanıma için tarayıcı sağlayıcısının sunucularına gönderilebilir. Bu siteye yalnızca sizin onaylayıp gönderdiğiniz metin iletilir; ses kaydedilmez.",
      ok: "Devam et", cancel: "Vazgeç", speakFail: "Bu tarayıcı sesli okumayı desteklemiyor.",
      settings: "Ses ayarları", vTr: "Türkçe ses", vEn: "İngilizce ses", auto: "Otomatik (en iyi ses)", speed: "Konuşma hızı", test: "Dene", close: "Kapat",
      sample: "Merhaba, kütüphane hafta içi sekiz ile yirmi üç arası açık.", noVoices: "Bu tarayıcıda bu dil için ses bulunamadı."
    },
    en: {
      mic: "Speak your question", micStop: "Stop listening", listening: "Listening… Speak, then press the microphone button to finish.",
      unsupported: "This browser does not support voice input. You can type your question.",
      denied: "Microphone permission was denied. You can allow the microphone for this site in the browser settings.",
      nomic: "No microphone was found.", nospeech: "No speech was heard. Try again.", network: "The speech recognition service could not be reached.", failed: "Voice input failed.",
      privacy: "Voice input uses your browser's speech recognition. In some browsers (for example Chrome) the audio may be sent to the browser vendor's servers for recognition. This site only receives the text you confirm and send; no audio is recorded here.",
      ok: "Continue", cancel: "Cancel", speakFail: "This browser does not support reading aloud.",
      settings: "Voice settings", vTr: "Turkish voice", vEn: "English voice", auto: "Automatic (best voice)", speed: "Speaking speed", test: "Test", close: "Close",
      sample: "Hello, the library is open from eight to twenty-three on weekdays.", noVoices: "No voice for this language was found in this browser."
    }
  };
  function lang() { return document.documentElement.lang === "en" ? "en" : "tr"; }
  function tx(k) { return TXT[lang()][k]; }
  function consented() { try { return localStorage.getItem(CONSENT) === "1"; } catch (e) { return false; } }

  var rec = null, listening = false, speaking = false;
  var form = document.getElementById("form"), input = document.getElementById("message"), send = document.getElementById("sendBtn");
  var wrap = form && form.parentNode;
  if (!form || !input || !send) { window.CampusVoice = { canSpeak: false }; return; }

  var mic = document.createElement("button");
  mic.type = "button"; mic.id = "micBtn"; mic.className = "mic";
  var svgNS = "http://www.w3.org/2000/svg", svg = document.createElementNS(svgNS, "svg"), use = document.createElementNS(svgNS, "use");
  svg.setAttribute("class", "i"); svg.setAttribute("aria-hidden", "true");
  use.setAttribute("href", send.querySelector("use").getAttribute("href").replace(/#.*$/, "#mic")); svg.appendChild(use); mic.appendChild(svg);
  form.insertBefore(mic, send);
  var note = document.createElement("div"); note.id = "voiceNote"; note.className = "voice-note"; note.setAttribute("role", "status"); note.hidden = true;
  wrap.insertBefore(note, form);

  function say(text, kind) { note.textContent = ""; note.className = "voice-note" + (kind ? " " + kind : ""); if (text) { note.appendChild(document.createTextNode(text)); } note.hidden = !text; }
  function label() { mic.setAttribute("aria-label", listening ? tx("micStop") : tx("mic")); mic.title = mic.getAttribute("aria-label"); mic.setAttribute("aria-pressed", String(listening)); mic.classList.toggle("listening", listening); }

  function start() {
    rec = new SR(); rec.lang = lang() === "en" ? "en-US" : "tr-TR"; rec.interimResults = true; rec.continuous = false; rec.maxAlternatives = 1;
    var base = input.value ? input.value.replace(/\s+$/, "") + " " : "";
    rec.onresult = function (e) {
      var text = ""; for (var i = 0; i < e.results.length; i++) { text += e.results[i][0].transcript; }
      input.value = (base + text).slice(0, input.maxLength > 0 ? input.maxLength : 500); input.dispatchEvent(new Event("input", { bubbles: true }));
    };
    rec.onerror = function (e) {
      var m = { "not-allowed": "denied", "service-not-allowed": "denied", "audio-capture": "nomic", "no-speech": "nospeech", "network": "network" }[e.error];
      if (e.error !== "aborted") { say(tx(m || "failed"), "warn"); }
    };
    rec.onend = function () { listening = false; label(); if (note.className.indexOf("warn") === -1) { say(""); } input.focus(); };
    try { rec.start(); listening = true; label(); say(tx("listening"), "live"); } catch (err) { listening = false; label(); say(tx("failed"), "warn"); }
  }
  function askConsent() {
    note.textContent = ""; note.className = "voice-note consent"; note.hidden = false;
    var p = document.createElement("p"); p.textContent = tx("privacy"); note.appendChild(p);
    var ok = document.createElement("button"); ok.type = "button"; ok.className = "btn sm primary"; ok.textContent = tx("ok");
    var no = document.createElement("button"); no.type = "button"; no.className = "btn sm"; no.textContent = tx("cancel");
    ok.addEventListener("click", function () { try { localStorage.setItem(CONSENT, "1"); } catch (e) { /* ignore */ } say(""); start(); });
    no.addEventListener("click", function () { say(""); });
    note.appendChild(ok); note.appendChild(no); ok.focus();
  }
  mic.addEventListener("click", function () {
    if (!SR) { say(tx("unsupported"), "warn"); return; }
    if (listening) { rec.stop(); return; }
    if (!consented()) { askConsent(); return; }
    say(""); start();
  });
  label();
  new MutationObserver(label).observe(document.documentElement, { attributes: true, attributeFilter: ["lang"] });

  // ---- speech: voice choice, speed, readable text ----
  var PREF = "campusbot.voicePrefs", prefs = { tr: "", en: "", rate: 1 };
  try { var saved = JSON.parse(localStorage.getItem(PREF) || "null"); if (saved && typeof saved === "object") { prefs.tr = String(saved.tr || ""); prefs.en = String(saved.en || ""); prefs.rate = Math.min(1.5, Math.max(0.6, Number(saved.rate) || 1)); } } catch (e) { /* ignore */ }
  function savePrefs() { try { localStorage.setItem(PREF, JSON.stringify(prefs)); } catch (e) { /* ignore */ } }
  var GOOD = /natural|neural|online|premium|enhanced|google|siri|microsoft .* online/i, POOR = /compact|espeak|festival|novelty/i;
  function voicesFor(code) {
    if (!synth) { return []; }
    return synth.getVoices().filter(function (v) { return v.lang && v.lang.toLowerCase().replace("_", "-").indexOf(code) === 0; })
      .sort(function (a, b) { return score(b) - score(a) || a.name.localeCompare(b.name); });
  }
  function score(v) { return (GOOD.test(v.name) ? 4 : 0) + (POOR.test(v.name) ? -4 : 0) + (v.localService ? 0 : 1) + (/^(tr-tr|en-us|en-gb)$/i.test(v.lang.replace("_", "-")) ? 1 : 0); }
  function pickVoice(code) {
    var list = voicesFor(code), chosen = prefs[code];
    for (var i = 0; i < list.length; i++) { if (chosen && list[i].voiceURI === chosen) { return list[i]; } }
    return list[0] || null;
  }
  // Turns the plain text of an answer into text a speech engine reads well: no markers, ranges and ratios spelled out.
  function speakable(text, code) {
    var en = code === "en", t = String(text);
    t = t.replace(/https?:\/\/\S+/g, " ").replace(/\((?:\/[a-z]+)\)/g, " ").replace(/\/[a-z]{3,20}\b/g, " ");
    t = t.replace(/^\s*(?:#{1,6}|[-*•→!?]{1,2})\s+/gm, "").replace(/[•→↔·]/g, ", ").replace(/[*_`#]/g, "");
    t = t.replace(/(\d{1,2}):(\d{2})\s*[–—-]\s*(\d{1,2}):(\d{2})/g, en ? "$1:$2 to $3:$4" : "$1:$2 ile $3:$4 arası");
    t = t.replace(/(\d)\s*[–—]\s*(\d)/g, en ? "$1 to $2" : "$1 ile $2 arası");
    t = t.replace(/\b7\s*\/\s*24\b|\b24\s*\/\s*7\b/g, en ? "twenty-four seven" : "yedi yirmi dört");
    t = t.replace(/(\d)\s*%|%\s*(\d+)/g, function (m, a, b) { return en ? (a || b) + " percent" : "yüzde " + (a || b); });
    t = t.replace(/(\d+)\s*(?:TL|₺)/g, en ? "$1 Turkish lira" : "$1 lira").replace(/&/g, en ? " and " : " ve ").replace(/\s*\|\s*/g, ", ");
    t = t.replace(/\b(\d{1,2}):00\b/g, en ? "$1 o'clock" : "saat $1");
    t = t.replace(/\s*\/\s*/g, en ? " or " : " veya ").replace(/[()]/g, ", ").replace(/\n+/g, ". ").replace(/\.\s*\./g, ".").replace(/,\s*,/g, ",").replace(/\s{2,}/g, " ");
    return t.trim();
  }
  function speak(text, language, done) {
    if (!synth) { say(tx("speakFail"), "warn"); return; }
    synth.cancel();
    var code = language === "en" ? "en" : "tr", u = new window.SpeechSynthesisUtterance(speakable(text, code).slice(0, 2000)), v = pickVoice(code);
    u.lang = v ? v.lang : (code === "en" ? "en-US" : "tr-TR"); if (v) { u.voice = v; }
    u.rate = prefs.rate; speaking = true;
    u.onend = u.onerror = function () { speaking = false; if (done) { done(); } };
    synth.speak(u);
  }

  // ---- settings panel ----
  var gear = null, panel = null;
  function buildPanel() {
    panel = document.createElement("div"); panel.id = "voicePanel"; panel.className = "voice-note voice-panel"; panel.hidden = true;
    function row(label, ctrl) { var l = document.createElement("label"); l.appendChild(document.createTextNode(label + " ")); l.appendChild(ctrl); panel.appendChild(l); }
    function sel(code) {
      var s = document.createElement("select"); s.id = "voiceSel-" + code;
      var o = document.createElement("option"); o.value = ""; o.textContent = tx("auto"); s.appendChild(o);
      voicesFor(code).forEach(function (v) { var x = document.createElement("option"); x.value = v.voiceURI; x.textContent = v.name + " (" + v.lang + ")"; s.appendChild(x); });
      s.value = prefs[code]; if (s.value !== prefs[code]) { s.value = ""; }
      s.addEventListener("change", function () { prefs[code] = s.value; savePrefs(); }); return s;
    }
    row(tx("vTr"), sel("tr")); row(tx("vEn"), sel("en"));
    var r = document.createElement("input"); r.type = "range"; r.min = "0.6"; r.max = "1.5"; r.step = "0.1"; r.value = String(prefs.rate); r.id = "voiceRate";
    var out = document.createElement("output"); out.textContent = prefs.rate.toFixed(1) + "x";
    r.addEventListener("input", function () { prefs.rate = Number(r.value); out.textContent = prefs.rate.toFixed(1) + "x"; savePrefs(); });
    var wrapR = document.createElement("span"); wrapR.appendChild(r); wrapR.appendChild(out); row(tx("speed"), wrapR);
    var test = document.createElement("button"); test.type = "button"; test.className = "btn sm"; test.textContent = tx("test");
    test.addEventListener("click", function () { if (speaking) { window.CampusVoice.stop(); } else { speak(tx("sample"), lang()); } });
    var close = document.createElement("button"); close.type = "button"; close.className = "btn sm"; close.textContent = tx("close");
    close.addEventListener("click", function () { panel.hidden = true; gear.setAttribute("aria-expanded", "false"); });
    panel.appendChild(test); panel.appendChild(close);
    wrap.insertBefore(panel, form);
  }
  if (synth) {
    gear = document.createElement("button"); gear.type = "button"; gear.id = "voiceBtn"; gear.className = "mic gear"; gear.setAttribute("aria-expanded", "false"); gear.setAttribute("aria-controls", "voicePanel");
    gear.textContent = "\u2699"; form.insertBefore(gear, mic);
    function glabel() { gear.setAttribute("aria-label", tx("settings")); gear.title = tx("settings"); }
    glabel();
    new MutationObserver(function () { glabel(); if (panel) { panel.remove(); panel = null; } }).observe(document.documentElement, { attributes: true, attributeFilter: ["lang"] });
    gear.addEventListener("click", function () {
      if (!panel) { buildPanel(); }
      panel.hidden = !panel.hidden; gear.setAttribute("aria-expanded", String(!panel.hidden));
    });
    if (synth.addEventListener) { synth.addEventListener("voiceschanged", function () { if (panel) { var open = !panel.hidden; panel.remove(); panel = null; if (open) { buildPanel(); panel.hidden = false; } } }); }
  }

  window.CampusVoice = {
    canListen: !!SR, canSpeak: !!synth, speakable: speakable, pickVoice: pickVoice,
    speaking: function () { return speaking; },
    stop: function () { if (synth) { synth.cancel(); } speaking = false; },
    speak: speak
  };
})();
