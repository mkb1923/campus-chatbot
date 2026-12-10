/* Runs before the page is painted: applies the saved colour theme, or the system one (no flash). */
(function () {
  var root = document.documentElement, saved = null;
  try {
    saved = localStorage.getItem("campusbot.theme");
    if (localStorage.getItem("campusbot.sidebar") === "collapsed") { root.setAttribute("data-sidebar", "collapsed"); }
  } catch (e) { /* storage unavailable: follow the system theme */ }
  if (saved === "light" || saved === "dark") { root.setAttribute("data-theme", saved); return; }
  if (!window.matchMedia) { return; }
  var query = matchMedia("(prefers-color-scheme: dark)");
  function follow() { root.setAttribute("data-theme", query.matches ? "dark" : "light"); }
  follow();
  if (query.addEventListener) { query.addEventListener("change", function () { try { if (localStorage.getItem("campusbot.theme")) { return; } } catch (e) { /* ignore */ } follow(); }); }
})();
