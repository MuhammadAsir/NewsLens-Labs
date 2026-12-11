// Left drawer (DESIGN.md §5): desktop collapse state in localStorage, Esc closes the phone drawer.
(function () {
  var toggle = document.getElementById("app-drawer");
  if (!toggle) return;
  var desktop = window.matchMedia("(min-width: 1024px)"); // Tailwind "lg"
  var buttons = document.querySelectorAll("[data-drawer-button]");
  function saved() {
    try { return localStorage.getItem("newslens-drawer"); } catch (e) { return null; } // blocked: open
  }
  function show() { buttons.forEach(function (b) { b.setAttribute("aria-expanded", String(toggle.checked)); }); }
  function apply() { toggle.checked = desktop.matches && saved() !== "collapsed"; show(); } // phone starts closed
  apply();
  desktop.addEventListener("change", apply);
  toggle.addEventListener("change", function () {
    show();
    if (!desktop.matches) return;
    try { localStorage.setItem("newslens-drawer", toggle.checked ? "open" : "collapsed"); } catch (e) {}
  });
  buttons.forEach(function (b) { // the buttons are <label>s, so make Enter and Space work like a click
    b.addEventListener("keydown", function (e) {
      if (e.key === "Enter" || e.key === " ") { e.preventDefault(); b.click(); }
    });
  });
  document.addEventListener("keydown", function (e) {
    if (e.key !== "Escape" || desktop.matches || !toggle.checked) return;
    toggle.checked = false;
    show();
    document.querySelector(".drawer-button").focus();
  });
})();
