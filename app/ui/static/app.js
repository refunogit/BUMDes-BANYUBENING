(function () {
  "use strict";

  var apiReady = false;
  var toastTimer = null;
  var bannerTimer = null;
  var bannerRemaining = 4000;
  var bannerDeadline = 0;
  var bannerHovered = false;
  var unreadCount = 0;
  var notifications = [];
  var lastActivity = Date.now();

  var pageTitles = {
    dashboard: ["Dashboard", "Ringkasan kas, pendapatan, dan transaksi BUMDes Banyu Bening."],
    pos: ["POS Kasir", "Transaksi, kalkulator, diskon manual, dan hold/recall."],
    receivables: ["Piutang / Hutang", "Bon terdaftar, cicilan, dan aging tersatu."],
    inventory: ["Katalog & Stok", "Produk, restok moving-average, dan opname."],
    reports: ["Laporan", "Delapan laporan, PDF F4, dan Excel rumus hidup."],
    tax: ["Pajak & LPJ", "Pajak 0,5%, bagi hasil tier, dan LPJ 28 halaman."],
    drive: ["Drive & Rotasi", "First-open, verifikasi, rotasi, dan kompaksi."],
    settings: ["Pengaturan", "Profil, perangkat, printer, tema, dan keamanan."]
  };

  function byId(id) { return document.getElementById(id); }

  function show(element, visible) {
    if (element) element.hidden = !visible;
  }

  function toast(message) {
    var element = byId("toast");
    if (!element) return;
    element.textContent = message;
    show(element, true);
    if (toastTimer) clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { show(element, false); }, 5000);
  }

  function callApi(method) {
    var args = Array.prototype.slice.call(arguments, 1);
    if (apiReady && window.pywebview && window.pywebview.api) {
      return window.pywebview.api[method].apply(window.pywebview.api, args);
    }
    return Promise.resolve(mockApi(method, args));
  }

  function mockApi(method, args) {
    if (method === "get_status") {
      return { configured: true, online: true, phase: "P20" };
    }
    if (method === "get_dashboard") {
      return {
        primary: [
          { key: "lancar", label: "Pendapatan Lancar", display: "Rp 0", accent: "green", sparkline: [2, 4, 3, 5, 4, 6] },
          { key: "hutang", label: "Pendapatan dengan Hutang", display: "Rp 0", accent: "yellow", sparkline: [1, 2, 1, 3, 2, 2] },
          { key: "total", label: "Total Pendapatan Tercatat", display: "Rp 0", accent: "sky", sparkline: [3, 5, 4, 6, 5, 7] },
          { key: "kas", label: "Kas Laci", display: "Rp 0", accent: "navy", sparkline: [4, 4, 5, 4, 6, 5] }
        ],
        secondary: [
          { key: "gopay", label: "Saldo GoPay", display: "Rp 0" },
          { key: "piutang", label: "Piutang Outstanding", display: "Rp 0" },
          { key: "omzet", label: "Omzet Hari Ini", display: "Rp 0" },
          { key: "stok", label: "Stok Rendah", value: 0 }
        ],
        months: ["Jul", "Agu", "Sep", "Okt", "Nov", "Des"],
        series: [0, 0, 0, 0, 0, 0]
      };
    }
    if (method === "get_shell_state") {
      return { online: navigator.onLine, save_locked: !navigator.onLine, offline_banner_visible: !navigator.onLine, offline_banner_message: "", lock: { locked: false } };
    }
    if (method === "set_online") {
      var online = Boolean(args[0]);
      return { online: online, save_locked: !online, offline_banner_visible: !online, offline_banner_message: online ? "" : "Simpan/posting dikunci; ketikan aman di draf lokal." };
    }
    if (method === "unlock_screen") return { unlocked: false, failed_attempts: 1 };
    if (method === "list_devices") return { status: "OK", devices: [] };
    if (method === "logout") return { status: args[0] ? "SIGNED_OUT" : "CONFIRM_LOCAL_DRAFT", message: "Simpan draf lokal dan logout?" };
    if (method === "require_official_write") return { allowed: navigator.onLine, message: "Offline: simpan/posting terkunci." };
    return {};
  }

  function renderCards(targetId, cards) {
    var target = byId(targetId);
    if (!target) return;
    target.textContent = "";
    cards.forEach(function (card) {
      var element = document.createElement("article");
      element.className = targetId === "primary-cards" ? "kpi-card " + (card.accent || "sky") : "card secondary-card";
      var label = document.createElement("div");
      label.className = "kpi-label";
      label.textContent = card.label;
      var value = document.createElement("strong");
      value.className = "kpi-value";
      value.textContent = card.display !== undefined ? card.display : String(card.value || 0);
      element.appendChild(label);
      element.appendChild(value);
      if (card.sparkline) {
        var spark = document.createElement("div");
        spark.className = "sparkline";
        var max = Math.max.apply(Math, card.sparkline.concat([1]));
        card.sparkline.forEach(function (point) {
          var bar = document.createElement("span");
          bar.style.height = Math.max(8, Math.round((point / max) * 100)) + "%";
          spark.appendChild(bar);
        });
        element.appendChild(spark);
      }
      target.appendChild(element);
    });
  }

  function renderChart(months, series) {
    var chart = byId("revenue-chart");
    if (!chart) return;
    chart.textContent = "";
    var max = Math.max.apply(Math, series.concat([1]));
    months.forEach(function (month, index) {
      var column = document.createElement("div");
      column.className = "chart-bar";
      var bar = document.createElement("span");
      bar.style.height = Math.max(2, Math.round((series[index] / max) * 100)) + "%";
      bar.title = month + ": " + series[index];
      var label = document.createElement("span");
      label.className = "chart-label";
      label.textContent = month;
      column.appendChild(bar);
      column.appendChild(label);
      chart.appendChild(column);
    });
  }

  function applyShellState(state) {
    var offline = !state.online;
    var banner = byId("offline-banner");
    show(banner, offline || state.offline_banner_visible);
    byId("offline-message").textContent = state.offline_banner_message || "Simpan/posting dikunci; ketikan aman di draf lokal.";
    byId("connection-dot").classList.toggle("offline", offline);
    byId("connection-label").textContent = offline ? "Offline · simpan/posting terkunci" : "Online";
    document.querySelectorAll("[data-requires-online]").forEach(function (button) {
      button.disabled = offline || state.save_locked;
    });
    if (state.lock && state.lock.locked) showLock(state.lock.lock_reason);
  }

  function renderDashboard() {
    callApi("get_dashboard").then(function (data) {
      renderCards("primary-cards", data.primary || []);
      renderCards("secondary-cards", data.secondary || []);
      renderChart(data.months || [], data.series || []);
    });
  }

  function navigate(page) {
    var isDashboard = page === "dashboard";
    show(byId("dashboard-page"), isDashboard);
    show(byId("generic-page"), !isDashboard);
    document.querySelectorAll(".nav-item").forEach(function (button) {
      button.classList.toggle("active", button.dataset.page === page);
    });
    if (!isDashboard) {
      var text = pageTitles[page] || ["Modul", ""];
      byId("generic-title").textContent = text[0];
      byId("generic-description").textContent = text[1];
    }
  }

  function renderBadge() {
    var badge = byId("bell-badge");
    show(badge, unreadCount > 0);
    badge.textContent = unreadCount > 99 ? "99+" : String(unreadCount);
  }

  function showNotificationBanner(notification) {
    if (bannerTimer) clearInterval(bannerTimer);
    byId("banner-title").textContent = notification.title || "Notifikasi";
    byId("banner-body").textContent = notification.body || "";
    show(byId("notification-banner"), true);
    bannerRemaining = 4000;
    bannerDeadline = performance.now() + bannerRemaining;
    bannerHovered = false;
    updateCountdown();
    bannerTimer = setInterval(updateCountdown, 50);
  }

  function updateCountdown() {
    if (!bannerHovered) bannerRemaining = Math.max(0, bannerDeadline - performance.now());
    var countdown = byId("banner-countdown");
    if (countdown) countdown.style.width = (bannerRemaining / 4000 * 100) + "%";
    if (bannerRemaining <= 0) closeBanner();
  }

  function closeBanner() {
    if (bannerTimer) clearInterval(bannerTimer);
    bannerTimer = null;
    show(byId("notification-banner"), false);
  }

  function addNotification(notification) {
    notifications.unshift(notification);
    unreadCount += 1;
    renderBadge();
    showNotificationBanner(notification);
    renderNotifications();
  }

  function renderNotifications() {
    var list = byId("notification-list");
    list.textContent = "";
    if (!notifications.length) {
      var empty = document.createElement("div");
      empty.className = "empty";
      empty.textContent = "Belum ada notifikasi.";
      list.appendChild(empty);
      return;
    }
    notifications.forEach(function (notification) {
      var item = document.createElement("div");
      item.className = "notification-item unread";
      var title = document.createElement("strong");
      title.textContent = notification.title;
      var body = document.createElement("span");
      body.textContent = notification.body;
      var meta = document.createElement("span");
      meta.className = "notification-meta";
      meta.textContent = notification.category + " · baru saja";
      item.appendChild(title);
      item.appendChild(body);
      item.appendChild(meta);
      list.appendChild(item);
    });
  }

  function showLock(reason) {
    byId("lock-reason").textContent = reason || "Sesi tetap aktif. Masukkan password atau PIN untuk melanjutkan.";
    show(byId("lock-overlay"), true);
    byId("unlock-password").focus();
  }

  function hideLock() { show(byId("lock-overlay"), false); }

  function openDevices() {
    show(byId("devices-modal"), true);
    callApi("list_devices").then(function (result) {
      var list = byId("device-list");
      list.textContent = "";
      var devices = result.devices || [];
      if (!devices.length) {
        var empty = document.createElement("div");
        empty.className = "empty";
        empty.textContent = result.status === "NO_SESSION" ? "Sesi belum aktif." : "Belum ada perangkat aktif.";
        list.appendChild(empty);
        return;
      }
      devices.forEach(function (device) {
        var row = document.createElement("div");
        row.className = "device-item";
        var info = document.createElement("div");
        var name = document.createElement("strong");
        name.textContent = device.computer_name || "Perangkat";
        var meta = document.createElement("small");
        meta.textContent = "ID " + String(device.id).slice(0, 8) + " · aktif " + (device.last_seen_at || "baru saja");
        info.appendChild(name);
        info.appendChild(meta);
        if (device.is_current) {
          var badge = document.createElement("span");
          badge.className = "pill";
          badge.textContent = "perangkat ini";
          info.appendChild(badge);
        }
        row.appendChild(info);
        if (!device.is_current) {
          var revoke = document.createElement("button");
          revoke.className = "button danger";
          revoke.textContent = "Cabut";
          revoke.addEventListener("click", function () {
            if (!window.confirm("Cabut perangkat " + (device.computer_name || "ini") + "?")) return;
            callApi("revoke_device", device.id).then(function (updated) {
              toast("Perangkat dicabut.");
              openDevices();
              if (updated.status === "ERROR") toast(updated.message);
            });
          });
          row.appendChild(revoke);
        }
        list.appendChild(row);
      });
    });
  }

  function requestLogout(confirmed) {
    callApi("logout", Boolean(confirmed)).then(function (result) {
      if (result.status === "CONFIRM_LOCAL_DRAFT") {
        byId("logout-message").textContent = result.message;
        show(byId("logout-modal"), true);
      } else if (result.status === "SIGNED_OUT") {
        show(byId("logout-modal"), false);
        toast(result.message || "Logout berhasil pada perangkat ini.");
        showLock("Sesi berakhir. Silakan Sign In kembali.");
      } else {
        toast(result.message || "Logout belum dapat diproses.");
      }
    });
  }

  function bind() {
    document.querySelectorAll(".nav-item").forEach(function (button) {
      button.addEventListener("click", function () { navigate(button.dataset.page); });
    });
    byId("theme-toggle").addEventListener("click", function () {
      document.documentElement.classList.toggle("dark");
      try { localStorage.setItem("bumdes-theme", document.documentElement.classList.contains("dark") ? "dark" : "light"); } catch (ignore) {}
    });
    byId("profile-button").addEventListener("click", function () {
      var panel = byId("profile-panel");
      show(panel, panel.hidden);
    });
    byId("bell-button").addEventListener("click", function () {
      var panel = byId("notification-panel");
      show(panel, panel.hidden);
      closeBanner();
    });
    byId("mark-all-read").addEventListener("click", function () {
      notifications = notifications.map(function (item) { item.unread = false; return item; });
      unreadCount = 0;
      renderBadge();
      renderNotifications();
      toast("Semua notifikasi ditandai dibaca.");
    });
    var banner = byId("notification-banner");
    banner.addEventListener("mouseenter", function () { bannerHovered = true; });
    banner.addEventListener("mouseleave", function () {
      bannerHovered = false;
      bannerDeadline = performance.now() + bannerRemaining;
    });
    byId("lock-screen").addEventListener("click", function () {
      callApi("lock_screen").then(function (state) { showLock(state.lock_reason); });
      show(byId("profile-panel"), false);
    });
    byId("unlock-button").addEventListener("click", function () {
      var password = byId("unlock-password");
      callApi("unlock_screen", password.value).then(function (result) {
        if (result.unlocked) {
          password.value = "";
          byId("unlock-error").textContent = "";
          hideLock();
        } else {
          byId("unlock-error").textContent = "Password/PIN belum cocok. Sesi tetap terkunci.";
        }
      });
    });
    byId("unlock-password").addEventListener("keydown", function (event) {
      if (event.key === "Enter") byId("unlock-button").click();
    });
    byId("logout-button").addEventListener("click", function () {
      show(byId("profile-panel"), false);
      requestLogout(false);
    });
    byId("cancel-logout").addEventListener("click", function () { show(byId("logout-modal"), false); });
    byId("confirm-logout").addEventListener("click", function () { requestLogout(true); });
    byId("open-devices").addEventListener("click", function () {
      show(byId("profile-panel"), false);
      openDevices();
    });
    byId("close-devices").addEventListener("click", function () { show(byId("devices-modal"), false); });
    byId("retry-connection").addEventListener("click", function () {
      callApi("set_online", true).then(function (state) {
        applyShellState(state);
        if (state.online) {
          callApi("recover_sync").then(function () { toast("Koneksi pulih; draf akan disinkronkan."); });
        }
      });
    });
    document.addEventListener("click", function (event) {
      ["profile-panel", "notification-panel"].forEach(function (id) {
        var panel = byId(id);
        if (!panel.hidden && !panel.contains(event.target) && !event.target.closest("#" + (id === "profile-panel" ? "profile-button" : "bell-button"))) {
          show(panel, false);
        }
      });
    });
    ["mousemove", "keydown", "mousedown", "touchstart"].forEach(function (name) {
      document.addEventListener(name, function () {
        lastActivity = Date.now();
        callApi("register_activity");
      }, { passive: true });
    });
    window.addEventListener("offline", function () {
      callApi("set_online", false).then(applyShellState);
    });
    window.addEventListener("online", function () {
      callApi("set_online", true).then(function (state) {
        applyShellState(state);
        callApi("recover_sync");
      });
    });
    window.addEventListener("pywebviewready", function () {
      apiReady = true;
      initialize();
    });
    setInterval(function () {
      if (Date.now() - lastActivity >= 15 * 60 * 1000 && byId("lock-overlay").hidden) {
        callApi("lock_screen").then(function (state) { showLock(state.lock_reason); });
      }
    }, 30000);
  }

  function initialize() {
    try {
      if (localStorage.getItem("bumdes-theme") === "dark") document.documentElement.classList.add("dark");
    } catch (ignore) {}
    renderDashboard();
    callApi("get_shell_state").then(applyShellState);
    if (!navigator.onLine) callApi("set_online", false).then(applyShellState);
  }

  bind();
  setTimeout(function () {
    if (!apiReady) initialize();
  }, 400);

  // Hook pengujian/integrasi notifikasi P18; banner mengikuti timer yang sama.
  window.bumdesBell = {
    push: addNotification,
    badge: function () { return unreadCount > 99 ? "99+" : String(unreadCount); },
    closeBanner: closeBanner
  };
}());