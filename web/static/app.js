(function () {
  "use strict";

  /* ---------------------------------------------------------------- text */
  var I18N = {
    tr: {
      skip: "Mesaj kutusuna geç", brandSub: "Kampüs asistanı", newChat: "Yeni sohbet", chats: "Sohbetler", services: "Hizmetler",
      searchChats: "Sohbetlerde ara", status: "Çevrimiçi", demoBadge: "Demo verisi", newChatTitle: "Yeni sohbet",
      welcomeEyebrow: "Kampüs asistanı", welcomeTitle: "Merhaba, nasıl yardımcı olabilirim?",
      welcomeText: "Bir hizmet seçin ya da sorunuzu Türkçe veya İngilizce yazın.",
      demoNotice: "Gösterilen kampüs bilgileri (saatler, fiyatlar, yerler) kurgusaldır; demo amaçlı hazırlanmıştır.",
      popular: "Sık sorulanlar", retry: "Tekrar dene", inputLabel: "Mesajınız", placeholder: "Bir soru yazın…", send: "Gönder",
      fineprint: "Kural tabanlı bir asistandır; yapay zekâ dil modeli değildir. Kişisel bilgi paylaşmayın.",
      renameTitle: "Sohbeti yeniden adlandır", cancel: "Vazgeç", save: "Kaydet", delete: "Sil", close: "Kapat",
      deleteTitle: "Sohbet silinsin mi?", deleteText: "Bu sohbet bu tarayıcıdan kalıcı olarak silinir. Geri alınamaz.",
      exportTxt: "Metin (.txt)", exportJson: "JSON (.json)", exportAll: "Tüm sohbetler (.json)",
      you: "Siz", bot: "Asistan", copy: "Kopyala", listen: "Dinle", stopListen: "Durdur", copied: "Kopyalandı", copyFail: "Kopyalanamadı",
      regenerate: "Yeniden oluştur", retryMsg: "Tekrar gönder", helpful: "Yararlı", notHelpful: "Yararlı değil",
      thanks: "Geri bildiriminiz için teşekkürler", feedbackFail: "Geri bildirim gönderilemedi",
      lowConf: "Bu yanıttan emin değilim. Soruyu başka türlü sormayı deneyin.", corrected: "yazım düzeltildi",
      noChats: "Henüz sohbet yok.", noResults: "Sonuç bulunamadı.", messages: "mesaj", openChat: "Sohbeti aç",
      deleteChat: "Sohbeti sil", renamed: "Sohbet yeniden adlandırıldı", deleted: "Sohbet silindi", exported: "Dışa aktarıldı",
      newStarted: "Yeni sohbet başladı", mapTitle: "Kampüs haritası", mapSub: "Kurgusal demo harita", topicsCount: "konu", askExample: "Sor",
      errNetwork: "Sunucuya ulaşılamadı. Bağlantınızı kontrol edip tekrar deneyin.",
      errRate: "Çok hızlı mesaj gönderiyorsunuz. Birkaç saniye bekleyin.", errServer: "Bir sorun oluştu. Lütfen tekrar deneyin.",
      errLong: "Mesaj çok uzun.", errEmpty: "Mesaj boş olamaz.", storageFull: "Tarayıcı depolaması dolu; eski sohbetleri silin.",
      loadErrorTitle: "Hizmetler yüklenemedi", loadErrorText: "Sunucuya ulaşılamadı.", typing: "Asistan yazıyor",
      aboutTitle: "Hakkında ve gizlilik", menu: "Menü", collapse: "Kenar çubuğunu daralt", expand: "Kenar çubuğunu genişlet",
      themeLight: "Açık temaya geç", themeDark: "Koyu temaya geç", other: "Diğer", conversation: "Sohbet",
      exportedOn: "Dışa aktarma tarihi", greetingBot: "Asistan",
      about: [
        "Bu asistan kural tabanlıdır: sorunuzu bilgi tabanındaki kalıplar ve anahtar kelimelerle eşleştirir. Yapay zekâ dil modeli (LLM) değildir ve cevap uydurmaz.",
        "Sohbetleriniz yalnızca bu tarayıcıda (yerel depolama) tutulur; sunucu sohbet metinlerinizi saklamaz. Silmek için sohbeti silin ya da tarayıcı verilerini temizleyin.",
        "Sunucu yalnızca anonim kullanım istatistikleri tutar: konu, dil, zaman ve yanıt süresi. Mesaj metni, IP adresi veya kimlik bilgisi tutulmaz.",
        "Kişisel bilgi (öğrenci numarası, şifre vb.) yazmayın.",
        "Kısayollar: Enter gönderir, Shift+Enter yeni satır, Ctrl+K sohbetlerde arar, Esc pencereyi kapatır."],
      aboutDemo: "Gösterilen kampüs bilgileri kurgusaldır (Demo Kampüs).",
      aboutLog: "Bu sunucuda, işletmeci tarafından açılmış bir metin günlüğü vardır: kişisel veriler maskelenerek mesajlar kaydedilir."
    },
    en: {
      skip: "Skip to message box", brandSub: "Campus assistant", newChat: "New chat", chats: "Chats", services: "Services",
      searchChats: "Search chats", status: "Online", demoBadge: "Demo data", newChatTitle: "New chat",
      welcomeEyebrow: "Campus assistant", welcomeTitle: "Hello, how can I help?",
      welcomeText: "Pick a service or type your question in Turkish or English.",
      demoNotice: "The campus information shown (hours, prices, places) is fictional and made for demonstration.",
      popular: "Frequently asked", retry: "Try again", inputLabel: "Your message", placeholder: "Ask a question…", send: "Send",
      fineprint: "A rule-based assistant, not an AI language model. Do not share personal data.",
      renameTitle: "Rename conversation", cancel: "Cancel", save: "Save", delete: "Delete", close: "Close",
      deleteTitle: "Delete this conversation?", deleteText: "It will be permanently removed from this browser. This cannot be undone.",
      exportTxt: "Text (.txt)", exportJson: "JSON (.json)", exportAll: "All conversations (.json)",
      you: "You", bot: "Assistant", copy: "Copy", listen: "Listen", stopListen: "Stop", copied: "Copied", copyFail: "Could not copy",
      regenerate: "Regenerate", retryMsg: "Send again", helpful: "Helpful", notHelpful: "Not helpful",
      thanks: "Thanks for your feedback", feedbackFail: "Could not send feedback",
      lowConf: "I'm not sure about this answer. Try rephrasing your question.", corrected: "spelling corrected",
      noChats: "No conversations yet.", noResults: "No results.", messages: "messages", openChat: "Open conversation",
      deleteChat: "Delete conversation", renamed: "Conversation renamed", deleted: "Conversation deleted", exported: "Exported",
      newStarted: "New conversation started", mapTitle: "Campus map", mapSub: "Fictional demo map", topicsCount: "topics", askExample: "Ask",
      errNetwork: "Could not reach the server. Check your connection and try again.",
      errRate: "You are sending messages too fast. Please wait a few seconds.", errServer: "Something went wrong. Please try again.",
      errLong: "The message is too long.", errEmpty: "The message is empty.", storageFull: "Browser storage is full; delete old conversations.",
      loadErrorTitle: "Services could not be loaded", loadErrorText: "The server could not be reached.", typing: "Assistant is typing",
      aboutTitle: "About and privacy", menu: "Menu", collapse: "Collapse sidebar", expand: "Expand sidebar",
      themeLight: "Switch to light theme", themeDark: "Switch to dark theme", other: "Other", conversation: "Conversation",
      exportedOn: "Exported on", greetingBot: "Assistant",
      about: [
        "This assistant is rule-based: it matches your question with patterns and keywords from its knowledge base. It is not an AI language model (LLM) and does not make answers up.",
        "Your conversations are kept only in this browser (local storage); the server does not store your conversation text. Delete a conversation or clear your browser data to remove them.",
        "The server keeps only anonymous usage statistics: topic, language, time and response time. No message text, IP address or identity is stored.",
        "Do not type personal data (student number, passwords, etc.).",
        "Shortcuts: Enter sends, Shift+Enter adds a line, Ctrl+K searches chats, Esc closes dialogs."],
      aboutDemo: "The campus information shown is fictional (Demo Campus).",
      aboutLog: "This server has a text log switched on by its operator: messages are stored with personal data masked."
    }
  };

  /* ---------------------------------------------------------------- helpers */
  var $ = function (id) { return document.getElementById(id); };
  var body = document.body;
  var ICONS = body.getAttribute("data-icons");
  var MAX = parseInt(body.getAttribute("data-max-chars"), 10) || 300;
  var BOT = body.getAttribute("data-bot-name") || "Bot";
  var DEMO = body.getAttribute("data-demo") === "1";
  var TEXT_LOG = body.getAttribute("data-text-log") === "1";
  var SVG = "http://www.w3.org/2000/svg";
  var KEY = "campusbot.v2", LANG_KEY = "campusbot.lang", THEME_KEY = "campusbot.theme", SIDE_KEY = "campusbot.sidebar";
  var MAX_CONVERSATIONS = 60, MAX_MESSAGES = 400;

  var app = { lang: "tr", config: null, data: { activeId: null, conversations: [] }, busy: false, tab: "chats", search: "", serviceOpen: null, pendingDelete: null };

  function t(key) { var v = I18N[app.lang][key]; return v === undefined ? key : v; }
  function uid() { return Date.now().toString(36) + Math.random().toString(36).slice(2, 8); }
  function el(tag, cls, text) { var n = document.createElement(tag); if (cls) { n.className = cls; } if (text !== undefined) { n.textContent = text; } return n; }
  // ---- structured answers (same line syntax as src/richtext.py; built from text nodes only, links limited to this site) ----
  var LINK_PATHS = ["/announcements", "/calendar", "/events", "/faq", "/support", "/map"];
  var LINK_RE = /\[\[([^\]|\n]{1,60})\|(\/[a-z]{1,20})\]\]/g;
  var STEP_RE = /^(\d{1,2})[.)] +(.+)$/;
  function hasMarkup(text) { return /(^|\n)(## |- |!! |\?\? |\d{1,2}[.)] )|\[\[/.test(text); }
  function renderRich(box, text) {
    box.classList.add("rich");
    var list = null, listKind = "", info = null;
    function endLists() { list = null; listKind = ""; info = null; }
    text.split("\n").forEach(function (raw) {
      var line = raw.replace(/\s+$/, ""); if (!line.trim()) { endLists(); return; }
      var links = []; var m;
      LINK_RE.lastIndex = 0;
      while ((m = LINK_RE.exec(line)) !== null) { if (LINK_PATHS.indexOf(m[2]) >= 0) { links.push({ label: m[1], path: m[2] }); } }
      var rest = line.replace(LINK_RE, "").trim();
      var st = STEP_RE.exec(line);
      if (line.indexOf("## ") === 0) { endLists(); box.appendChild(el("h4", "r-head", line.slice(3).trim())); }
      else if (line.indexOf("- ") === 0) { if (listKind !== "ul") { list = el("ul", "r-list"); box.appendChild(list); listKind = "ul"; info = null; } list.appendChild(el("li", "", line.slice(2).trim())); }
      else if (st) { if (listKind !== "ol") { list = el("ol", "r-steps"); box.appendChild(list); listKind = "ol"; info = null; } list.appendChild(el("li", "", st[2].trim())); }
      else if (line.indexOf("!! ") === 0) { endLists(); var n = el("div", "r-notice"); n.appendChild(icon("info", "sm")); n.appendChild(el("span", "", line.slice(3).trim())); box.appendChild(n); }
      else if (line.indexOf("?? ") === 0 && line.indexOf("|") > 0) {
        if (!info) { info = el("dl", "r-info"); box.appendChild(info); list = null; listKind = ""; }
        var parts = line.slice(3).split("|"); info.appendChild(el("dt", "", parts[0].trim())); info.appendChild(el("dd", "", parts.slice(1).join("|").trim()));
      }
      else if (rest) { endLists(); box.appendChild(el("p", "", rest)); }
      if (links.length) {
        var row = el("div", "r-links");
        links.forEach(function (l) { var a = el("a", "r-link", l.label); a.href = l.path; a.target = "_blank"; a.rel = "noopener"; row.appendChild(a); });
        box.appendChild(row); endLists();
      }
    });
  }
  function plainText(text) {
    return text.split("\n").map(function (l) {
      return l.replace(LINK_RE, function (_all, label, path) { return label + " (" + path + ")"; }).replace(/^## /, "").replace(/^!! /, "! ").replace(/^\?\? ([^|]*)\|\s*/, "$1: ").replace(/^- /, "• ");
    }).join("\n");
  }

  function icon(name, cls) {
    var s = document.createElementNS(SVG, "svg"), u = document.createElementNS(SVG, "use");
    s.setAttribute("class", "i" + (cls ? " " + cls : "")); s.setAttribute("aria-hidden", "true");
    u.setAttribute("href", ICONS + "#" + name); s.appendChild(u); return s;
  }
  function lower(s) { return String(s).toLocaleLowerCase(app.lang === "tr" ? "tr-TR" : "en-US"); }
  function clip(s, n) { s = String(s).replace(/\s+/g, " ").trim(); return s.length > n ? s.slice(0, n - 1) + "…" : s; }
  function timeLabel(iso) {
    var d = iso ? new Date(iso) : new Date(); if (isNaN(d.getTime())) { d = new Date(); }
    return d.toLocaleTimeString(app.lang === "tr" ? "tr-TR" : "en-GB", { hour: "2-digit", minute: "2-digit" });
  }
  function dateLabel(iso) {
    var d = new Date(iso); if (isNaN(d.getTime())) { return ""; }
    return d.toLocaleDateString(app.lang === "tr" ? "tr-TR" : "en-GB", { day: "numeric", month: "short" });
  }

  function toast(text, isError) {
    var box = $("toasts"), n = el("div", "toast" + (isError ? " error" : ""));
    n.appendChild(icon(isError ? "alert" : "check", "sm")); n.appendChild(el("span", "", text)); box.appendChild(n);
    setTimeout(function () { n.remove(); }, 3600);
  }

  /* ---------------------------------------------------------------- storage */
  function sanitizeMessage(m) {
    if (!m || typeof m !== "object" || typeof m.text !== "string" || (m.role !== "user" && m.role !== "bot")) { return null; }
    return {
      id: String(m.id || uid()), role: m.role, text: m.text.slice(0, 4000), time: typeof m.time === "string" ? m.time : new Date().toISOString(),
      kind: typeof m.kind === "string" ? m.kind : "", confidence: typeof m.confidence === "string" ? m.confidence : "",
      topic: typeof m.topic === "string" ? m.topic : "", corrected: m.corrected === true,
      suggestions: Array.isArray(m.suggestions) ? m.suggestions.filter(function (s) { return typeof s === "string"; }).slice(0, 6) : [],
      token: typeof m.token === "string" ? m.token : "", rating: m.rating === 1 || m.rating === -1 ? m.rating : 0,
      prevState: typeof m.prevState === "string" ? m.prevState : "", replyTo: typeof m.replyTo === "string" ? m.replyTo : "", failed: m.failed === true
    };
  }
  function loadData() {
    var out = { activeId: null, conversations: [] };
    try {
      var raw = JSON.parse(localStorage.getItem(KEY) || "null");
      if (raw && Array.isArray(raw.conversations)) {
        raw.conversations.slice(0, MAX_CONVERSATIONS).forEach(function (c) {
          if (!c || typeof c.id !== "string" || !Array.isArray(c.messages)) { return; }
          out.conversations.push({
            id: c.id, title: typeof c.title === "string" ? c.title.slice(0, 60) : "", auto: c.auto !== false,
            created: typeof c.created === "string" ? c.created : new Date().toISOString(),
            updated: typeof c.updated === "string" ? c.updated : new Date().toISOString(),
            state: typeof c.state === "string" ? c.state : "",
            messages: c.messages.map(sanitizeMessage).filter(Boolean).slice(-MAX_MESSAGES)
          });
        });
        out.activeId = typeof raw.activeId === "string" ? raw.activeId : null;
      }
    } catch (e) { /* damaged data: start empty */ }
    return out;
  }
  function save() {
    try { localStorage.setItem(KEY, JSON.stringify(app.data)); }
    catch (e) { toast(t("storageFull"), true); }
  }
  function pref(key, value) { try { if (value === undefined) { return localStorage.getItem(key); } localStorage.setItem(key, value); } catch (e) { /* ignore */ } return null; }

  function active() { return app.data.conversations.find(function (c) { return c.id === app.data.activeId; }) || null; }
  function byId(id) { return app.data.conversations.find(function (c) { return c.id === id; }) || null; }
  function createConversation() {
    var now = new Date().toISOString();
    var c = { id: uid(), title: "", auto: true, created: now, updated: now, state: "", messages: [] };
    app.data.conversations.unshift(c);
    if (app.data.conversations.length > MAX_CONVERSATIONS) { app.data.conversations.length = MAX_CONVERSATIONS; }
    app.data.activeId = c.id; return c;
  }
  function convTitle(c) { return c.title || t("newChatTitle"); }

  /* ---------------------------------------------------------------- rendering */
  function applyLang() {
    document.documentElement.lang = app.lang;
    document.title = BOT + " · " + t("brandSub");
    document.querySelectorAll("[data-i18n]").forEach(function (n) { n.textContent = t(n.getAttribute("data-i18n")); });
    document.querySelectorAll("[data-i18n-placeholder]").forEach(function (n) { n.setAttribute("placeholder", t(n.getAttribute("data-i18n-placeholder"))); });
    $("sendBtn").setAttribute("aria-label", t("send"));
    $("menuBtn").setAttribute("aria-label", t("menu"));
    $("renameBtn").setAttribute("aria-label", t("renameTitle")); $("renameBtn").title = t("renameTitle");
    $("exportBtn").setAttribute("aria-label", t("exportJson")); $("exportBtn").title = t("exportTxt") + " / " + t("exportJson");
    $("deleteBtn").setAttribute("aria-label", t("deleteChat")); $("deleteBtn").title = t("deleteChat");
    $("aboutBtn").setAttribute("aria-label", t("aboutTitle"));
    document.querySelectorAll(".seg-btn").forEach(function (b) { b.setAttribute("aria-pressed", String(b.getAttribute("data-lang") === app.lang)); });
    $("deleteText").textContent = t("deleteText");
    var list = $("aboutList"); list.textContent = "";
    t("about").forEach(function (s) { list.appendChild(el("li", "", s)); });
    if (DEMO) { list.appendChild(el("li", "", t("aboutDemo"))); }
    if (TEXT_LOG) { list.appendChild(el("li", "", t("aboutLog"))); }
    updateThemeButton(); updateCollapseButton(); renderAll();
  }

  function renderAll() { renderSidebar(); renderServices(); renderConversation(); updateSend(); }

  function renderSidebar() {
    var list = $("convList"), q = lower(app.search.trim()), shown = 0;
    list.textContent = "";
    app.data.conversations.forEach(function (c) {
      var hit = "";
      if (q) {
        var inTitle = lower(convTitle(c)).indexOf(q) !== -1;
        var msg = c.messages.find(function (m) { return lower(m.text).indexOf(q) !== -1; });
        if (!inTitle && !msg) { return; }
        if (msg && !inTitle) { hit = clip(msg.text, 60); }
      }
      shown += 1;
      var li = el("li", "conv" + (c.id === app.data.activeId ? " active" : ""));
      var open = el("button", "conv-open"); open.type = "button"; open.title = t("openChat");
      if (c.id === app.data.activeId) { open.setAttribute("aria-current", "true"); }
      open.appendChild(el("span", "conv-title", convTitle(c)));
      open.appendChild(el("span", "conv-meta", hit || (dateLabel(c.updated) + " · " + c.messages.length + " " + t("messages"))));
      open.addEventListener("click", function () { switchTo(c.id); closeMenu(); });
      var del = el("button", "icon-btn conv-del"); del.type = "button"; del.appendChild(icon("trash", "sm"));
      del.setAttribute("aria-label", t("deleteChat") + ": " + convTitle(c));
      del.addEventListener("click", function () { askDelete(c.id); });
      li.appendChild(open); li.appendChild(del); list.appendChild(li);
    });
    var note = $("convEmpty");
    note.hidden = shown > 0;
    note.textContent = app.data.conversations.length ? t("noResults") : t("noChats");
  }

  function renderServices() {
    var grid = $("serviceGrid"), nav = $("serviceNav"), chips = $("welcomeChips");
    grid.textContent = ""; nav.textContent = ""; chips.textContent = "";
    if (!app.config) { return; }
    var cats = app.config.categories.slice();
    if (app.config.other && app.config.other.length) { cats.push({ slug: "_other", title: { tr: I18N.tr.other, en: I18N.en.other }, icon: "info", topics: app.config.other }); }
    cats.forEach(function (cat) {
      var card = el("button", "svc-card"); card.type = "button";
      card.setAttribute("aria-expanded", String(app.serviceOpen === cat.slug));
      card.setAttribute("aria-controls", "serviceDetail");
      var ic = el("span", "svc-icon"); ic.appendChild(icon(cat.icon, "lg"));
      var txt = el("span"); txt.appendChild(el("strong", "", cat.title[app.lang]));
      txt.appendChild(el("span", "sub", cat.topics.length + " " + t("topicsCount")));
      card.appendChild(ic); card.appendChild(txt);
      card.addEventListener("click", function () { app.serviceOpen = app.serviceOpen === cat.slug ? null : cat.slug; renderServices(); });
      grid.appendChild(card);

      var det = el("details", "svc"); var sum = el("summary"); sum.appendChild(icon(cat.icon)); sum.appendChild(el("span", "", cat.title[app.lang]));
      det.appendChild(sum); var tl = el("div", "svc-topics");
      cat.topics.forEach(function (topic) {
        var b = el("button", "", topic.title[app.lang]); b.type = "button";
        b.addEventListener("click", function () { closeMenu(); ask(topic.example[app.lang] || topic.title[app.lang]); });
        tl.appendChild(b);
      });
      det.appendChild(tl); nav.appendChild(det);
    });
    var mapCard = el("a", "svc-card map-card"); mapCard.href = "/map"; mapCard.target = "_blank"; mapCard.rel = "noopener";
    var mapIc = el("span", "svc-icon"); mapIc.appendChild(icon("map", "lg"));
    var mapTxt = el("span"); mapTxt.appendChild(el("strong", "", t("mapTitle"))); mapTxt.appendChild(el("span", "sub", t("mapSub")));
    mapCard.appendChild(mapIc); mapCard.appendChild(mapTxt); grid.appendChild(mapCard);
    var detail = $("serviceDetail"), open = cats.find(function (c) { return c.slug === app.serviceOpen; });
    detail.hidden = !open; detail.textContent = "";
    if (open) {
      detail.appendChild(el("h3", "", open.title[app.lang]));
      var rows = el("div", "topic-list");
      open.topics.forEach(function (topic) {
        var r = el("button", "topic-row"); r.type = "button";
        r.appendChild(el("strong", "", topic.title[app.lang]));
        r.appendChild(el("span", "q", topic.example[app.lang]));
        r.addEventListener("click", function () { ask(topic.example[app.lang] || topic.title[app.lang]); });
        rows.appendChild(r);
      });
      detail.appendChild(rows);
    }
    (app.config.suggestions[app.lang] || []).forEach(function (text) {
      var c = el("button", "chip", text); c.type = "button"; c.addEventListener("click", function () { ask(text); }); chips.appendChild(c);
    });
  }

  function toolButton(name, label, onClick, pressed) {
    var b = el("button", "tool"); b.type = "button"; b.appendChild(icon(name, "sm")); b.appendChild(el("span", "", label));
    b.setAttribute("aria-label", label); if (pressed !== undefined) { b.setAttribute("aria-pressed", String(pressed)); }
    b.addEventListener("click", onClick); return b;
  }

  function buildMessage(c, m, isLast, animate) {
    var li = el("li", "msg " + (m.role === "user" ? "user" : "bot") + (m.failed ? " failed" : "") + (animate ? " new" : ""));
    var who = el("div", "who");
    if (m.role === "bot") { who.appendChild(el("span", "mark", BOT.charAt(0).toUpperCase())); who.appendChild(el("span", "", BOT)); }
    else { who.appendChild(el("span", "", t("you"))); }
    var bubble = el("div", "bubble"); if (m.role === "bot" && hasMarkup(m.text)) { renderRich(bubble, m.text); } else { bubble.textContent = m.text; }
    li.appendChild(who); li.appendChild(bubble);
    var meta = el("div", "meta"); var tm = el("time", "", timeLabel(m.time)); tm.dateTime = m.time; meta.appendChild(tm);
    if (m.role === "bot") {
      var tools = el("span", "tools");
      tools.appendChild(toolButton("copy", t("copy"), function () { copyText(plainText(m.text)); }));
      if (window.CampusVoice && window.CampusVoice.canSpeak) {
        var say = toolButton("volume", t("listen"), function () {
          if (window.CampusVoice.speaking()) { window.CampusVoice.stop(); say.lastChild.textContent = t("listen"); return; }
          say.lastChild.textContent = t("stopListen");
          window.CampusVoice.speak(plainText(m.text), app.lang, function () { say.lastChild.textContent = t("listen"); });
        });
        tools.appendChild(say);
      }
      if (m.token) {
        tools.appendChild(toolButton("thumb-up", t("helpful"), function () { rate(c.id, m.id, 1); }, m.rating === 1));
        tools.appendChild(toolButton("thumb-down", t("notHelpful"), function () { rate(c.id, m.id, -1); }, m.rating === -1));
      }
      if (isLast && m.replyTo) { tools.appendChild(toolButton("refresh", t("regenerate"), function () { regenerate(c.id, m.id); })); }
      meta.appendChild(tools);
      if (m.corrected) { meta.appendChild(el("span", "badge", t("corrected"))); }
    } else if (m.failed) {
      meta.appendChild(toolButton("refresh", t("retryMsg"), function () { retryFailed(c.id, m.id); }));
    }
    li.appendChild(meta);
    if (m.role === "bot" && m.confidence === "low" && (m.kind === "answer" || m.kind === "multi")) {
      var note = el("div", "note"); note.appendChild(icon("info", "sm")); note.appendChild(el("span", "", t("lowConf"))); li.appendChild(note);
    }
    if (m.role === "bot" && isLast && m.suggestions.length) {
      var chips = el("div", "chips");
      m.suggestions.forEach(function (s) { var b = el("button", "chip", s); b.type = "button"; b.addEventListener("click", function () { ask(s); }); chips.appendChild(b); });
      li.appendChild(chips);
    }
    return li;
  }

  function renderConversation(animateLast) {
    var c = active(), list = $("messages");
    list.textContent = "";
    var has = !!c && c.messages.length > 0;
    $("shell").classList.toggle("has-messages", has);
    $("convTitle").textContent = c ? convTitle(c) : t("newChatTitle");
    ["renameBtn", "exportBtn", "deleteBtn"].forEach(function (id) { $(id).hidden = !has; });
    $("exportMenu").hidden = true; $("exportBtn").setAttribute("aria-expanded", "false");
    if (!c) { return; }
    c.messages.forEach(function (m, i) { list.appendChild(buildMessage(c, m, i === c.messages.length - 1, animateLast && i >= c.messages.length - 1)); });
    scrollDown();
  }
  function scrollDown() { var s = $("stage"); s.scrollTop = s.scrollHeight; }

  function showTyping() {
    var li = el("li", "msg bot typing"); li.id = "typing";
    var b = el("div", "bubble"); b.setAttribute("role", "status");
    b.appendChild(el("span", "sr-only", t("typing"))); b.appendChild(el("i")); b.appendChild(el("i")); b.appendChild(el("i"));
    li.appendChild(b); $("messages").appendChild(li); scrollDown();
  }
  function hideTyping() { var n = $("typing"); if (n) { n.remove(); } }
  function showBanner(text, retry) { $("bannerText").textContent = text; $("retryBtn").hidden = !retry; $("banner").hidden = false; }
  function hideBanner() { $("banner").hidden = true; }

  /* ---------------------------------------------------------------- chat */
  function updateSend() {
    var input = $("message"), n = input.value.length;
    $("sendBtn").disabled = app.busy || input.value.trim().length === 0;
    $("counter").textContent = n >= MAX * 0.8 ? n + "/" + MAX : "";
    $("counter").classList.toggle("warn", n >= MAX * 0.95);
  }
  function autoGrow() { var i = $("message"); i.style.height = "auto"; i.style.height = Math.min(i.scrollHeight, 140) + "px"; }

  function ask(text) {
    if (app.busy) { return; }
    text = (text || "").trim();
    if (!text) { return; }
    if (text.length > MAX) { toast(t("errLong"), true); return; }
    hideBanner();
    var c = active() || createConversation();
    var m = { id: uid(), role: "user", text: text, time: new Date().toISOString(), prevState: c.state, failed: false, suggestions: [], rating: 0 };
    c.messages.push(m); c.updated = m.time; trim(c); save();
    $("message").value = ""; autoGrow(); renderAll(); renderConversation(true);
    send(c.id, m);
  }
  function trim(c) { if (c.messages.length > MAX_MESSAGES) { c.messages.splice(0, c.messages.length - MAX_MESSAGES); } }

  function errorText(status, data) {
    if (status === 429) { return t("errRate"); }
    if (data && data.error === "message_too_long") { return t("errLong"); }
    if (data && data.error === "empty_message") { return t("errEmpty"); }
    return t("errServer");
  }

  function send(convId, userMsg) {
    app.busy = true; updateSend(); showTyping();
    var started = Date.now();
    fetch("/api/chat", {
      method: "POST", credentials: "same-origin", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message: userMsg.text, language: app.lang, state: userMsg.prevState || "" })
    }).then(function (res) {
      return res.json().catch(function () { return null; }).then(function (data) { return { res: res, data: data }; });
    }).then(function (r) {
      var wait = Math.max(0, 450 - (Date.now() - started));
      return new Promise(function (resolve) { setTimeout(function () { resolve(r); }, wait); });
    }).then(function (r) {
      hideTyping();
      var c = byId(convId); if (!c) { return; }
      if (!r.res.ok || !r.data || !r.data.reply) {
        userMsg.failed = true; save(); renderConversation(); showBanner(errorText(r.res.status, r.data), true); return;
      }
      userMsg.failed = false;
      var rep = r.data.reply;
      var bot = sanitizeMessage({ id: uid(), role: "bot", text: rep.text, time: r.data.time ? new Date(r.data.time).toISOString() : new Date().toISOString(),
        kind: rep.kind, confidence: rep.confidence, topic: rep.topic_title || "", corrected: rep.corrected === true,
        suggestions: rep.suggestions || [], token: r.data.feedback_token || "", replyTo: userMsg.id });
      c.messages.push(bot); c.state = typeof r.data.state === "string" ? r.data.state : c.state; c.updated = bot.time;
      if (c.auto && !c.title) { c.title = clip(rep.topic_title || userMsg.text, 40); }
      trim(c); save(); renderAll(); renderConversation(true);
    }).catch(function () {
      hideTyping(); userMsg.failed = true; save(); renderConversation(); showBanner(t("errNetwork"), true);
    }).then(function () { app.busy = false; updateSend(); $("message").focus({ preventScroll: true }); });
  }

  function lastFailed() {
    var c = active(); if (!c) { return null; }
    for (var i = c.messages.length - 1; i >= 0; i--) { if (c.messages[i].role === "user" && c.messages[i].failed) { return { c: c, m: c.messages[i] }; } }
    return null;
  }
  function retryFailed(convId, msgId) {
    var c = byId(convId), m = c && c.messages.find(function (x) { return x.id === msgId; });
    if (!m || app.busy) { return; }
    hideBanner(); m.failed = false; renderConversation(); send(c.id, m);
  }
  function regenerate(convId, botId) {
    var c = byId(convId); if (!c || app.busy) { return; }
    var i = c.messages.findIndex(function (x) { return x.id === botId; });
    if (i < 1 || i !== c.messages.length - 1) { return; }
    var user = c.messages[i - 1]; if (user.role !== "user") { return; }
    c.messages.splice(i, 1); save(); renderConversation(); send(c.id, user);
  }
  function rate(convId, msgId, rating) {
    var c = byId(convId), m = c && c.messages.find(function (x) { return x.id === msgId; });
    if (!m || !m.token || m.rating === rating) { return; }
    fetch("/api/feedback", { method: "POST", credentials: "same-origin", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ token: m.token, rating: rating }) })
      .then(function (res) {
        if (!res.ok) { throw new Error("feedback"); }
        m.rating = rating; save(); renderConversation(); toast(t("thanks"));
      }).catch(function () { toast(t("feedbackFail"), true); });
  }

  function copyText(text) {
    function fallback() {
      var ta = el("textarea"); ta.value = text; ta.setAttribute("readonly", ""); ta.className = "sr-only"; document.body.appendChild(ta); ta.select();
      var ok = false; try { ok = document.execCommand("copy"); } catch (e) { ok = false; }
      ta.remove(); toast(ok ? t("copied") : t("copyFail"), !ok);
    }
    if (navigator.clipboard && window.isSecureContext) { navigator.clipboard.writeText(text).then(function () { toast(t("copied")); }, fallback); }
    else { fallback(); }
  }

  /* ---------------------------------------------------------------- conversations */
  function switchTo(id) { if (byId(id)) { app.data.activeId = id; save(); hideBanner(); renderAll(); renderConversation(); } }
  function newChat() {
    var c = active();
    if (c && c.messages.length === 0) { $("message").focus(); return; }
    createConversation(); save(); hideBanner(); renderAll(); closeMenu(); toast(t("newStarted")); $("message").focus();
  }
  function askDelete(id) { app.pendingDelete = id; $("dlgDelete").showModal(); }
  function doDelete() {
    var id = app.pendingDelete; app.pendingDelete = null; if (!id) { return; }
    app.data.conversations = app.data.conversations.filter(function (c) { return c.id !== id; });
    if (app.data.activeId === id) { app.data.activeId = app.data.conversations.length ? app.data.conversations[0].id : null; }
    save(); hideBanner(); renderAll(); toast(t("deleted"));
  }
  function download(name, mime, content) {
    var url = URL.createObjectURL(new Blob([content], { type: mime + ";charset=utf-8" }));
    var a = document.createElement("a"); a.href = url; a.download = name; document.body.appendChild(a); a.click(); a.remove();
    setTimeout(function () { URL.revokeObjectURL(url); }, 1000); toast(t("exported"));
  }
  function exportConv(kind) {
    var c = active(), stamp = new Date().toISOString().slice(0, 10);
    if (kind === "all") {
      download("campusbot-conversations-" + stamp + ".json", "application/json", JSON.stringify(app.data.conversations.map(plain), null, 2)); return;
    }
    if (!c) { return; }
    var base = "campusbot-" + (convTitle(c).toLowerCase().replace(/[^a-z0-9ğüşıöç]+/g, "-").replace(/^-|-$/g, "").slice(0, 30) || "chat") + "-" + stamp;
    if (kind === "json") { download(base + ".json", "application/json", JSON.stringify(plain(c), null, 2)); return; }
    var lines = [BOT + " — " + convTitle(c), t("exportedOn") + ": " + new Date().toLocaleString(app.lang === "tr" ? "tr-TR" : "en-GB"), ""];
    c.messages.forEach(function (m) { lines.push("[" + timeLabel(m.time) + "] " + (m.role === "user" ? t("you") : BOT) + ": " + (m.role === "bot" ? plainText(m.text) : m.text), ""); });
    download(base + ".txt", "text/plain", lines.join("\n"));
  }
  function plain(c) {
    return { title: convTitle(c), created: c.created, updated: c.updated, messages: c.messages.map(function (m) { return { role: m.role, time: m.time, text: m.text, topic: m.topic || undefined }; }) };
  }
  function openRename() {
    var c = active(); if (!c) { return; }
    $("renameInput").value = convTitle(c); $("dlgRename").showModal(); $("renameInput").select();
  }

  /* ---------------------------------------------------------------- chrome */
  function setTab(name) {
    app.tab = name;
    document.querySelectorAll(".tab").forEach(function (b) {
      var on = b.getAttribute("data-tab") === name; b.setAttribute("aria-selected", String(on)); b.tabIndex = on ? 0 : -1;
    });
    $("panelChats").hidden = name !== "chats"; $("panelServices").hidden = name !== "services";
  }
  function updateThemeButton() {
    var dark = currentTheme() === "dark";
    $("themeIcon").setAttribute("href", ICONS + "#" + (dark ? "sun" : "moon"));
    $("themeBtn").setAttribute("aria-label", dark ? t("themeLight") : t("themeDark")); $("themeBtn").title = dark ? t("themeLight") : t("themeDark");
  }
  function currentTheme() {
    return document.documentElement.getAttribute("data-theme") || (window.matchMedia && matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
  }
  function toggleTheme() {
    var next = currentTheme() === "dark" ? "light" : "dark";
    document.documentElement.setAttribute("data-theme", next); pref(THEME_KEY, next); updateThemeButton();
  }
  function updateCollapseButton() {
    var collapsed = document.documentElement.getAttribute("data-sidebar") === "collapsed", b = $("collapseBtn");
    b.setAttribute("aria-expanded", String(!collapsed)); b.setAttribute("aria-label", collapsed ? t("expand") : t("collapse"));
  }
  function toggleCollapse() {
    var root = document.documentElement, collapsed = root.getAttribute("data-sidebar") === "collapsed";
    if (collapsed) { root.removeAttribute("data-sidebar"); pref(SIDE_KEY, "open"); } else { root.setAttribute("data-sidebar", "collapsed"); pref(SIDE_KEY, "collapsed"); }
    updateCollapseButton();
  }
  var lastFocus = null;
  function openMenu() {
    lastFocus = document.activeElement; $("sidebar").classList.add("open"); $("scrim").classList.add("show"); $("menuBtn").setAttribute("aria-expanded", "true");
    $("newChatBtn").focus();
  }
  function closeMenu() {
    if (!$("sidebar").classList.contains("open")) { return; }
    $("sidebar").classList.remove("open"); $("scrim").classList.remove("show"); $("menuBtn").setAttribute("aria-expanded", "false");
    if (lastFocus && lastFocus.focus) { lastFocus.focus(); }
  }

  function loadConfig() {
    $("loadError").hidden = true;
    return fetch("/api/config", { credentials: "same-origin" })
      .then(function (res) { if (!res.ok) { throw new Error("config"); } return res.json(); })
      .then(function (cfg) { app.config = cfg; renderServices(); })
      .catch(function () {
        $("serviceGrid").textContent = ""; $("loadError").hidden = false;
      });
  }

  /* ---------------------------------------------------------------- start */
  $("form").addEventListener("submit", function (e) { e.preventDefault(); ask($("message").value); });
  $("message").addEventListener("input", function () { autoGrow(); updateSend(); });
  $("message").addEventListener("keydown", function (e) { if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); ask($("message").value); } });
  $("retryBtn").addEventListener("click", function () { var f = lastFailed(); hideBanner(); if (f) { retryFailed(f.c.id, f.m.id); } });
  $("reloadBtn").addEventListener("click", loadConfig);
  $("newChatBtn").addEventListener("click", newChat);
  $("convSearch").addEventListener("input", function (e) { app.search = e.target.value; renderSidebar(); });
  $("themeBtn").addEventListener("click", toggleTheme);
  $("collapseBtn").addEventListener("click", toggleCollapse);
  $("menuBtn").addEventListener("click", openMenu);
  $("closeMenuBtn").addEventListener("click", closeMenu);
  $("scrim").addEventListener("click", closeMenu);
  $("aboutBtn").addEventListener("click", function () { $("dlgAbout").showModal(); });
  $("renameBtn").addEventListener("click", openRename);
  $("deleteBtn").addEventListener("click", function () { var c = active(); if (c) { askDelete(c.id); } });
  $("exportBtn").addEventListener("click", function () {
    var m = $("exportMenu"); m.hidden = !m.hidden; $("exportBtn").setAttribute("aria-expanded", String(!m.hidden));
    if (!m.hidden) { m.querySelector("button").focus(); }
  });
  $("exportMenu").addEventListener("click", function (e) { var b = e.target.closest("[data-export]"); if (b) { exportConv(b.getAttribute("data-export")); $("exportMenu").hidden = true; $("exportBtn").setAttribute("aria-expanded", "false"); } });
  document.addEventListener("click", function (e) { if (!e.target.closest(".top-actions")) { $("exportMenu").hidden = true; } });
  $("renameForm").addEventListener("submit", function () {
    var c = active(), v = $("renameInput").value.trim().slice(0, 60);
    if (c && v) { c.title = v; c.auto = false; save(); renderAll(); toast(t("renamed")); }
  });
  $("deleteForm").addEventListener("submit", doDelete);
  document.querySelectorAll("dialog [data-close]").forEach(function (b) { b.addEventListener("click", function () { b.closest("dialog").close(); }); });
  document.querySelectorAll("dialog").forEach(function (d) { d.addEventListener("click", function (e) { if (e.target === d) { d.close(); } }); });
  document.querySelectorAll(".tab").forEach(function (b) {
    b.addEventListener("click", function () { setTab(b.getAttribute("data-tab")); });
    b.addEventListener("keydown", function (e) {
      if (e.key === "ArrowRight" || e.key === "ArrowLeft") { var n = b.getAttribute("data-tab") === "chats" ? "services" : "chats"; setTab(n); $(n === "chats" ? "tabChats" : "tabServices").focus(); }
    });
  });
  document.querySelectorAll(".seg-btn").forEach(function (b) {
    b.addEventListener("click", function () { app.lang = b.getAttribute("data-lang"); pref(LANG_KEY, app.lang); applyLang(); });
  });
  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape") { closeMenu(); $("exportMenu").hidden = true; }
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") { e.preventDefault(); if (matchMedia("(max-width: 860px)").matches) { openMenu(); } setTab("chats"); $("convSearch").focus(); }
  });

  var savedLang = pref(LANG_KEY);
  app.lang = savedLang === "tr" || savedLang === "en" ? savedLang : ((navigator.language || "tr").toLowerCase().indexOf("tr") === 0 ? "tr" : "en");
  app.data = loadData();
  if (!byId(app.data.activeId)) { app.data.activeId = app.data.conversations.length ? app.data.conversations[0].id : null; }
  setTab("chats"); applyLang(); loadConfig();
  var preset = new URLSearchParams(location.search).get("q");
  if (preset) { history.replaceState(null, "", location.pathname); setTimeout(function () { ask(preset.slice(0, 500)); }, 150); }
})();
