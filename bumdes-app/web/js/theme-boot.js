/* theme-boot.js — diterapkan sebelum paint pertama agar mode gelap tidak berkedip.
   Dimuat sebagai berkas terpisah (bukan inline) supaya CSP tetap ketat tanpa 'unsafe-inline'. */
(function () {
  "use strict";
  try {
    var t = localStorage.getItem("bumdes.theme");
    if (t === "dark" || (!t && window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches)) {
      document.documentElement.classList.add("dark");
    } else {
      document.documentElement.classList.remove("dark");
    }
  } catch (e) { /* localStorage diblokir: biarkan tema terang */ }
})();
