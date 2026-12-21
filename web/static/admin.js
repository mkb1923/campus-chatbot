(function () {
  "use strict";
  // Confirmation prompts for destructive buttons.
  document.addEventListener("click", function (e) {
    var b = e.target.closest("[data-confirm]");
    if (b && !window.confirm(b.getAttribute("data-confirm"))) { e.preventDefault(); }
  });

  // Mobile navigation toggle.
  var navBtn = document.getElementById("navToggle");
  if (navBtn) {
    navBtn.addEventListener("click", function () {
      var open = document.body.classList.toggle("nav-open");
      navBtn.setAttribute("aria-expanded", open ? "true" : "false");
    });
  }

  // Add a follow-up block to the intent form.
  var add = document.getElementById("addFollowup");
  if (add) {
    add.addEventListener("click", function () {
      var holder = document.getElementById("followups"), count = document.getElementById("fuCount");
      var n = holder.querySelectorAll(".followup").length;
      if (n >= 20) { return; }
      var tpl = document.getElementById("fuTemplate").content.cloneNode(true);
      tpl.querySelectorAll("[name]").forEach(function (f) { f.name = f.name.replace("fu-999-", "fu-" + n + "-"); });
      tpl.querySelector("legend").textContent = "Follow-up " + (n + 1);
      holder.appendChild(tpl); count.value = String(n + 1);
      holder.lastElementChild.querySelector("input").focus();
    });
  }

  // Charts from the JSON block (data comes from the server, rendered with DOM APIs only).
  var data = document.getElementById("chartData");
  if (!data) { return; }
  var d = JSON.parse(data.textContent), SVG = "http://www.w3.org/2000/svg";
  function node(tag, attrs, text) { var n = document.createElementNS(SVG, tag); for (var k in attrs) { n.setAttribute(k, attrs[k]); } if (text !== undefined) { n.textContent = text; } return n; }
  function row(parent, label, value, max, suffix) {
    var r = document.createElement("div"); r.className = "hbar";
    var a = document.createElement("span"); a.textContent = label; a.title = label;
    var t = document.createElement("span"); t.className = "track"; var f = document.createElement("span"); f.className = "fill"; f.style.display = "block"; f.style.width = (max ? Math.round(value / max * 100) : 0) + "%"; t.appendChild(f);
    var v = document.createElement("span"); v.textContent = value + (suffix || "");
    r.appendChild(a); r.appendChild(t); r.appendChild(v); parent.appendChild(r);
  }
  var daily = document.getElementById("chartDaily"), W = 640, H = 200, P = 28;
  var max = Math.max.apply(null, d.daily.map(function (x) { return x.count; }).concat([1]));
  var svg = node("svg", { viewBox: "0 0 " + W + " " + H, role: "presentation" });
  var bw = (W - P * 2) / d.daily.length;
  svg.appendChild(node("text", { x: 2, y: 12 }, String(max)));
  svg.appendChild(node("line", { x1: P, y1: H - P, x2: W - P, y2: H - P, stroke: "currentColor", "stroke-opacity": ".25" }));
  d.daily.forEach(function (x, i) {
    var h = Math.round((H - P * 2) * x.count / max);
    var rect = node("rect", { "class": "bar", x: P + i * bw + bw * 0.15, y: H - P - h, width: Math.max(2, bw * 0.7), height: h, rx: 2 });
    rect.appendChild(node("title", {}, x.day + ": " + x.count));
    svg.appendChild(rect);
    if (d.daily.length <= 14 || i % Math.ceil(d.daily.length / 10) === 0) { svg.appendChild(node("text", { x: P + i * bw + bw / 2, y: H - 10, "text-anchor": "middle" }, x.day.slice(5))); }
  });
  daily.appendChild(svg);
  var tmax = Math.max.apply(null, d.topics.map(function (x) { return x.count; }).concat([1]));
  d.topics.forEach(function (x) { row(document.getElementById("chartTopics"), x.title || x.tag, x.count, tmax); });
  if (!d.topics.length) { document.getElementById("chartTopics").textContent = "No matched topics yet."; }
  var total = d.languages.reduce(function (s, x) { return s + x.count; }, 0);
  var names = { tr: "Türkçe", en: "English" };
  d.languages.forEach(function (x) { row(document.getElementById("chartLang"), names[x.lang] || x.lang, x.count, total, " (" + Math.round(x.count / total * 100) + "%)"); });
})();
