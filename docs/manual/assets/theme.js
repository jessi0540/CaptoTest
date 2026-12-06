(function () {
  var KEY = "captotest-docs-theme";
  var LEGACY_KEY = "testtrace-docs-theme";
  var root = document.documentElement;
  var es = location.pathname.indexOf("/en/") === -1;
  var labels = es ? { dark: "Modo oscuro", light: "Modo claro" } : { dark: "Dark mode", light: "Light mode" };
  function stored() {
    try { return localStorage.getItem(KEY) || localStorage.getItem(LEGACY_KEY); }
    catch (e) { console.warn("Could not load the saved documentation theme.", e); return null; }
  }
  function initial() {
    var s = stored();
    if (s === "dark" || s === "light") { return s; }
    return window.matchMedia && matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
  }
  function apply(theme) {
    root.setAttribute("data-theme", theme);
    root.setAttribute("data-bs-theme", theme);
    var b = document.getElementById("tt-toggle");
    if (b) { b.textContent = theme === "dark" ? labels.light : labels.dark; }
  }
  apply(initial());
  document.addEventListener("DOMContentLoaded", function () {
    var b = document.createElement("button");
    b.id = "tt-toggle";
    b.type = "button";
    b.addEventListener("click", function () {
      var next = root.getAttribute("data-theme") === "dark" ? "light" : "dark";
      try { localStorage.setItem(KEY, next); }
      catch (e) { console.warn("Could not save the documentation theme.", e); }
      apply(next);
    });
    var navbar = document.querySelector(".navbar > .container");
    if (navbar) { navbar.insertBefore(b, navbar.querySelector(".navbar-toggler")); }
    else { document.body.prepend(b); }
    apply(root.getAttribute("data-theme"));
  });
})();
