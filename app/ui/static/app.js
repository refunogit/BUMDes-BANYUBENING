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
  var mfaChallengeId = "";
  var mfaExpiryTimer = null;
  var mfaExpiresAt = 0;
  var mfaResendAt = 0;
  var initialized = false;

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
      return { configured: true, online: true, phase: "P21" };
    }
    if (method === "get_auth_state") {
      return { status: "AUTHENTICATED", authenticated: true, pending_verification: false, devices: [] };
    }
    if (method === "start_google_sign_in") {
      return { status: "PENDING_VERIFICATION", authenticated: false, pending_verification: true, message: "Kirim kode OTP." };
    }
    if (method === "request_mfa_otp") {
      return { status: "OK", challenge_id: "00000000-0000-4000-8000-000000000001", destination_hint: args[0] === "whatsapp" ? "+62******01" : "ka***@gmail.com", expires_at: new Date(Date.now() + 300000).toISOString(), resend_after_seconds: 60 };
    }
    if (method === "verify_mfa_otp") return { status: "PENDING_VERIFICATION", authenticated: false, pending_verification: true, message: "Kode OTP belum cocok." };
    if (method === "cancel_mfa_verification") return { status: "CANCELLED", message: "Silakan pilih akun." };
    if (method === "retry_device_registration") return { status: "PENDING_VERIFICATION", pending_verification: true, authenticated: false, message: "Kirim OTP untuk melanjutkan." };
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

  function resetMfaFlow() {
    mfaChallengeId = "";
    if (mfaExpiryTimer) clearInterval(mfaExpiryTimer);
    mfaExpiryTimer = null;
  }

  function showAuth() {
    show(byId("auth-overlay"), true);
    show(byId("mfa-overlay"), false);
    show(byId("device-limit-overlay"), false);
    show(byId("lock-overlay"), false);
  }

  function hideAuth() {
    show(byId("auth-overlay"), false);
    show(byId("mfa-overlay"), false);
    show(byId("device-limit-overlay"), false);
  }

  function renderDeviceLimitList(devices) {
    var list = byId("device-limit-list");
    if (!list) return;
    list.textContent = "";
    if (!devices || !devices.length) {
      var empty = document.createElement("div");
      empty.className = "empty";
      empty.textContent = "Daftar perangkat akan dimuat melalui Kelola Perangkat.";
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
      row.appendChild(info);
      list.appendChild(row);
    });
  }

  function showDeviceLimit(result) {
    resetMfaFlow();
    show(byId("auth-overlay"), false);
    show(byId("mfa-overlay"), false);
    show(byId("lock-overlay"), false);
    show(byId("device-limit-overlay"), true);
    byId("device-limit-message").textContent = (result && result.message) ||
      "Batas tiga perangkat aktif tercapai. Cabut satu perangkat lama, lalu coba lagi.";
    byId("device-limit-error").textContent = "";
    renderDeviceLimitList(result && result.devices ? result.devices : []);
  }

  function cancelPendingAuth() {
    callApi("cancel_mfa_verification").then(function (result) {
      if (result && result.status === "ERROR") {
        var message = result.message || "Belum dapat mengganti akun.";
        byId("mfa-error").textContent = message;
        byId("device-limit-error").textContent = message;
        return;
      }
      resetMfaFlow();
      showAuth();
      byId("auth-error").textContent = "Pilih akun lain atau masuk kembali.";
    }).catch(function () {
      byId("mfa-error").textContent = "Belum dapat mengganti akun. Coba lagi.";
      byId("device-limit-error").textContent = "Belum dapat mengganti akun. Coba lagi.";
    });
  }

  function retryDeviceRegistration() {
    var error = byId("device-limit-error");
    error.textContent = "Memeriksa slot perangkat…";
    callApi("retry_device_registration").then(function (result) {
      if (result && result.authenticated) {
        enterApplication();
        toast(result.message || "Perangkat berhasil didaftarkan.");
      } else if (result && result.status === "PENDING_VERIFICATION") {
        showMfa(result);
      } else if (result && result.status === "DEVICE_LIMIT") {
        showDeviceLimit(result);
        error.textContent = "Slot masih penuh. Cabut satu perangkat lama dahulu.";
      } else {
        error.textContent = (result && result.message) || "Registrasi perangkat belum dapat diulang.";
      }
    }).catch(function () {
      error.textContent = "Registrasi perangkat belum dapat diulang. Periksa internet.";
    });
  }

  function enterApplication() {
    hideAuth();
    show(byId("lock-overlay"), false);
    renderDashboard();
    callApi("get_shell_state").then(applyShellState);
  }

  function setAuthMode(signUp) {
    show(byId("signin-fields"), !signUp);
    show(byId("signup-fields"), signUp);
    byId("auth-title").textContent = signUp ? "Daftar Akun Toko" : "Masuk ke BUMDes";
    byId("auth-error").textContent = "";
  }

  function setMfaInputActive(active) {
    var code = byId("mfa-code");
    var verify = byId("mfa-verify");
    if (code) code.disabled = !active;
    if (verify) verify.disabled = !active;
  }

  function startMfaCountdown(expiresAt, resendAfter, hasActiveCode) {
    var parsed = Date.parse(expiresAt || "");
    mfaExpiresAt = Number.isFinite(parsed) ? parsed : Date.now() + 300000;
    mfaResendAt = Date.now() + Math.max(0, Number(resendAfter || 60)) * 1000;
    if (mfaExpiryTimer) clearInterval(mfaExpiryTimer);
    function tick() {
      var expirySeconds = Math.max(0, Math.ceil((mfaExpiresAt - Date.now()) / 1000));
      var resendSeconds = Math.max(0, Math.ceil((mfaResendAt - Date.now()) / 1000));
      var expiry = byId("mfa-expiry");
      var resend = byId("mfa-resend");
      if (expiry) {
        if (hasActiveCode === false) {
          expiry.textContent = "Kode sebelumnya tidak aktif. Minta kode baru.";
        } else {
          expiry.textContent = expirySeconds > 0
            ? "Kode berlaku " + String(Math.floor(expirySeconds / 60)).padStart(2, "0") + ":" + String(expirySeconds % 60).padStart(2, "0")
            : "Kode kedaluwarsa. Minta kode baru.";
        }
      }
      if (resend) {
        resend.disabled = resendSeconds > 0;
        resend.textContent = resendSeconds > 0 ? "Kirim ulang (" + resendSeconds + ")" : "Kirim Ulang Kode";
      }
      setMfaInputActive(Boolean(mfaChallengeId) && hasActiveCode !== false && expirySeconds > 0);
    }
    tick();
    mfaExpiryTimer = setInterval(tick, 500);
  }

  function requestMfaOtp(channel, destination) {
    var error = byId("mfa-error");
    var sendButton = byId("mfa-send");
    error.textContent = "Mengirim kode OTP…";
    if (sendButton) sendButton.disabled = true;
    var verifyArea = byId("mfa-verify-area");
    var verifyAreaWasVisible = verifyArea && !verifyArea.hidden;
    callApi("request_mfa_otp", channel, destination || "").then(function (result) {
      if (result.status === "OK" && result.challenge_id) {
        mfaChallengeId = result.challenge_id;
        show(byId("mfa-verify-area"), true);
        byId("mfa-destination").textContent = "Kode dikirim ke " + (result.destination_hint || "tujuan terdaftar") + ".";
        byId("mfa-code").value = "";
        setMfaInputActive(true);
        byId("mfa-code").focus();
        startMfaCountdown(result.expires_at, result.resend_after_seconds, true);
        error.textContent = "";
      } else if (result.status === "RESEND_COOLDOWN" && result.challenge_id) {
        mfaChallengeId = result.challenge_id;
        show(byId("mfa-verify-area"), true);
        byId("mfa-destination").textContent = "Kode sebelumnya dikirim ke " +
          (result.destination_hint || "tujuan terdaftar") + ". Kode itu masih berlaku.";
        setMfaInputActive(true);
        startMfaCountdown(result.expires_at, result.resend_after_seconds, true);
        error.textContent = result.message || "Tunggu hitung mundur sebelum meminta kode baru.";
      } else {
        // Jangan pernah menghidupkan kembali tantangan yang gagal terkirim,
        // sudah dipakai, kedaluwarsa, atau dibatalkan karena tiga kali salah.
        mfaChallengeId = "";
        setMfaInputActive(false);
        var retryAfter = Math.max(0, Number(result.retry_after_seconds || 0));
        if (retryAfter > 0 || verifyAreaWasVisible) {
          show(byId("mfa-verify-area"), true);
          startMfaCountdown("", retryAfter || 60, false);
        } else {
          show(byId("mfa-verify-area"), false);
        }
        error.textContent = result.message || "Kode OTP belum dapat dikirim.";
      }
    }).catch(function () {
      error.textContent = "Layanan OTP tidak dapat dihubungi.";
    }).finally(function () {
      if (sendButton) sendButton.disabled = false;
    });
  }

  function showMfa(result) {
    show(byId("auth-overlay"), false);
    show(byId("device-limit-overlay"), false);
    show(byId("lock-overlay"), false);
    show(byId("mfa-overlay"), true);
    resetMfaFlow();
    byId("mfa-channel").value = "email";
    show(byId("mfa-phone"), false);
    show(byId("mfa-verify-area"), false);
    byId("mfa-code").value = "";
    setMfaInputActive(false);
    byId("mfa-destination").textContent = "";
    byId("mfa-expiry").textContent = "";
    byId("mfa-error").textContent = (result && result.message) ||
      "Pilih email atau WhatsApp, lalu klik Kirim Kode OTP.";
  }

  function verifyMfaOtp() {
    var code = byId("mfa-code").value.replace(/[^0-9]/g, "");
    var error = byId("mfa-error");
    if (code.length !== 6) {
      error.textContent = "Masukkan 6 angka kode OTP.";
      return;
    }
    if (!mfaChallengeId) {
      error.textContent = "Minta kode OTP terlebih dahulu.";
      return;
    }
    error.textContent = "Memeriksa kode…";
    callApi("verify_mfa_otp", code, mfaChallengeId).then(function (result) {
      if (result.authenticated) {
        resetMfaFlow();
        enterApplication();
        toast(result.message || "Perangkat terverifikasi.");
      } else if (result.status === "DEVICE_LIMIT") {
        showDeviceLimit(result);
      } else {
        error.textContent = result.message || "Kode OTP belum dapat diverifikasi.";
        if (["EXPIRED", "USED", "INVALIDATED", "TOO_MANY_ATTEMPTS",
             "DEVICE_NOT_FOUND", "AUTH_SESSION_REQUIRED"].indexOf(result.otp_status) >= 0) {
          mfaChallengeId = "";
          setMfaInputActive(false);
          // Area verifikasi tetap terlihat agar tujuan, hitung mundur, dan
          // tombol kirim ulang dapat dipakai untuk meminta kode baru.
          show(byId("mfa-verify-area"), true);
        } else if (result.otp_status === "INVALID_CODE") {
          byId("mfa-code").value = "";
          byId("mfa-code").focus();
        }
      }
    }).catch(function () {
      error.textContent = "Verifikasi OTP tidak dapat dihubungi.";
    });
  }

  function handleAuthResult(result) {
    if (!result || result.status === "ERROR" || result.status === "NO_SESSION") {
      showAuth();
      byId("auth-error").textContent = (result && result.message) || "Masuk belum dapat diproses.";
      return;
    }
    if (result.authenticated) {
      enterApplication();
      return;
    }
    if (result.status === "PENDING_VERIFICATION") {
      showMfa(result);
      return;
    }
    if (result.status === "DEVICE_LIMIT") {
      showDeviceLimit(result);
      return;
    }
    showAuth();
    byId("auth-error").textContent = result.message || "Masuk belum dapat diproses.";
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
        resetMfaFlow();
        showAuth();
        byId("auth-error").textContent = "Sesi berakhir. Masuk lagi dengan OTP.";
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
    byId("google-signin").addEventListener("click", function () {
      byId("auth-error").textContent = "Membuka Google di browser…";
      callApi(
        "start_google_sign_in",
        byId("signup-store").value || "BUMDes Banyu Bening",
        byId("signup-name").value || "Kasir"
      ).then(handleAuthResult);
    });
    byId("signin-button").addEventListener("click", function () {
      callApi(
        "sign_in_password",
        byId("signin-email").value,
        byId("signin-password").value
      ).then(handleAuthResult);
    });
    byId("signup-button").addEventListener("click", function () {
      callApi(
        "sign_up_email",
        byId("signup-store").value,
        byId("signup-name").value,
        byId("signup-email").value,
        byId("signup-password").value,
        byId("signup-confirmation").value
      ).then(function (result) {
        if (result.status === "EMAIL_VERIFICATION_REQUIRED") {
          setAuthMode(false);
          byId("auth-error").textContent = result.message;
        } else {
          handleAuthResult(result);
        }
      });
    });
    byId("forgot-password").addEventListener("click", function () {
      callApi("recover_password", byId("signin-email").value).then(function (result) {
        byId("auth-error").textContent = result.message || "Permintaan pemulihan diproses.";
      });
    });
    byId("show-signup").addEventListener("click", function () { setAuthMode(true); });
    byId("show-signin").addEventListener("click", function () { setAuthMode(false); });
    byId("mfa-channel").addEventListener("change", function () {
      show(byId("mfa-phone"), this.value === "whatsapp");
      show(byId("mfa-verify-area"), false);
      mfaChallengeId = "";
    });
    byId("mfa-send").addEventListener("click", function () {
      var channel = byId("mfa-channel").value;
      var phone = byId("mfa-phone").value;
      if (channel === "whatsapp" && phone.trim() &&
          phone.replace(/[^0-9]/g, "").length < 9) {
        byId("mfa-error").textContent = "Masukkan nomor WhatsApp resmi yang benar.";
        return;
      }
      requestMfaOtp(channel, phone);
    });
    byId("mfa-resend").addEventListener("click", function () {
      requestMfaOtp(byId("mfa-channel").value, byId("mfa-phone").value);
    });
    byId("mfa-verify").addEventListener("click", verifyMfaOtp);
    byId("mfa-code").addEventListener("keydown", function (event) {
      if (event.key === "Enter") verifyMfaOtp();
    });
    byId("mfa-cancel").addEventListener("click", cancelPendingAuth);
    byId("device-limit-manage").addEventListener("click", openDevices);
    byId("device-limit-retry").addEventListener("click", retryDeviceRegistration);
    byId("device-limit-cancel").addEventListener("click", cancelPendingAuth);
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
    if (initialized) return;
    initialized = true;
    try {
      if (localStorage.getItem("bumdes-theme") === "dark") document.documentElement.classList.add("dark");
    } catch (ignore) {}
    callApi("get_auth_state").then(function (result) {
      if (result && result.authenticated) {
        enterApplication();
      } else if (result && (result.status === "PENDING_VERIFICATION" || result.status === "DEVICE_LIMIT")) {
        handleAuthResult(result);
      } else {
        showAuth();
        if (result && result.message && result.status !== "SIGNED_OUT") {
          byId("auth-error").textContent = result.message;
        }
      }
    }).catch(function () {
      showAuth();
      byId("auth-error").textContent = "Status masuk belum dapat diperiksa. Periksa koneksi lalu coba lagi.";
    });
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