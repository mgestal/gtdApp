// Atajos globales de teclado. URLs en window.GTD_CONFIG.urls (base.html).
// Una página puede capturar sus atajos antes con un listener en window en fase de captura.
(function () {
  const URLS = (window.GTD_CONFIG || {}).urls || {};
  const ROUTES = {
    p: "projects", n: "next_actions", c: "folders", f: "filters", i: "home", e: "inbox_process",
    t: "tags", h: "today", x: "proximo", w: "week", k: "kanban",
  };

  document.addEventListener("keydown", function (e) {
    const tag = e.target.tagName.toLowerCase();
    if (tag === "input" || tag === "textarea" || e.target.isContentEditable) return;
    // Ignorar atajos con modificadores (Ctrl, Meta, Alt) para no interferir con copiar/pegar etc.
    if (e.ctrlKey || e.metaKey || e.altKey) return;

    const key = e.key.toLowerCase();
    if (key === "+") {
      const dlg = document.getElementById("addTaskModal");
      if (dlg && dlg.showModal) {
        dlg.showModal();
        e.preventDefault();
      }
      return;
    }
    if (key === "q") {
      const si = document.querySelector(".sidebar-search-input");
      if (si) { si.focus(); si.select(); }
      return;
    }
    if (ROUTES[key] && URLS[ROUTES[key]]) window.location.href = URLS[ROUTES[key]];
  });
})();
