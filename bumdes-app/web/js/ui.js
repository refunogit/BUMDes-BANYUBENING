/* ui.js — komponen UI bersama untuk seluruh halaman */
(function () {
  "use strict";

  // ---------------------------------------------------------------- card
  function card(opts) {
    const pad = opts.pad === false ? "" : "px-5 pb-5 pt-0";
    return `<section class="card ${opts.cls || ""}">
      ${opts.head !== false ? `
      <div class="card-hd">
        <div class="min-w-0">
          <h3 class="card-title flex items-center gap-2">${opts.icon ? `<span data-icon="${opts.icon}" class="w-4 h-4 text-brand-600"></span>` : ""}${opts.title || ""}</h3>
          ${opts.sub ? `<p class="card-sub">${opts.sub}</p>` : ""}
        </div>
        ${opts.actions ? `<div class="flex items-center gap-1.5 shrink-0">${opts.actions}</div>` : ""}
      </div>` : ""}
      <div class="${pad}">${opts.body || ""}</div>
      ${opts.footer ? `<div class="px-5 pb-4">${opts.footer}</div>` : ""}
    </section>`;
  }

  // ---------------------------------------------------------------- page header
  function pageHeader(opts) {
    return `<div class="flex flex-wrap items-start justify-between gap-3 mb-4">
      <div class="min-w-0">
        <div class="flex items-center gap-1.5 text-[11px] text-ink-400 dark:text-ink-500 mb-1">
          <span>${opts.breadcrumb || "BUMDes"}</span><span data-icon="chevron-right" class="w-3 h-3"></span><span class="text-ink-600 dark:text-ink-300">${opts.title || ""}</span>
        </div>
        <h1 class="text-xl font-bold tracking-tight text-ink-900 dark:text-white flex items-center gap-2">
          ${opts.icon ? `<span data-icon="${opts.icon}" class="w-5 h-5 text-brand-600"></span>` : ""}${opts.title || ""}
        </h1>
        ${opts.sub ? `<p class="text-[12px] text-ink-500 dark:text-ink-400 mt-0.5">${opts.sub}</p>` : ""}
      </div>
      <div class="flex flex-wrap items-center gap-2">${opts.actions || ""}</div>
    </div>`;
  }

  // ---------------------------------------------------------------- KPI
  function kpi(opts) {
    const tones = {
      green: "bg-brand-50 text-brand-600 dark:bg-brand-950/60 dark:text-brand-400",
      blue: "bg-sky-50 text-sky-600 dark:bg-sky-950/60 dark:text-sky-400",
      violet: "bg-sky-100 text-sky-700 dark:bg-sky-950/60 dark:text-sky-300",
      rose: "bg-rose-50 text-rose-600 dark:bg-rose-950/60 dark:text-rose-400",
      amber: "bg-sun-50 text-sun-600 dark:bg-sun-950/60 dark:text-sun-400",
      sky: "bg-sky-50 text-sky-600 dark:bg-sky-950/60 dark:text-sky-300",
      gold: "bg-gold-50 text-gold-600 dark:bg-gold-950/60 dark:text-gold-300",
      sun: "bg-sun-50 text-sun-600 dark:bg-sun-950/60 dark:text-sun-300",
      slate: "bg-ink-100 text-ink-600 dark:bg-ink-800 dark:text-ink-300",
    };
    return `<div class="kpi group ${opts.cls || ""}">
      <div class="absolute inset-x-0 top-0 h-[3px] ${opts.accent || "bg-brand-500"}"></div>
      <div class="flex items-start justify-between gap-2">
        <div class="min-w-0">
          <div class="kpi-label">${opts.label}</div>
          <div class="kpi-value ${opts.valueCls || ""}">${opts.value}</div>
        </div>
        <div class="kpi-ico ${tones[opts.tone || "green"]}"><span data-icon="${opts.icon || "coins"}" class="w-[18px] h-[18px]"></span></div>
      </div>
      ${opts.foot ? `<div class="kpi-foot mt-2">${opts.foot}</div>` : ""}
    </div>`;
  }

  // ---------------------------------------------------------------- badge
  function badge(text, tone, icon) {
    return `<span class="badge badge-${tone || "gray"}">${icon ? `<span data-icon="${icon}" class="w-2.5 h-2.5"></span>` : ""}${text}</span>`;
  }

  function payBadge(payment, statusLabel) {
    if (payment === "tunai") return badge("LUNAS · TUNAI", "green", "check");
    if (payment === "qris") return badge("LUNAS · QRIS", "blue", "qr");
    if (payment === "bon") return badge("BON / PIUTANG", "amber", "clock");
    return badge(statusLabel || "-", "gray");
  }

  // ---------------------------------------------------------------- empty
  function empty(opts) {
    return `<div class="empty">
      <span data-icon="${opts.icon || "inbox"}" class="w-9 h-9 text-ink-300 dark:text-ink-600"></span>
      <div class="text-[12.5px] font-medium text-ink-500 dark:text-ink-400">${opts.title || "Belum ada data"}</div>
      ${opts.sub ? `<div class="text-[11.5px] text-ink-400 max-w-[300px] leading-snug">${opts.sub}</div>` : ""}
      ${opts.action || ""}
    </div>`;
  }

  // ---------------------------------------------------------------- table
  function table(opts) {
    const cols = opts.columns.map(c => `<th class="${c.cls || ""}" ${c.width ? `style="width:${c.width}"` : ""}>${c.label}</th>`).join("");
    const rows = (opts.rows || []).map((row, i) => {
      const tds = opts.columns.map(c => `<td class="${c.cell || ""}">${c.render ? c.render(row, i) : fmt.escape(row[c.key] == null ? "" : row[c.key])}</td>`).join("");
      return `<tr class="${opts.rowCls ? opts.rowCls(row) : ""}" ${opts.rowAttrs ? opts.rowAttrs(row) : ""}>${tds}</tr>`;
    }).join("");
    return `<div class="table-wrap ${opts.wrapCls || ""}">
      <table class="tbl ${opts.compact ? "tbl-compact" : ""}">
        <thead><tr>${cols}</tr></thead>
        <tbody>${rows || `<tr><td colspan="${opts.columns.length}">${empty(opts.emptyOpts || {})}</td></tr>`}</tbody>
        ${opts.footer ? `<tfoot><tr>${opts.footer}</tr></tfoot>` : ""}
      </table></div>`;
  }

  // ---------------------------------------------------------------- form controls
  let _uid = 0;
  function autoId(prefix) { _uid += 1; return `${prefix || "f"}-${Date.now().toString(36)}-${_uid}`; }

  function input(opts) {
    // Setiap field wajib punya id agar label benar-benar terhubung (aksesibilitas
    // + klik label memfokuskan input). Bila pemanggil tidak memberi id, buat otomatis.
    const id = opts.id || (opts.name ? `in-${opts.name}` : autoId("in"));
    const label = opts.label ? `<label class="label" for="${id}">${opts.label}${opts.required ? '<span class="text-rose-500"> *</span>' : ""}</label>` : "";
    const base = opts.sm ? "input input-sm" : "input";
    let field;
    if (opts.type === "select") {
      field = `<select id="${id}" name="${opts.name || ""}" class="${base} select" ${opts.disabled ? "disabled" : ""} ${opts.attrs || ""}>
        ${(opts.options || []).map(o => `<option value="${fmt.escape(o.value)}" ${String(o.value) === String(opts.value) ? "selected" : ""}>${fmt.escape(o.label)}</option>`).join("")}
      </select>`;
    } else if (opts.type === "textarea") {
      field = `<textarea id="${id}" name="${opts.name || ""}" class="${base} textarea" placeholder="${fmt.escape(opts.placeholder || "")}" ${opts.attrs || ""}>${fmt.escape(opts.value == null ? "" : opts.value)}</textarea>`;
    } else if (opts.type === "checkbox") {
      return `<label class="flex items-center gap-2 cursor-pointer select-none text-[12.5px] text-ink-700 dark:text-ink-200">
        <input type="checkbox" class="check w-4 h-4 rounded" aria-label="${fmt.escape(opts.label || opts.name || "Pilihan")}" ${opts.value ? "checked" : ""} ${opts.attrs || ""} />
        <span>${opts.label || ""}</span><span class="hint !mt-0">${opts.hint || ""}</span></label>`;
    } else {
      field = `<input id="${id}" name="${opts.name || ""}" type="${opts.type || "text"}" 
        class="${base} ${opts.money ? "text-right num" : ""} ${opts.type === "number" ? "num" : ""}" 
        value="${fmt.escape(opts.value == null ? "" : opts.value)}" placeholder="${fmt.escape(opts.placeholder || "")}" 
        ${opts.readonly ? "readonly" : ""} ${opts.disabled ? "disabled" : ""} ${opts.attrs || ""} />`;
    }
    return `<div class="${opts.wrapCls || ""}">${label}${field}${opts.hint ? `<p class="hint">${opts.hint}</p>` : ""}${opts.error ? `<p class="text-[10.5px] text-rose-500 mt-1">${opts.error}</p>` : ""}</div>`;
  }

  function moneyInput(opts) {
    const id = opts.id || (opts.name ? `in-${opts.name}` : autoId("rp"));
    return `<div>
      ${opts.label ? `<label class="label" for="${id}">${opts.label}</label>` : ""}
      <div class="relative">
        <span class="absolute left-3 top-1/2 -translate-y-1/2 text-[11px] font-semibold text-ink-400" aria-hidden="true">Rp</span>
        <input id="${id}" name="${opts.name || ""}" type="text" inputmode="numeric" data-money
          aria-label="${fmt.escape(opts.label || opts.name || "Nominal rupiah")}"
          class="input pl-8 text-right num font-semibold ${opts.sm ? "input-sm" : ""}" value="${fmt.num(opts.value || 0)}" ${opts.attrs || ""} />
      </div>
      ${opts.hint ? `<p class="hint">${opts.hint}</p>` : ""}
    </div>`;
  }

  function hydrateMoney(root) {
    (root || document).querySelectorAll("input[data-money]").forEach(inp => {
      if (inp.dataset.moneyReady) return;
      inp.dataset.moneyReady = "1";
      const reformat = () => {
        const raw = inp.value.replace(/[^\d]/g, "");
        inp.value = raw ? fmt.num(Number(raw)) : "";
      };
      inp.addEventListener("input", reformat);
      inp.addEventListener("blur", reformat);
    });
  }

  // ---------------------------------------------------------------- charts (SVG)
  function barChart(opts) {
    const labels = opts.labels || [];
    const series = opts.series || [];
    const height = opts.height || 220;
    const padL = 44, padR = 8, padT = 10, padB = 26;
    const w = 100; // viewBox width percent-based
    const allVals = series.flatMap(s => s.data || []);
    const max = Math.max(1, ...allVals);
    const n = labels.length || 1;
    const groupW = (w - 0) / n;
    const barW = Math.min(4.2, (groupW - 2.5) / Math.max(1, series.length));
    const gap = 0.45;
    let bars = "";
    labels.forEach((lab, i) => {
      series.forEach((s, si) => {
        const v = (s.data || [])[i] || 0;
        const h = (v / max) * (height - padT - padB);
        const x = padL + i * groupW + (groupW - series.length * (barW + gap)) / 2 + si * (barW + gap);
        bars += `<rect x="${x.toFixed(2)}" y="${(height - padB - h).toFixed(2)}" width="${barW}" height="${Math.max(0.3, h).toFixed(2)}" rx="0.7"
          fill="${s.color || "#059669"}" class="chart-bar" data-tip="${fmt.escape(s.label)} ${fmt.escape(lab)}: ${fmt.rp(v)}"><title>${fmt.escape(s.label)} ${fmt.escape(lab)}: ${fmt.rp(v)}</title></rect>`;
      });
    });
    const gridLines = [0, 0.25, 0.5, 0.75, 1].map(f => {
      const y = height - padB - f * (height - padT - padB);
      return `<line x1="${padL}" x2="${w}" y1="${y}" y2="${y}" stroke="currentColor" stroke-opacity="${f === 0 ? 0.35 : 0.12}" stroke-width="0.25" class="text-ink-400"/>
        <text x="${padL - 1.5}" y="${y + 1}" text-anchor="end" font-size="3" fill="currentColor" class="text-ink-400">${f === 0 ? "0" : fmt.rpShort(max * f).replace("Rp ", "")}</text>`;
    }).join("");
    const xLabels = labels.map((lab, i) => `<text x="${(padL + i * groupW + groupW / 2).toFixed(2)}" y="${height - 8}" text-anchor="middle" font-size="3" fill="currentColor" class="text-ink-400">${fmt.escape(lab)}</text>`).join("");
    return `<div class="w-full overflow-hidden">
      <svg viewBox="0 0 ${w + 2} ${height}" class="w-full" preserveAspectRatio="none" style="height:${height}px">
        ${gridLines}${bars}${xLabels}
      </svg>
      <div class="flex flex-wrap items-center gap-x-4 gap-y-1.5 mt-2">
        ${series.map(s => `<span class="inline-flex items-center gap-1.5 text-[10.5px] text-ink-500 dark:text-ink-400"><span class="w-2 h-2 rounded-sm" style="background:${s.color}"></span>${fmt.escape(s.label)}</span>`).join("")}
      </div>
    </div>`;
  }

  function donutChart(items, opts) {
    opts = opts || {};
    const total = items.reduce((a, b) => a + (b.value || 0), 0) || 1;
    const r = 15.9155;
    let offset = 25;
    const segs = items.map(it => {
      const pct = (it.value / total) * 100;
      const seg = `<circle r="${r}" cx="21" cy="21" fill="none" stroke="${it.color}" stroke-width="6.5"
        stroke-dasharray="${pct.toFixed(3)} ${(100 - pct).toFixed(3)}" stroke-dashoffset="${offset.toFixed(3)}"
        transform="rotate(-90 21 21)" stroke-linecap="butt"><title>${fmt.escape(it.label)}: ${fmt.rp(it.value)}</title></circle>`;
      offset -= pct;
      return seg;
    }).join("");
    return `<div class="relative w-[120px] h-[120px] shrink-0">
      <svg viewBox="0 0 42 42" class="w-full h-full">${segs}
        <text x="21" y="20" text-anchor="middle" font-size="4.2" font-weight="700" fill="currentColor" class="text-ink-800 dark:text-white">${opts.centerValue || fmt.rpShort(total).replace("Rp ", "")}</text>
        <text x="21" y="25.5" text-anchor="middle" font-size="2.6" fill="currentColor" class="text-ink-400">${opts.centerLabel || "total"}</text>
      </svg></div>
      <div class="space-y-1.5 min-w-0">${items.map(it => `
        <div class="flex items-center gap-2 text-[11.5px]"><span class="w-2 h-2 rounded-full shrink-0" style="background:${it.color}"></span>
        <span class="text-ink-500 dark:text-ink-400 truncate">${fmt.escape(it.label)}</span>
        <span class="ml-auto font-semibold num text-ink-700 dark:text-ink-200">${fmt.rpShort(it.value)}</span></div>`).join("")}
      </div>`;
  }

  // ---------------------------------------------------------------- modal forms
  function formModal(opts) {
    return window.modal({
      title: opts.title, icon: opts.icon, size: opts.size,
      body: `<form id="modal-form" class="space-y-3.5">${opts.body}</form>`,
      okText: opts.okText,
      onSubmit: async ({ wrap, close }) => {
        const form = wrap.querySelector("#modal-form");
        const data = collectForm(form);
        if (opts.validate && !opts.validate(data, form)) return;
        try {
          const res = await opts.onSubmit(data, { wrap, close, form });
          if (res !== false) close(res);
        } catch (err) {
          toast(err.message || "Gagal menyimpan", "error");
        }
      },
      onMount: ({ wrap, close }) => {
        hydrateMoney(wrap);
        window.icons.hydrate(wrap);
        if (opts.onMount) opts.onMount({ wrap, close });
        const first = wrap.querySelector("input:not([readonly]), select, textarea");
        if (first) setTimeout(() => first.focus(), 120);
        const form = wrap.querySelector("#modal-form");
        form.addEventListener("submit", e => { e.preventDefault(); wrap.querySelector("[data-submit]")?.click(); });
      },
    });
  }

  function collectForm(form) {
    const out = {};
    form.querySelectorAll("input, select, textarea").forEach(el => {
      const name = el.name || el.id;
      if (!name) return;
      if (el.type === "checkbox") out[name] = el.checked;
      else if (el.dataset.money !== undefined) out[name] = fmt.parse(el.value);
      else out[name] = el.value;
    });
    return out;
  }

  // ---------------------------------------------------------------- date range bar
  function periodBar(opts) {
    opts = opts || {};
    const presets = [
      { id: "today", label: "Hari ini" },
      { id: "week", label: "7 hari" },
      { id: "month", label: "Bulan ini" },
      { id: "lastmonth", label: "Bulan lalu" },
      { id: "year", label: "Tahun ini" },
      { id: "custom", label: "Custom" },
    ];
    return `<div class="flex flex-wrap items-center gap-1.5" data-period-bar data-target="${opts.target || "page"}">
      <div class="seg !bg-ink-100/80">
        ${presets.map(p => `<button class="seg-btn ${p.id === (opts.active || "month") ? "active" : ""}" data-preset="${p.id}">${p.label}</button>`).join("")}
      </div>
      <input type="date" class="input input-sm w-[138px]" data-date-from value="${opts.from || ""}" aria-label="Tanggal mulai" />
      <span class="text-ink-400 text-[11px]">s/d</span>
      <input type="date" class="input input-sm w-[138px]" data-date-to value="${opts.to || ""}" aria-label="Tanggal akhir" />
      <button class="btn btn-sm" data-apply-range><span data-icon="refresh" class="w-3.5 h-3.5"></span> Terapkan</button>
    </div>`;
  }

  function computePreset(preset) {
    const now = new Date();
    const iso = d => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
    const today = iso(now);
    if (preset === "today") return { from: today, to: today };
    if (preset === "week") { const d = new Date(now); d.setDate(d.getDate() - 6); return { from: iso(d), to: today }; }
    if (preset === "month") return { from: `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, "0")}-01`, to: today };
    if (preset === "lastmonth") {
      const d = new Date(now.getFullYear(), now.getMonth() - 1, 1);
      const end = new Date(now.getFullYear(), now.getMonth(), 0);
      return { from: iso(d), to: iso(end) };
    }
    if (preset === "year") return { from: `${now.getFullYear()}-01-01`, to: today };
    return null;
  }

  function bindPeriodBar(root, onChange) {
    const bar = root.querySelector("[data-period-bar]");
    if (!bar) return;
    const from = bar.querySelector("[data-date-from]");
    const to = bar.querySelector("[data-date-to]");
    bar.querySelectorAll("[data-preset]").forEach(btn => btn.onclick = () => {
      bar.querySelectorAll("[data-preset]").forEach(b => b.classList.toggle("active", b === btn));
      const r = computePreset(btn.dataset.preset);
      if (r) { from.value = r.from; to.value = r.to; onChange(r.from, r.to); }
    });
    bar.querySelector("[data-apply-range]").onclick = () => {
      if (from.value && to.value) onChange(from.value, to.value);
      else toast("Lengkapi tanggal mulai dan akhir", "warn");
    };
  }

  // ---------------------------------------------------------------- misc
  function statRow(items) {
    return `<div class="grid grid-cols-2 lg:grid-cols-4 gap-2.5">${items.map(it => `
      <div class="rounded-xl border border-ink-200/80 dark:border-ink-800 bg-white dark:bg-ink-900 px-3.5 py-3">
        <div class="text-[10.5px] font-medium text-ink-500 dark:text-ink-400 uppercase tracking-wide">${it.label}</div>
        <div class="text-[16px] font-bold num mt-0.5 ${it.cls || "text-ink-900 dark:text-white"}">${it.value}</div>
        ${it.sub ? `<div class="text-[10.5px] text-ink-400 mt-0.5">${it.sub}</div>` : ""}
      </div>`).join("")}</div>`;
  }

  function progress(value, max, tone) {
    const pct = Math.min(100, Math.max(0, (value / Math.max(1, max)) * 100));
    return `<div class="h-1.5 rounded-full bg-ink-100 dark:bg-ink-800 overflow-hidden">
      <div class="h-full rounded-full ${tone || "bg-brand-500"}" style="width:${pct}%"></div></div>`;
  }

  function skeletonPage() {
    return `<div class="space-y-4 animate-pulse">
      <div class="h-6 w-52 rounded-lg bg-ink-200 dark:bg-ink-800"></div>
      <div class="grid grid-cols-2 lg:grid-cols-4 gap-3">${Array(4).fill('<div class="h-[92px] rounded-2xl bg-ink-200/70 dark:bg-ink-800/70"></div>').join("")}</div>
      <div class="h-[320px] rounded-2xl bg-ink-200/70 dark:bg-ink-800/70"></div>
    </div>`;
  }

  /** Placeholder logo BUMDes (dipakai bila pengguna belum mengunggah logo). */
  function logoMark(size, opts) {
    opts = opts || {};
    const cls = size || "w-10 h-10";
    const icon = opts.icon || "store";
    return `<span class="inline-flex ${cls} rounded-xl bg-brand-ribbon text-white items-center justify-center shrink-0 shadow-sm" title="${opts.title || 'Logo belum diunggah'}" data-logo-placeholder>
      <span data-icon="${icon}" class="w-1/2 h-1/2"></span></span>`;
  }

  /** Render logo unggahan atau placeholder: img bila ada, mark bila kosong. */
  function logo(imgUrl, size, opts) {
    opts = opts || {};
    if (!imgUrl) return logoMark(size, opts);
    const radius = opts.square ? "rounded-xl" : "rounded-full";
    return `<img src="${imgUrl}" alt="${opts.alt || 'Logo'}" class="${size || 'w-10 h-10'} ${radius} object-contain ${opts.cls || ''}"
      onerror="this.replaceWith(document.createRange().createContextualFragment(window.ui.logoMark('${size || 'w-10 h-10'}',{})))" />`;
  }

  function avatar(name, size) {
    const initials = String(name || "?").split(" ").slice(0, 2).map(s => s[0]).join("").toUpperCase();
    const colors = ["bg-brand-600", "bg-sky-600", "bg-gold-600", "bg-sun-500", "bg-sky-800", "bg-brand-800"];
    const c = colors[initials.charCodeAt(0) % colors.length];
    return `<span class="inline-flex ${size || "w-7 h-7 text-[10px]"} rounded-full ${c} text-white font-bold items-center justify-center shrink-0">${initials}</span>`;
  }

  function openFile(url) {
    if (!url) return;
    if (window.pywebview && window.pywebview.api) {
      window.open(url, "_blank");
    } else {
      window.open(url, "_blank");
    }
  }

  function download(url) {
    const a = document.createElement("a");
    a.href = url; a.download = ""; document.body.appendChild(a); a.click(); a.remove();
  }

  /* Unduh atau buka berkas hasil laporan. Tombol "buka" berguna untuk PDF
     agar operator bisa langsung memeriksa/mencetak tanpa mengunduh dulu. */
  function fileLink(url, label, icon) {
    return `<span class="inline-flex items-center gap-1.5">
      <a href="${url}" download class="btn btn-sm" data-download><span data-icon="${icon || "download"}" class="w-3.5 h-3.5"></span>${label || "Unduh"}</a>
      <a href="${url}" target="_blank" rel="noopener" class="btn btn-sm !px-2" title="Buka di tab baru" aria-label="Buka berkas di tab baru"><span data-icon="external-link" class="w-3.5 h-3.5"></span></a>
    </span>`;
  }

  /**
   * Jalankan aksi asinkron dengan status "memproses" pada tombol.
   * Mencegah klik ganda dan memberi umpan balik visual yang konsisten.
   *   ui.busy(btn, async () => { ... })
   */
  async function busy(btn, fn) {
    if (!btn) return fn();
    if (btn.getAttribute("aria-busy") === "true") return;
    const wasDisabled = btn.disabled;
    btn.setAttribute("aria-busy", "true");
    btn.disabled = true;
    try {
      return await fn();
    } finally {
      btn.removeAttribute("aria-busy");
      btn.disabled = wasDisabled;
    }
  }

  /** Delegasi global: setiap [data-busy] otomatis menonaktifkan diri saat diklik. */
  document.addEventListener("click", e => {
    const btn = e.target.closest("button[data-busy], [role=button][data-busy]");
    if (!btn || btn.getAttribute("aria-busy") === "true") return;
    // status dilepas oleh pemanggil via ui.busy() atau otomatis setelah 8 dtk
    setTimeout(() => { if (btn.isConnected) btn.removeAttribute("aria-busy"); }, 8000);
  }, true);

  /** Toast ringkas untuk hasil aksi: sukses/gagal dengan judul opsional. */
  function notify(ok, message) {
    (window.toast || (() => {}))(message, ok ? "success" : "error");
  }

  window.ui = {
    card, pageHeader, kpi, badge, payBadge, empty, table, input, moneyInput, hydrateMoney,
    busy, notify,
    barChart, donutChart, formModal, collectForm, periodBar, computePreset, bindPeriodBar,
    statRow, progress, skeletonPage, avatar, logoMark, logo, openFile, download, fileLink,
  };

  // global listeners for download links (file:// safe)
  document.addEventListener("click", e => {
    const a = e.target.closest("[data-download]");
    if (a && (a.getAttribute("href") || "").startsWith("/files/")) { /* biarkan browser mengunduh */ }
  });
})();
