(function () {
  var KEY = "testtrace-docs-theme";
  var root = document.documentElement;
  var es = (document.documentElement.lang || "").slice(0, 2) !== "en" &&
           location.pathname.indexOf("/en/") === -1;
  var labels = es ? { dark: "Modo oscuro", light: "Modo claro" } : { dark: "Dark mode", light: "Light mode" };
  function stored() { try { return localStorage.getItem(KEY); } catch (e) { return null; } }
  function initial() {
    var s = stored();
    if (s === "dark" || s === "light") { return s; }
    return window.matchMedia && matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
  }
  function apply(theme) {
    root.setAttribute("data-theme", theme);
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
      try { localStorage.setItem(KEY, next); } catch (e) {}
      apply(next);
    });
    document.body.appendChild(b);
    apply(root.getAttribute("data-theme"));
  });
})();
