(function () {
  var KEY = "captotest-docs-theme";
  var LEGACY_KEY = "testtrace-docs-theme";
  var root = document.documentElement;
  var es = location.pathname.indexOf("/en/") === -1;
  var labels = es ? { auto: "Tema: automático", light: "Tema: claro", dark: "Tema: oscuro" }
                  : { auto: "Theme: system", light: "Theme: light", dark: "Theme: dark" };
  var media = window.matchMedia ? window.matchMedia("(prefers-color-scheme: dark)") : null;
  function stored() {
    try { return localStorage.getItem(KEY) || localStorage.getItem(LEGACY_KEY); }
    catch (e) { console.warn("Could not load the saved documentation theme.", e); return null; }
  }
  function initial() {
    var s = stored();
    return s === "dark" || s === "light" || s === "auto" ? s : "auto";
  }
  var preference = initial();
  function apply() {
    var theme = preference === "auto" ? (media && media.matches ? "dark" : "light") : preference;
    root.setAttribute("data-theme", theme);
    root.setAttribute("data-bs-theme", theme);
    var b = document.getElementById("tt-toggle");
    if (b) { b.textContent = labels[preference]; }
  }
  apply();
  if (media && media.addEventListener) { media.addEventListener("change", apply); }
  document.addEventListener("DOMContentLoaded", function () {
    var b = document.createElement("button");
    b.id = "tt-toggle";
    b.type = "button";
    b.addEventListener("click", function () {
      preference = preference === "auto" ? "light" : preference === "light" ? "dark" : "auto";
      try { localStorage.setItem(KEY, preference); }
      catch (e) { console.warn("Could not save the documentation theme.", e); }
      apply();
    });
    var navbar = document.querySelector(".navbar > .container");
    if (navbar) { navbar.insertBefore(b, navbar.querySelector(".navbar-toggler")); }
    else { document.body.prepend(b); }
    apply();
  });
})();
