/* vendor.js — dependensi offline minimal (vanilla JS) */
(function () {
  "use strict";
  if (window.__vendorLoaded) return;
  window.__vendorLoaded = true;

  // ---------- tiny DOM helpers ----------
  const $ = (sel, root) => (root || document).querySelector(sel);
  const $$ = (sel, root) => Array.from((root || document).querySelectorAll(sel));
  function el(tag, attrs, children) {
    const node = document.createElement(tag);
    if (attrs) for (const k in attrs) {
      if (k === "class") node.className = attrs[k];
      else if (k === "html") node.innerHTML = attrs[k];
      else if (k === "text") node.textContent = attrs[k];
      else if (k.startsWith("on") && typeof attrs[k] === "function") node.addEventListener(k.slice(2), attrs[k]);
      else if (attrs[k] != null) node.setAttribute(k, attrs[k]);
    }
    (children || []).forEach(c => node.append(c));
    return node;
  }
  window.$ = $; window.$$ = $$; window.el = el;

  // ---------- number & date formatting (id-ID) ----------
  const NF = new Intl.NumberFormat("id-ID");
  const fmt = {
    num(v) { return NF.format(Math.round(Number(v) || 0)); },
    rp(v) { const n = Math.round(Number(v) || 0); return (n < 0 ? "-Rp " : "Rp ") + NF.format(Math.abs(n)); },
    rpShort(v) {
      const n = Math.abs(Number(v) || 0); const sign = Number(v) < 0 ? "-" : "";
      if (n >= 1e9) return sign + "Rp " + (n / 1e9).toFixed(1).replace(".", ",") + " M";
      if (n >= 1e6) return sign + "Rp " + (n / 1e6).toFixed(1).replace(".", ",") + " jt";
      if (n >= 1e3) return sign + "Rp " + (n / 1e3).toFixed(0) + " rb";
      return sign + "Rp " + NF.format(n);
    },
    int(v) { return String(Math.round(Number(v) || 0)); },
    parse(v) { if (typeof v === "number") return v; const s = String(v || "").replace(/[^\d-]/g, ""); return Number(s || 0); },
    qty(v) { const n = Number(v) || 0; return Number.isInteger(n) ? String(n) : n.toFixed(2).replace(".", ","); },
    date(s, opts) {
      if (!s) return "-";
      const d = new Date(String(s).replace(" ", "T"));
      if (isNaN(d)) return s;
      return d.toLocaleDateString("id-ID", opts || { day: "2-digit", month: "short", year: "numeric" });
    },
    dateShort(s) {
      if (!s) return "-";
      const d = new Date(String(s).replace(" ", "T"));
      if (isNaN(d)) return s;
      return d.toLocaleDateString("id-ID", { day: "2-digit", month: "2-digit", year: "numeric" });
    },
    time(s) {
      if (!s) return "-";
      const d = new Date(String(s).replace(" ", "T"));
      if (isNaN(d)) return "-";
      return d.toLocaleTimeString("id-ID", { hour: "2-digit", minute: "2-digit" });
    },
    dateTime(s) {
      if (!s) return "-";
      return fmt.time(s) + " · " + fmt.dateShort(s);
    },
    month(period) {
      if (!period) return "-";
      const [y, m] = period.split("-");
      const names = ["Januari","Februari","Maret","April","Mei","Juni","Juli","Agustus","September","Oktober","November","Desember"];
      return (names[Number(m) - 1] || m) + " " + y;
    },
    today() { const d = new Date(); return d.getFullYear() + "-" + String(d.getMonth()+1).padStart(2,"0") + "-" + String(d.getDate()).padStart(2,"0"); },
    monthNow() { const d = new Date(); return d.getFullYear() + "-" + String(d.getMonth()+1).padStart(2,"0"); },
    escape(s) { return String(s == null ? "" : s).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c])); },
  };
  window.fmt = fmt;

  // ---------- fetch helpers ----------
  async function post(method, params) {
    const appState = window.app || {};
    const store = window.store || {};
    const token = appState.token || store.token || localStorage.getItem("bumdes.token") || null;
    const body = JSON.stringify({ method, params: params || {}, token });
    let res;
    try {
      res = await fetch("/api", { method: "POST", headers: { "Content-Type": "application/json" }, body });
    } catch (netErr) {
      const err = new Error("Tidak dapat terhubung ke aplikasi. Pastikan aplikasi masih berjalan.");
      err.code = 0;
      throw err;
    }
    let data;
    try { data = await res.json(); } catch (e) { throw new Error("Respons server tidak valid"); }
    if (!res.ok || !data.ok) {
      const err = new Error((data && data.error) || "Terjadi kesalahan");
      err.code = res.status;
      throw err;
    }
    return data.data;
  }
  window.api = { post };

  // ---------- toast ----------
  function toast(message, type) {
    const root = document.getElementById("toast-root");
    if (!root) return;
    const tones = {
      success: { icon: "check-circle", cls: "border-brand-200 dark:border-brand-900" },
      error: { icon: "alert-circle", cls: "border-rose-200 dark:border-rose-900" },
      info: { icon: "info", cls: "border-sky-200 dark:border-sky-900" },
      warn: { icon: "alert-triangle", cls: "border-sun-200 dark:border-sun-900" },
    };
    const tone = tones[type || "success"] || tones.info;
    const node = document.createElement("div");
    node.setAttribute("role", type === "error" ? "alert" : "status");
    node.setAttribute("aria-live", type === "error" ? "assertive" : "polite");
    node.className = "toast " + tone.cls;
    node.innerHTML = `<span data-icon="${tone.icon}" class="w-4 h-4 shrink-0 mt-0.5 ${type === "error" ? "text-rose-500" : type === "warn" ? "text-sun-500" : type === "info" ? "text-sky-500" : "text-brand-500"}"></span>
      <span class="flex-1 leading-snug">${fmt.escape(message)}</span>
      <button class="text-ink-400 hover:text-ink-700 dark:hover:text-white" data-x aria-label="Tutup notifikasi"><span data-icon="x" class="w-3.5 h-3.5"></span></button>`;
    root.appendChild(node);
    window.icons && window.icons.hydrate(node);
    const close = () => { node.style.opacity = "0"; node.style.transform = "translateY(6px)"; setTimeout(() => node.remove(), 180); };
    node.querySelector("[data-x]").addEventListener("click", close);
    setTimeout(close, type === "error" ? 5200 : 3200);
  }
  window.toast = toast;

  // ---------- confirm ----------
  function confirmDialog(opts) {
    return new Promise(resolve => {
      const root = document.getElementById("modal-root");
      const wrap = document.createElement("div");
      wrap.className = "modal-backdrop";
      wrap.innerHTML = `
        <div class="modal max-w-[420px]">
          <div class="modal-bd pt-5">
            <div class="flex items-start gap-3">
              <div class="w-10 h-10 rounded-xl ${opts.danger ? "bg-rose-50 text-rose-600 dark:bg-rose-950/60 dark:text-rose-400" : "bg-sun-50 text-sun-600 dark:bg-sun-950/60 dark:text-sun-300"} flex items-center justify-center shrink-0">
                <span data-icon="${opts.danger ? 'alert-triangle' : 'help-circle'}" class="w-5 h-5"></span>
              </div>
              <div class="min-w-0">
                <h3 class="font-semibold text-[14px] text-ink-900 dark:text-white">${fmt.escape(opts.title || "Konfirmasi")}</h3>
                <p class="text-[12.5px] text-ink-500 dark:text-ink-400 mt-1 leading-relaxed">${fmt.escape(opts.message || "")}</p>
                ${opts.detail ? `<div class="mt-2 text-[12px] rounded-lg bg-ink-50 dark:bg-ink-800 px-3 py-2 text-ink-600 dark:text-ink-300">${opts.detail}</div>` : ""}
              </div>
            </div>
          </div>
          <div class="modal-ft">
            <button class="btn" data-cancel>${fmt.escape(opts.cancelText || "Batal")}</button>
            <button class="btn ${opts.danger ? "btn-danger" : "btn-primary"}" data-ok>${fmt.escape(opts.okText || "Ya, lanjutkan")}</button>
          </div>
        </div>`;
      root.appendChild(wrap);
      window.icons && window.icons.hydrate(wrap);
      const done = v => { wrap.remove(); resolve(v); };
      wrap.querySelector("[data-cancel]").onclick = () => done(false);
      wrap.querySelector("[data-ok]").onclick = () => done(true);
      wrap.addEventListener("mousedown", e => { if (e.target === wrap) done(false); });
      wrap.addEventListener("keydown", e => { if (e.key === "Escape") { e.stopPropagation(); done(false); } });
      setTimeout(() => wrap.querySelector("[data-ok]").focus(), 50);
    });
  }
  window.confirmDialog = confirmDialog;

  // ---------- modal helper ----------
  function modal(opts) {
    const root = document.getElementById("modal-root");
    const wrap = document.createElement("div");
    wrap.className = "modal-backdrop";
    wrap.innerHTML = `
      <div class="modal ${opts.size === "lg" ? "max-w-[880px]" : opts.size === "xl" ? "max-w-[1100px]" : opts.size === "sm" ? "max-w-[440px]" : "max-w-[640px]"}">
        <div class="modal-hd">
          <div class="flex items-center gap-2 min-w-0">
            ${opts.icon ? `<span data-icon="${opts.icon}" class="w-[18px] h-[18px] text-brand-600"></span>` : ""}
            <h3 class="font-semibold text-[14px] text-ink-900 dark:text-white truncate">${fmt.escape(opts.title || "")}</h3>
          </div>
          <button class="icon-btn !w-8 !h-8" data-close aria-label="Tutup dialog"><span data-icon="x" class="w-4 h-4"></span></button>
        </div>
        <div class="modal-bd">${opts.body || ""}</div>
        ${opts.footer !== false ? `<div class="modal-ft">${opts.footer || `<button class="btn" data-close>Batal</button><button class="btn btn-primary" data-submit>${fmt.escape(opts.okText || "Simpan")}</button>`}</div>` : ""}
      </div>`;
    root.appendChild(wrap);
    window.icons && window.icons.hydrate(wrap);
    const close = (v) => { wrap.remove(); opts.onClose && opts.onClose(v); };
    wrap.querySelectorAll("[data-close]").forEach(b => b.onclick = () => close(null));
    wrap.addEventListener("mousedown", e => { if (e.target === wrap && opts.dismissible !== false) close(null); });
    const submit = wrap.querySelector("[data-submit]");
    if (submit && opts.onSubmit) submit.onclick = async () => {
      if (submit.getAttribute("aria-busy") === "true") return;   // cegah klik ganda
      submit.setAttribute("aria-busy", "true");
      submit.disabled = true;
      try { await opts.onSubmit({ wrap, close }); }
      finally {
        submit.removeAttribute("aria-busy");
        submit.disabled = false;
      }
    };
    // Enter di dalam form = kirim; Escape = tutup (aksesibilitas keyboard)
    wrap.addEventListener("keydown", e => {
      if (e.key === "Escape" && opts.dismissible !== false) { e.stopPropagation(); close(null); }
      if (e.key === "Tab") {
        const focusables = wrap.querySelectorAll(
          'button:not([disabled]), [href], input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])');
        if (!focusables.length) return;
        const first = focusables[0], last = focusables[focusables.length - 1];
        if (e.shiftKey && document.activeElement === first) { last.focus(); e.preventDefault(); }
        else if (!e.shiftKey && document.activeElement === last) { first.focus(); e.preventDefault(); }
      }
    });
    if (opts.onMount) opts.onMount({ wrap, close });
    return { wrap, close };
  }
  window.modal = modal;

  // ---------- CSV / download helpers ----------
  function downloadBlob(content, filename, type) {
    const blob = new Blob([content], { type: type || "application/octet-stream" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url; a.download = filename; document.body.appendChild(a); a.click();
    setTimeout(() => { URL.revokeObjectURL(url); a.remove(); }, 400);
  }
  window.downloadBlob = downloadBlob;

  // ---------- debounce ----------
  function debounce(fn, wait) {
    let t; return function (...args) { clearTimeout(t); t = setTimeout(() => fn.apply(this, args), wait || 250); };
  }
  window.debounce = debounce;

  // ---------- storage ----------
  window.store = window.store || {};
  try {
    window.store.token = localStorage.getItem("bumdes.token") || null;
    window.store.theme = localStorage.getItem("bumdes.theme") || "light";
  } catch (e) {}
})();
