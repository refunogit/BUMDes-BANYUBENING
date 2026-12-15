/* app.js — kerangka aplikasi: state, router, topbar, sidebar, tema */
(function () {
  "use strict";

  const state = {
    token: localStorage.getItem("bumdes.token") || null,
    user: null,
    settings: {},
    boot: null,
    media: {},
    route: "",
    params: {},
    clockTimer: null,
    navOpen: {},
    sidebarOpen: false,
    cash: { kas_tunai: 0, kas_qris: 0, deposit_ppob: 0 },
    counts: {},
    notifications: { items: [], count: 0 },
  };
  window.app = window.app = state;
  window.bridgeMode = false;

  const NAV = [
    { id: "dashboard", icon: "dashboard", label: "Dashboard", route: "#/dashboard" },
    { id: "kasir", icon: "cart", label: "Kasir (POS)", route: "#/kasir", shortcut: "F12", badge: "sales" },
    {
      id: "master", icon: "box", label: "Produk & Master Data", group: true, children: [
        { id: "produk", label: "Daftar Produk & Jasa", route: "#/produk", icon: "package" },
        { id: "kategori", label: "Kategori & Unit Usaha", route: "#/kategori", icon: "layers" },
        { id: "pln", label: "Pelanggan Listrik PLN", route: "#/pln", icon: "zap" },
        { id: "pelanggan", label: "Pelanggan Bon / Pemdes", route: "#/pelanggan", icon: "users" },
      ],
    },
    {
      id: "transaksi", icon: "receipt", label: "Transaksi & Riwayat", group: true, children: [
        { id: "riwayat", label: "Riwayat Penjualan", route: "#/riwayat", icon: "history" },
        { id: "piutang", label: "Buku Piutang & Invoice", route: "#/piutang", icon: "file-text" },
        { id: "kas", label: "Kas & Operasional", route: "#/kas", icon: "wallet" },
      ],
    },
    {
      id: "laporan", icon: "chart", label: "Laporan & Akuntansi", group: true, children: [
        { id: "jurnal", label: "Jurnal & Buku Besar", route: "#/jurnal", icon: "book" },
        { id: "neraca-saldo", label: "Neraca Saldo", route: "#/neraca-saldo", icon: "scale" },
        { id: "laba-rugi", label: "Laba Rugi & Neraca", route: "#/laba-rugi", icon: "bar-chart" },
        { id: "ekuitas", label: "Ekuitas & Arus Kas", route: "#/ekuitas", icon: "trending-up" },
        { id: "pajak", label: "Pajak & Bagi Hasil Desa", route: "#/pajak", icon: "shield" },
        { id: "gaji", label: "Slip Gaji Pengurus", route: "#/gaji", icon: "briefcase" },
      ],
    },
    {
      id: "pengaturan", icon: "settings", label: "Pengaturan", group: true, children: [
        { id: "profil", label: "Profil & Logo BUMDes", route: "#/pengaturan/profil", icon: "store" },
        { id: "template", label: "Template Struk 58mm & Invoice", route: "#/pengaturan/template", icon: "file-text" },
        { id: "printer", label: "Printer Thermal & QRIS GoPay", route: "#/pengaturan/printer", icon: "printer" },
        { id: "akun", label: "Akun & Password", route: "#/pengaturan/akun", icon: "lock" },
        { id: "keamanan", label: "Database & Keamanan", route: "#/pengaturan/keamanan", icon: "shield" },
      ],
    },
  ];

  // =====================================================================
  // Utilities
  // =====================================================================
  const loadJSON = (k, d) => { try { return JSON.parse(localStorage.getItem(k)) || d; } catch (e) { return d; } };
  const saveJSON = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} };

  state.navOpen = loadJSON("bumdes.nav", { master: true, transaksi: true });

  /* ------------------------------------------------------------------
     Indikator koneksi. Aplikasi ini offline-first: server berjalan di
     komputer kasir, jadi "Online" hanya berarti ada koneksi ke server
     lokal. Tetap ditampilkan supaya operator tahu kondisinya.
     ------------------------------------------------------------------ */
  function renderConn() {
    const on = navigator.onLine;
    document.querySelectorAll("[data-conn-badge]").forEach(box => {
      const ico = box.querySelector("[data-conn-icon]");
      const txt = box.querySelector("[data-conn-text]");
      if (ico) ico.innerHTML = window.icons.svg(on ? "wifi" : "wifi-off", "w-3.5 h-3.5");
      if (txt) txt.textContent = on ? "Terhubung" : "Offline";
      box.classList.toggle("text-brand-700", on);
      box.classList.toggle("dark:text-brand-300", on);
      box.classList.toggle("text-ink-500", !on);
      box.classList.toggle("dark:text-ink-300", !on);
    });
  }
  window.addEventListener("online", renderConn);
  window.addEventListener("offline", renderConn);
  renderConn();

  function setTheme(theme) {
    const html = document.documentElement;
    html.classList.toggle("dark", theme === "dark");
    state.theme = theme;
    localStorage.setItem("bumdes.theme", theme);
    document.querySelectorAll("[data-theme-icon]").forEach(node => {
      node.innerHTML = window.icons.svg(theme === "dark" ? "sun" : "moon", "w-[18px] h-[18px]");
    });
    document.querySelectorAll("[data-toggle-theme]").forEach(btn => {
      const label = btn.querySelector("[data-theme-label]");
      if (label) label.textContent = theme === "dark" ? "Light Mode" : "Dark Mode";
    });
  }

  async function call(method, params) {
    if (window.store) window.store.token = state.token;
    let result;
    try {
      if (window.bridgeMode && window.pywebview && window.pywebview.api) {
        const res = await window.pywebview.api.call(method, JSON.stringify({ ...(params || {}), _token: state.token }));
        const data = JSON.parse(res);
        if (!data.ok) {
          const e = new Error(data.error || "Gagal");
          e.code = data.code || (data.error && /sesi|login/i.test(data.error) ? 401 : 0);
          throw e;
        }
        return data.data;
      }
      result = await window.api.post(method, params);
    } catch (err) {
      // Sesi habis/kedaluwarsa: alihkan ke layar login dengan sopan, sekali saja.
      if (err.code === 401 && method !== "login") {
        handleUnauthorized();
        const e = new Error("Sesi berakhir. Silakan login kembali.");
        e.code = 401;
        e.silent = true;      // halaman tidak perlu menampilkan error mentah
        throw e;
      }
      throw err;
    }
    return result;
  }

  // =====================================================================
  // Boot / auth
  // =====================================================================
  function showLogin() {
    document.getElementById("boot").classList.add("hidden");
    document.getElementById("app-shell").classList.add("hidden");
    document.getElementById("login-screen").classList.remove("hidden");
    setTimeout(() => document.getElementById("login-username").focus(), 80);
  }

  function bootError(msg) {
    const box = document.getElementById("boot-error");
    box.textContent = msg;
    box.classList.remove("hidden");
  }

  async function afterLogin(bootstrap, user) {
    state.user = user;
    state.boot = bootstrap;
    state.settings = (bootstrap && bootstrap.settings) || {};
    state.media = (bootstrap && bootstrap.media) || {};
    state.cash = (bootstrap && bootstrap.cash) || state.cash;
    state.counts = (bootstrap && bootstrap.counts) || {};
    state.notifications = (bootstrap && bootstrap.notifications) || state.notifications;
    localStorage.setItem("bumdes.user", JSON.stringify(user));
    document.getElementById("login-screen").classList.add("hidden");
    document.getElementById("boot").classList.add("hidden");
    document.getElementById("app-shell").classList.remove("hidden");
    applyBranding();
    renderNav();
    startClock();
    refreshHeader();
    const hash = location.hash || "#/dashboard";
    route(true);
    document.addEventListener("keydown", onShortcut);
  }

  function applyBranding() {
    const s = state.settings;
    document.querySelectorAll("[data-brand-name]").forEach(n => n.textContent = s.nama_bumdes || "BUMDes Banyu Bening");
    document.querySelectorAll("[data-brand-sub]").forEach(n => n.textContent = s.subjudul_bumdes || "Unit Usaha Terpadu - Desa Plipir");
    document.querySelectorAll("[data-user-name]").forEach(n => n.textContent = state.user ? state.user.name : "");
    document.querySelectorAll("[data-user-avatar]").forEach(n => n.textContent = (state.user ? state.user.name : "A").trim().charAt(0).toUpperCase());
    document.querySelectorAll("[data-op-hours]").forEach(n => n.textContent = `${s.jam_buka || "08:00"} – ${s.jam_tutup || "15:00"} ${s.zona_waktu || "WIB"}`);
    document.querySelectorAll("[data-printer-label]").forEach(n => n.textContent = `Printer: ${s.printer_name || "RongTa 58mm"}`);
    document.querySelectorAll("[data-qris-label]").forEach(n => n.textContent = `QRIS GoPay: ${s.qris_enabled ? "Aktif" : "Nonaktif"}`);
    document.querySelectorAll("[data-qris-dot]").forEach(n => n.className = "dot " + (s.qris_enabled ? "bg-brand-500" : "bg-ink-400"));
    document.querySelectorAll("[data-printer-dot]").forEach(n => n.className = "dot bg-brand-500");
    applyLogoSlots();
    document.title = `${s.nama_bumdes || "BUMDes"} — Kasir & Akuntansi`;
  }

  /** Isi setiap slot logo di shell dengan logo unggahan pengguna, atau placeholder ikon. */
  function applyLogoSlots() {
    const url = state.media && state.media.logo;
    const slots = document.querySelectorAll("[data-brand-logo-slot], [data-logo-slot]");
    slots.forEach(slot => {
      if (url) {
        if (slot.dataset.filled === url) return;
        // simpan HTML placeholder asli sekali agar bisa dipulihkan tanpa reload
        if (!slot.dataset.placeholder) slot.dataset.placeholder = slot.innerHTML;
        const size = slot.dataset.size || "w-10 h-10";
        const radius = slot.dataset.radius || "rounded-xl";
        slot.innerHTML = `<img src="${url}" alt="Logo BUMDes" class="${size} ${radius} object-contain" />`;
        slot.dataset.filled = url;
        slot.classList.add("bg-transparent");
        slot.classList.remove("bg-brand-ribbon", "bg-gradient-to-br", "from-brand-500",
                              "to-teal-700", "bg-white/10");
      } else if (slot.dataset.filled) {
        // logo dilepas: pulihkan placeholder ikon tanpa memuat ulang halaman
        slot.innerHTML = slot.dataset.placeholder || slot.innerHTML;
        slot.dataset.filled = "";
        slot.classList.remove("bg-transparent");
        slot.classList.add("bg-brand-ribbon");
        if (window.icons && window.icons.hydrate) window.icons.hydrate(slot);
      }
    });
  }
  window.applyLogoSlots = applyLogoSlots;

  function refreshHeader() {
    document.querySelectorAll("[data-cash-tunai]").forEach(n => n.textContent = fmt.rp(state.cash.kas_tunai || 0));
    const badge = document.querySelector("[data-notif-badge]");
    if (badge) {
      const count = (state.notifications && state.notifications.count) || 0;
      badge.textContent = count;
      badge.classList.toggle("hidden", !count);
    }
    updateOperationalBar();
  }

  function updateOperationalBar() {
    const s = state.settings;
    const now = new Date();
    const [oh, om] = (s.jam_buka || "08:00").split(":").map(Number);
    const [ch, cm] = (s.jam_tutup || "15:00").split(":").map(Number);
    const mins = now.getHours() * 60 + now.getMinutes();
    const start = oh * 60 + om, end = ch * 60 + cm;
    const open = mins >= start && mins <= end;
    document.querySelectorAll("[data-op-dot]").forEach(n => n.className = "dot " + (open ? "bg-brand-500 animate-pulse" : "bg-rose-500"));
    const bar = document.querySelector("[data-op-bar]");
    if (bar) {
      const total = Math.max(1, end - start);
      const pct = Math.min(100, Math.max(0, ((mins - start) / total) * 100));
      bar.style.width = pct + "%";
      bar.className = "h-full rounded-full transition-all " + (open ? "bg-brand-500" : "bg-rose-400");
    }
  }

  function startClock() {
    if (state.clockTimer) clearInterval(state.clockTimer);
    const tick = () => {
      const d = new Date();
      const pad = n => String(n).padStart(2, "0");
      const text = `${pad(d.getDate())}/${pad(d.getMonth() + 1)}/${d.getFullYear()} ${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`;
      document.querySelectorAll("[data-clock]").forEach(n => n.textContent = text);
    };
    tick();
    state.clockTimer = setInterval(tick, 1000);
    setInterval(updateOperationalBar, 60000);
  }

  // =====================================================================
  // Navigation
  // =====================================================================
  function renderNav() {
    const root = document.getElementById("main-nav");
    const current = state.route || location.hash || "#/dashboard";
    root.innerHTML = NAV.map(item => {
      if (item.group) {
        const open = !!state.navOpen[item.id];
        const activeChild = item.children.some(c => current.startsWith(c.route));
        return `
          <div data-group="${item.id}">
            <button class="nav-group-btn ${activeChild ? "text-brand-700 dark:text-brand-400" : ""}" data-group-toggle="${item.id}">
              <span class="flex items-center gap-2.5 min-w-0"><span data-icon="${item.icon}" class="nav-icon"></span><span class="truncate">${item.label}</span></span>
              <span data-icon="${open ? "chevron-up" : "chevron-down"}" class="w-3.5 h-3.5 opacity-60 transition-transform"></span>
            </button>
            <div class="nav-sub mt-1 mb-1.5 ${open ? "" : "hidden"}" data-group-body="${item.id}">
              ${item.children.map(c => `
                <button class="nav-subitem ${current.startsWith(c.route) ? "active" : ""}" data-nav="${c.route}">
                  <span data-icon="${c.icon || "chevron-right"}" class="w-3.5 h-3.5 opacity-70"></span><span class="truncate">${c.label}</span>
                </button>`).join("")}
            </div>
          </div>`;
      }
      return `
        <button class="nav-item ${current === item.route ? "active" : ""}" data-nav="${item.route}">
          <span data-icon="${item.icon}" class="nav-icon"></span>
          <span class="flex-1 text-left truncate">${item.label}</span>
          ${item.shortcut ? `<kbd class="text-[9px] font-semibold px-1.5 py-0.5 rounded border border-current opacity-60">${item.shortcut}</kbd>` : ""}
        </button>`;
    }).join("");
    window.icons.hydrate(root);

    root.querySelectorAll("[data-nav]").forEach(btn => btn.onclick = () => {
      go(btn.dataset.nav);
      closeSidebar();
    });
    root.querySelectorAll("[data-group-toggle]").forEach(btn => btn.onclick = () => {
      const id = btn.dataset.groupToggle;
      state.navOpen[id] = !state.navOpen[id];
      saveJSON("bumdes.nav", state.navOpen);
      const body = root.querySelector(`[data-group-body="${id}"]`);
      const icon = btn.querySelector("[data-icon] + span");
      body.classList.toggle("hidden", !state.navOpen[id]);
      const chev = btn.querySelector("span[data-icon]:last-child");
      if (chev) chev.innerHTML = window.icons.svg(state.navOpen[id] ? "chevron-up" : "chevron-down", "w-3.5 h-3.5 opacity-60");
    });
  }

  document.querySelectorAll("[data-sidebar-toggle]").forEach(btn => btn.onclick = () => {
    const sb = document.getElementById("sidebar");
    state.sidebarOpen = !state.sidebarOpen;
    if (state.sidebarOpen) {
      sb.classList.add("fixed", "inset-y-0", "left-0", "z-40", "shadow-pop", "!flex");
      if (!document.getElementById("sidebar-backdrop")) {
        const bd = document.createElement("div");
        bd.id = "sidebar-backdrop";
        bd.className = "fixed inset-0 bg-ink-950/40 z-30 lg:hidden";
        bd.onclick = closeSidebar;
        document.body.appendChild(bd);
      }
    } else closeSidebar();
  });
  function closeSidebar() {
    state.sidebarOpen = false;
    const sb = document.getElementById("sidebar");
    sb.classList.remove("fixed", "inset-y-0", "left-0", "z-40", "shadow-pop", "!flex");
    const bd = document.getElementById("sidebar-backdrop");
    if (bd) bd.remove();
  }
  window.closeSidebar = closeSidebar;

  function go(route) {
    if (location.hash === route) route_();
    else location.hash = route;
  }
  window.go = go;

  function parseHash() {
    const hash = location.hash || "#/dashboard";
    const [path, qs] = hash.replace(/^#/, "").split("?");
    const params = {};
    (qs || "").split("&").filter(Boolean).forEach(p => {
      const [k, v] = p.split("=");
      params[decodeURIComponent(k)] = decodeURIComponent(v || "");
    });
    return { path: path || "/dashboard", params };
  }

  /** Bar progres tipis di atas viewport selama halaman dimuat. */
  function progressEl() {
    let el = document.getElementById("route-progress");
    if (!el) {
      el = document.createElement("div");
      el.id = "route-progress";
      document.body.appendChild(el);
      // fallback: bila halaman macet, bar berhenti tanpa menutupi apa pun
    }
    return el;
  }
  function progressStart() {
    const el = progressEl();
    el.classList.remove("done");
    el.classList.add("loading");
  }
  function progressEnd() {
    const el = progressEl();
    el.classList.remove("loading");
    el.classList.add("done");
    setTimeout(() => el.classList.remove("done"), 450);
  }

  async function route_(force) {
    const parsed = parseHash();
    const target = "#" + parsed.path;
    if (state.route === target && !force) return;
    state.route = target;
    state.params = parsed.params;
    // tutup semua modal yang terbuka saat berpindah halaman
    const modalRoot = document.getElementById("modal-root");
    if (modalRoot) modalRoot.innerHTML = "";
    renderNav();
    // find handler in window.PAGES
    const pages = window.PAGES || {};
    const handler = pages[parsed.path] || pages["/dashboard"];
    const viewport = document.getElementById("viewport");
    if (!handler) {
      document.getElementById("page-root").innerHTML = `<div class="empty">Halaman belum tersedia.</div>`;
      return;
    }
    progressStart();
    try {
      viewport.scrollTop = 0;
      document.documentElement.setAttribute("data-loading", "1");
      await handler(parsed.params, { root: document.getElementById("page-root") });
      window.icons.hydrate(document.getElementById("page-root"));
      document.title = `${parsed.path.replace(/^\//, "").replace(/\//g, " · ") || "Dashboard"} — ` +
        ((state.settings && state.settings.nama_bumdes) || "BUMDes");
    } catch (err) {
      if (err.code === 401 || err.silent) return;   // handleUnauthorized sudah dipanggil di call()
      console.error(err);
      document.getElementById("page-root").innerHTML = `
        <div class="card card-pad">
          <div class="flex items-start gap-3">
            <span data-icon="alert-circle" class="w-5 h-5 text-rose-500 shrink-0"></span>
            <div><div class="font-semibold text-ink-900 dark:text-white">Gagal memuat halaman</div>
            <div class="text-[12px] text-ink-500 mt-1">${fmt.escape(err.message || err)}</div>
            <button class="btn btn-sm mt-3" data-reload>Muat ulang</button></div>
          </div>
        </div>`;
      const rb = document.querySelector("#page-root [data-reload]");
      if (rb) rb.onclick = () => window.route(true);
      window.icons.hydrate(document.getElementById("page-root"));
    } finally {
      document.documentElement.removeAttribute("data-loading");
      progressEnd();
    }
  }
  function route(force) { return route_(force || true); }
  window.route = route;

  function handleUnauthorized() {
    state.token = null;
    localStorage.removeItem("bumdes.token");
    if (window.store) window.store.token = null;
    toast("Sesi berakhir. Silakan login kembali.", "warn");
    if (state.clockTimer) clearInterval(state.clockTimer);
    showLogin();
  }
  window.handleUnauthorized = handleUnauthorized;

  function onShortcut(e) {
    if (e.key === "F12") {
      e.preventDefault();
      if (location.hash !== "#/kasir") go("#/kasir");
    }
    if (e.key === "F1") { e.preventDefault(); go("#/dashboard"); }
    if (e.key === "F4" && (e.ctrlKey || e.altKey)) { e.preventDefault(); go("#/riwayat"); }
    if (e.key === "Escape") {
      const top = document.querySelector("#modal-root .modal-backdrop:last-child");
      if (top) { const btn = top.querySelector("[data-close]"); btn && btn.click(); }
    }
  }

  // =====================================================================
  // Login flow
  // =====================================================================
  async function login(username, password) {
    const data = await call("login", { username, password });
    state.token = data.token;
    if (window.store) window.store.token = data.token;
    localStorage.setItem("bumdes.token", data.token);
    if (window.pywebview && window.pywebview.api && window.pywebview.api.set_token) {
      try { await window.pywebview.api.set_token(data.token); } catch (e) {}
    }
    await afterLogin(data.bootstrap, data.user);
    toast(`Selamat datang, ${data.user.name}`, "success");
  }

  async function restoreSession() {
    if (!state.token) return showLogin();
    try {
      const boot = await call("bootstrap", {});
      await afterLogin(boot, boot.user);
    } catch (err) {
      if (err.code === 401) { state.token = null; localStorage.removeItem("bumdes.token"); if (window.store) window.store.token = null; return showLogin(); }
      bootError("Tidak dapat terhubung ke server aplikasi lokal. " + (err.message || ""));
      showLogin();
    }
  }

  document.getElementById("login-form").addEventListener("submit", async e => {
    e.preventDefault();
    const btn = e.target.querySelector("button[type=submit]");
    const errBox = document.getElementById("login-error");
    errBox.classList.add("hidden");
    btn.disabled = true;
    btn.innerHTML = `<span class="w-4 h-4 border-2 border-white/40 border-t-white rounded-full animate-spin"></span> Memproses…`;
    try {
      await login(document.getElementById("login-username").value.trim(), document.getElementById("login-password").value);
      e.target.reset();
    } catch (err) {
      errBox.textContent = err.message || "Gagal masuk";
      errBox.classList.remove("hidden");
    } finally {
      btn.disabled = false;
      btn.innerHTML = `<span data-icon="lock" class="w-4 h-4"></span> Masuk Aplikasi`;
      window.icons.hydrate(btn);
    }
  });

  document.querySelectorAll("[data-toggle-password]").forEach(btn => btn.onclick = () => {
    const input = btn.parentElement.querySelector("input");
    const show = input.type === "password";
    input.type = show ? "text" : "password";
    btn.innerHTML = window.icons.svg(show ? "eye-off" : "eye", "w-4 h-4 mx-auto");
  });

  document.querySelectorAll("[data-logout]").forEach(btn => btn.onclick = async () => {
    const ok = await confirmDialog({ title: "Keluar aplikasi?", message: "Anda akan keluar dari sesi ini.", okText: "Ya, keluar", danger: true });
    if (!ok) return;
    try { await call("logout", { token: state.token }); } catch (e) {}
    state.token = null; state.user = null;
    if (window.store) window.store.token = null;
    localStorage.removeItem("bumdes.token");
    if (state.clockTimer) clearInterval(state.clockTimer);
    location.hash = "";
    showLogin();
  });

  document.querySelectorAll("[data-toggle-theme]").forEach(btn => btn.onclick = () => {
    setTheme(document.documentElement.classList.contains("dark") ? "light" : "dark");
    try { call("settings_update", { theme: state.theme }); } catch (e) {}
  });

  // Notification panel
  document.querySelector("[data-notif-open]").onclick = () => openNotifications();
  async function openNotifications() {
    let notif = state.notifications || { items: [] };
    try { notif = await call("notifications", {}); state.notifications = notif; refreshHeader(); } catch (e) {}
    const items = notif.items || [];
    window.modal({
      title: "Notifikasi", icon: "bell", size: "sm", footer: false,
      body: items.length ? `<div class="space-y-2">${items.map(n => `
        <button class="w-full text-left rounded-xl border border-ink-200 dark:border-ink-800 hover:border-brand-300 dark:hover:border-brand-700 p-3 transition" data-route="${n.route || "#/dashboard"}">
          <div class="flex items-start gap-2.5">
            <span class="w-7 h-7 shrink-0 rounded-lg flex items-center justify-center ${n.level === "danger" ? "bg-rose-50 text-rose-600 dark:bg-rose-950/60 dark:text-rose-400" : n.level === "warning" ? "bg-sun-50 text-sun-600 dark:bg-sun-950/60 dark:text-sun-400" : "bg-sky-50 text-sky-600 dark:bg-sky-950/60 dark:text-sky-400"}">
              <span data-icon="${n.type === "stok" ? "package" : n.type === "invoice" ? "file-text" : "coins"}" class="w-3.5 h-3.5"></span></span>
            <div class="min-w-0"><div class="text-[12.5px] font-semibold text-ink-800 dark:text-ink-100">${fmt.escape(n.title)}</div>
            <div class="text-[11.5px] text-ink-500 dark:text-ink-400 mt-0.5">${fmt.escape(n.detail || "")}</div></div>
          </div>
        </button>`).join("")}</div>`
        : `<div class="empty"><span data-icon="check-circle" class="w-8 h-8 text-brand-500"></span><div class="text-[12.5px]">Tidak ada notifikasi baru</div></div>`,
    });
    document.querySelectorAll("#modal-root [data-route]").forEach(b => b.onclick = () => {
      go(b.dataset.route);
      b.closest(".modal-backdrop").remove();
    });
  }

  // =====================================================================
  // Helpers exposed to pages
  // =====================================================================
  window.apiCall = call;
  window.refreshHeaderData = async function () {
    try {
      const boot = await call("bootstrap", {});
      state.cash = boot.cash;
      state.counts = boot.counts;
      state.notifications = boot.notifications;
      state.media = boot.media || state.media;
      refreshHeader();
    } catch (e) {}
  };
  window.setTheme = setTheme;

  // =====================================================================
  // Init
  // =====================================================================
  function init() {
    setTheme(localStorage.getItem("bumdes.theme") || "light");
    window.icons.hydrate(document);
    if (window.pywebview && window.pywebview.api) window.bridgeMode = true;
    window.addEventListener("pywebviewready", () => { window.bridgeMode = true; });
    window.addEventListener("hashchange", () => route_(false));
    // detect bridge asynchronously (PyWebView injects later than DOMContentLoaded)
    setTimeout(() => { if (window.pywebview && window.pywebview.api) window.bridgeMode = true; }, 400);
    restoreSession();
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
