/* Fictional campus map: interactive SVG, search, category filter. Text nodes only; no data leaves the browser. */
(function () {
  "use strict";
  var NS = "http://www.w3.org/2000/svg";
  var lang = document.documentElement.lang === "en" ? "en" : "tr";
  var UI = {
    tr: { all: "Tümü", ask: "Sohbette sor", hours: "Saatler", where: "Konum", inside: "İçinde", none: "Eşleşen yer yok.", pick: "Haritadan bir yer seçin.", cats: { academic: "Akademik", library: "Kütüphane", dining: "Yemek", health: "Sağlık", sports: "Spor", transport: "Ulaşım", services: "Hizmetler" } },
    en: { all: "All", ask: "Ask in chat", hours: "Hours", where: "Location", inside: "Inside", none: "No matching place.", pick: "Select a place on the map.", cats: { academic: "Academic", library: "Library", dining: "Dining", health: "Health", sports: "Sports", transport: "Transport", services: "Services" } }
  }[lang];
  // All places and times are fictional demo data; they match the demo knowledge base.
  var PLACES = [
    { id: "a", cat: "academic", r: [70, 80, 190, 120], n: { tr: "A Blok", en: "A Block" }, d: { tr: "Öğrenci İşleri, mühendislik, kitabevi", en: "Student Affairs, engineering, bookstore" },
      in: { tr: ["Öğrenci İşleri (1. kat)", "Mühendislik fakültesi", "Kitabevi (zemin kat)", "Güvenlik masası ve kayıp eşya (girişte)", "Servis durağı (önünde)", "Bisiklet park alanı"], en: ["Student Affairs (1st floor)", "Engineering faculty", "Bookstore (ground floor)", "Security desk and lost and found (entrance)", "Shuttle stop (in front)", "Bicycle parking"] },
      hours: { tr: "Öğrenci İşleri: hafta içi", en: "Student Affairs: weekdays" }, q: { tr: "öğrenci işleri nerede", en: "where is student affairs" } },
    { id: "b", cat: "dining", r: [310, 80, 170, 120], n: { tr: "B Blok", en: "B Block" }, d: { tr: "Yemekhane, kafe, bilgisayar laboratuvarı", en: "Cafeteria, café, computer lab" },
      in: { tr: ["Yemekhane", "B Blok kafe", "Bilgisayar laboratuvarı (zemin kat)", "ATM'ler (girişte)", "Yazıcılar (2. kat)"], en: ["Cafeteria", "B Block café", "Computer lab (ground floor)", "ATMs (entrance)", "Printers (2nd floor)"] },
      hours: { tr: "Kafe 08:00–20:00", en: "Café 08:00–20:00" }, q: { tr: "yemekhane saatleri", en: "cafeteria hours" } },
    { id: "c", cat: "library", r: [530, 80, 180, 120], n: { tr: "C Blok", en: "C Block" }, d: { tr: "Kütüphane ve bilgi işlem desteği", en: "Library and IT support" },
      in: { tr: ["Kütüphane", "Bilgi işlem destek (zemin kat)"], en: ["Library", "IT support (ground floor)"] },
      hours: { tr: "Kütüphane: hafta içi 08:00–23:00, hafta sonu 10:00–20:00", en: "Library: weekdays 08:00–23:00, weekends 10:00–20:00" }, q: { tr: "kütüphane kaçta açılıyor", en: "when does the library open" } },
    { id: "d", cat: "health", r: [530, 270, 130, 100], n: { tr: "D Blok", en: "D Block" }, d: { tr: "Sağlık merkezi", en: "Health centre" },
      in: { tr: ["Sağlık merkezi (zemin kat)"], en: ["Health centre (ground floor)"] },
      hours: { tr: "Hafta içi 08:30–17:30", en: "Weekdays 08:30–17:30" }, q: { tr: "sağlık merkezi nerede", en: "where is the health centre" } },
    { id: "sports", cat: "sports", r: [70, 290, 210, 120], n: { tr: "Spor merkezi", en: "Sports centre" }, d: { tr: "Spor salonları ve tesisler", en: "Sports halls and facilities" },
      in: { tr: ["Spor salonları"], en: ["Sports halls"] },
      hours: { tr: "Hafta içi 07:00–22:00, hafta sonu 09:00–18:00", en: "Weekdays 07:00–22:00, weekends 09:00–18:00" }, q: { tr: "spor salonu saatleri", en: "sports centre hours" } },
    { id: "parking", cat: "transport", r: [320, 290, 150, 110], n: { tr: "Öğrenci otoparkı (E)", en: "Student parking (E)" }, d: { tr: "Öğrenci araç park alanı", en: "Student car parking" },
      in: { tr: ["Öğrenci otoparkı"], en: ["Student car park"] }, hours: { tr: "", en: "" }, q: { tr: "otopark nerede", en: "where is the parking" } },
    { id: "shuttle", cat: "transport", c: [165, 235], n: { tr: "Servis durağı", en: "Shuttle stop" }, d: { tr: "Metro istasyonuna ring servisi", en: "Shuttle to the metro station" },
      in: { tr: ["A Blok önünde"], en: ["In front of A Block"] }, hours: { tr: "Hafta içi 07:30–21:00, 15 dakikada bir", en: "Weekdays 07:30–21:00, every 15 minutes" }, q: { tr: "servis saatleri", en: "shuttle schedule" } },
    { id: "metro", cat: "transport", c: [740, 430], n: { tr: "Metro istasyonu", en: "Metro station" }, d: { tr: "Kampüs dışı, servisle bağlantılı", en: "Off campus, linked by the shuttle" },
      in: { tr: ["Servis hattının diğer ucu"], en: ["Other end of the shuttle line"] }, hours: { tr: "", en: "" }, q: { tr: "şehir merkezine nasıl giderim", en: "how do I get to the city centre" } }
  ];
  var cat = "all", term = "", sel = null;
  function $(id) { return document.getElementById(id); }
  function norm(s) { return s.toLocaleLowerCase(lang).replace(/İ/g, "i"); }
  function mk(tag, cls, txt) { var e = document.createElement(tag); if (cls) { e.className = cls; } if (txt) { e.textContent = txt; } return e; }
  function hay(p) { return norm([p.n[lang], p.d[lang], UI.cats[p.cat]].concat(p.in[lang]).join(" ")); }
  function visible(p) { return (cat === "all" || p.cat === cat) && (!term || hay(p).indexOf(term) !== -1); }

  var svg = $("mapSvg");
  var shapes = {};
  PLACES.forEach(function (p) {
    var g = document.createElementNS(NS, "g"); g.setAttribute("class", "place cat-" + p.cat); g.setAttribute("tabindex", "0"); g.setAttribute("role", "button");
    g.setAttribute("aria-label", p.n[lang] + ": " + p.d[lang]);
    var s, lx, ly;
    if (p.r) { s = document.createElementNS(NS, "rect"); ["x", "y", "width", "height"].forEach(function (k, i) { s.setAttribute(k, p.r[i]); }); s.setAttribute("rx", 10); lx = p.r[0] + p.r[2] / 2; ly = p.r[1] + p.r[3] / 2; }
    else { s = document.createElementNS(NS, "circle"); s.setAttribute("cx", p.c[0]); s.setAttribute("cy", p.c[1]); s.setAttribute("r", 14); lx = p.c[0]; ly = p.c[1] + 32; }
    var tx = document.createElementNS(NS, "text"); tx.setAttribute("x", lx); tx.setAttribute("y", ly); tx.setAttribute("text-anchor", "middle"); tx.setAttribute("dominant-baseline", "middle"); tx.textContent = p.n[lang];
    g.appendChild(s); g.appendChild(tx); svg.appendChild(g); shapes[p.id] = g;
    g.addEventListener("click", function () { select(p.id); });
    g.addEventListener("keydown", function (e) { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); select(p.id); } });
  });

  function renderList() {
    var ul = $("placeList"); ul.textContent = ""; var n = 0;
    PLACES.forEach(function (p) {
      var show = visible(p); shapes[p.id].classList.toggle("dim", !show); shapes[p.id].classList.toggle("sel", sel === p.id);
      if (!show) { return; } n++;
      var li = mk("li"); var b = mk("button", "place-btn" + (sel === p.id ? " on" : "")); b.type = "button"; b.setAttribute("data-id", p.id);
      b.appendChild(mk("b", "", p.n[lang])); b.appendChild(mk("span", "", p.d[lang])); b.addEventListener("click", function () { select(p.id); }); li.appendChild(b); ul.appendChild(li);
    });
    $("noMatch").hidden = n !== 0;
  }
  function select(id) {
    sel = id; var p = PLACES.filter(function (x) { return x.id === id; })[0]; var box = $("info"); box.textContent = "";
    if (p) {
      box.appendChild(mk("h2", "", p.n[lang])); box.appendChild(mk("p", "muted", UI.cats[p.cat] + " · " + p.d[lang]));
      box.appendChild(mk("h3", "", UI.inside)); var ul = mk("ul"); p.in[lang].forEach(function (x) { ul.appendChild(mk("li", "", x)); }); box.appendChild(ul);
      if (p.hours[lang]) { box.appendChild(mk("h3", "", UI.hours)); box.appendChild(mk("p", "", p.hours[lang])); }
      var a = mk("a", "btn primary", UI.ask); a.href = "/?q=" + encodeURIComponent(p.q[lang]); box.appendChild(a);
    } else { box.appendChild(mk("p", "muted", UI.pick)); }
    renderList();
  }
  var chips = $("catChips");
  ["all", "academic", "library", "dining", "health", "sports", "transport"].forEach(function (c) {
    var b = mk("button", "chip" + (c === "all" ? " on" : ""), c === "all" ? UI.all : UI.cats[c]); b.type = "button"; b.setAttribute("data-cat", c); b.setAttribute("aria-pressed", c === "all" ? "true" : "false");
    b.addEventListener("click", function () { cat = c; chips.querySelectorAll(".chip").forEach(function (x) { var on = x === b; x.classList.toggle("on", on); x.setAttribute("aria-pressed", on ? "true" : "false"); }); renderList(); });
    chips.appendChild(b);
  });
  $("mapSearch").addEventListener("input", function (e) { term = norm(e.target.value.trim().slice(0, 40)); renderList(); });
  var want = new URLSearchParams(location.search).get("place");
  select(PLACES.some(function (p) { return p.id === want; }) ? want : null);
})();
