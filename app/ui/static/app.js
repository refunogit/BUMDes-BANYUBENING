(function () {
  "use strict";

  function setText(id, value) {
    const element = document.getElementById(id);
    if (element) element.textContent = value;
  }

  function render(status) {
    setText("environment", status.environment || "tidak diketahui");
    setText("supabase-url", status.supabase_url || "belum diisi");
    setText("configured", status.configured ? "Siap dihubungkan" : "Perlu .env.local");
    const dot = document.getElementById("status-dot");
    if (dot) dot.dataset.ready = String(Boolean(status.configured));
  }

  window.addEventListener("pywebviewready", function () {
    window.pywebview.api.get_status().then(render).catch(function () {
      setText("configured", "Status aplikasi tidak dapat dibaca");
    });
  });
}());
