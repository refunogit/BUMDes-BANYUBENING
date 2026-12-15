/* pages.js — halaman utama: dashboard, produk, kategori, pelanggan, PLN */
(function () {
  "use strict";
  window.PAGES = window.PAGES || {};
  const P = window.PAGES;
  const ui = window.ui;
  const S = () => window.app.settings || {};

  // =====================================================================
  // DASHBOARD
  // =====================================================================
  P["/dashboard"] = async function (params, ctx) {
    const root = ctx.root;
    root.innerHTML = ui.skeletonPage();
    const d = await apiCall("dashboard", {});
    window.app.dashboard = d;
    const s = S();
    const totalLow = d.low_stock_count || 0;
    // Tunai = plant, QRIS = sky, Bon = gold (identitas merek)
    const mixMap = { tunai: { label: "Tunai", color: "#059669" }, qris: { label: "QRIS", color: "#0aabf0" }, bon: { label: "Bon", color: "#d69e27" } };
    const donutItems = (d.payment_mix || []).map(m => ({ label: mixMap[m.payment]?.label || m.payment, value: m.total, color: mixMap[m.payment]?.color || "#64748b" }));
    if (!donutItems.length) donutItems.push({ label: "Belum ada transaksi", value: 1, color: "#e2e8f0" });

    root.innerHTML = `
      <div class="animate-slide-up space-y-4">
        ${ui.pageHeader({
          title: "Dashboard", icon: "dashboard", breadcrumb: "Beranda",
          sub: `${d.date_label} • Jam operasional ${s.jam_buka}–${s.jam_tutup} ${s.zona_waktu || "WIB"}${d.operational ? "" : ' • <span class="text-sun-600 dark:text-sun-400 font-medium">Di luar jam operasional</span>'}`,
          actions: `<button class="btn btn-primary btn-sm" data-go-kasir><span data-icon="cart" class="w-3.5 h-3.5"></span> Transaksi Baru <kbd class="text-[9px] opacity-80 ml-0.5">F12</kbd></button>
            <button class="btn btn-sm" data-refresh><span data-icon="refresh" class="w-3.5 h-3.5"></span> Muat Ulang</button>`,
        })}

        <div class="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-3">
          ${ui.kpi({
            label: "Omzet Hari Ini", tone: "green", icon: "trending-up", accent: "bg-brand-500",
            value: fmt.rp(d.today.omzet), valueCls: "text-brand-700 dark:text-brand-300",
            foot: `<span class="badge badge-green !py-0">${d.today.count} transaksi</span><span class="text-ink-400">·</span><span>Bulan ini ${fmt.rpShort(d.month.omzet)}</span>`,
          })}
          ${ui.kpi({
            label: "Kas Laci Tunai", tone: "sky", icon: "wallet", accent: "bg-sky-500",
            value: fmt.rp(d.kas.kas_tunai), valueCls: "text-sky-700 dark:text-sky-300",
            foot: `<span data-icon="shield-check" class="w-3 h-3 text-sky-500"></span><span>Akun 1-100 · uang fisik di laci</span>`,
          })}
          ${ui.kpi({
            label: "Saldo QRIS GoPay", tone: "sky", icon: "qr", accent: "bg-sky-400",
            value: fmt.rp(d.kas.kas_qris), valueCls: "text-sky-700 dark:text-sky-300",
            foot: `${s.qris_enabled ? '<span class="dot bg-brand-500"></span><span>Merchant aktif</span>' : '<span class="dot bg-ink-400"></span><span>Merchant nonaktif</span>'}
              <span class="text-ink-400">·</span><span>Deposit PPOB ${fmt.rpShort(d.kas.deposit_ppob)}</span>`,
          })}
          ${ui.kpi({
            label: "Piutang / Bon Belum Lunas", tone: "gold", icon: "file-text", accent: "bg-gold-500",
            value: fmt.rp(d.piutang), valueCls: "text-gold-700 dark:text-gold-300",
            cls: "kpi-money",
            foot: `<span class="badge badge-gold !py-0">Pemdes & sekolah</span><span class="text-ink-400">·</span><span>rekap tagihan bulanan</span>`,
          })}
        </div>

        <div class="grid grid-cols-1 xl:grid-cols-[1.55fr_1fr] gap-3">
          ${ui.card({
            title: "Pendapatan Bulanan per Unit Usaha", icon: "chart", sub: "12 bulan terakhir · berdasarkan nilai penjualan (omzet)",
            actions: `<div class="hidden sm:flex items-center gap-1.5 text-[10.5px] text-ink-400">
              <span class="inline-flex items-center gap-1"><span class="w-2 h-2 rounded-full bg-brand-500 shrink-0"></span> Total ${fmt.rpShort(d.chart.totals.reduce((a, b) => a + b, 0))}</span></div>`,
            body: `<div id="dash-chart">${ui.barChart({
              labels: d.chart.months,
              series: d.chart.units.map(u => ({ label: u.label, color: colorMap(u.color), data: u.data })),
              height: 232,
            })}</div>`,
          })}
          ${ui.card({
            title: "Peringatan Restok Barang", icon: "package",
            sub: `Barang fisik dengan stok di bawah minimum (${totalLow} item)`,
            actions: `<button class="btn btn-xs btn-danger" data-restock-request><span data-icon="plus" class="w-3 h-3"></span> Buat Pengajuan Restok</button>`,
            body: totalLow ? `<div class="space-y-1.5 max-h-[232px] overflow-y-auto -mx-1 px-1">
              ${d.low_stock.map(p => `
                <div class="flex items-center gap-2.5 rounded-xl border border-ink-200/70 dark:border-ink-800 px-3 py-2 hover:bg-ink-50/70 dark:hover:bg-ink-800/50 transition">
                  <span class="w-8 h-8 rounded-lg bg-rose-50 dark:bg-rose-950/50 text-rose-600 dark:text-rose-400 flex items-center justify-center shrink-0">
                    <span data-icon="package" class="w-3.5 h-3.5"></span></span>
                  <div class="min-w-0 flex-1">
                    <div class="text-[12px] font-semibold text-ink-800 dark:text-ink-100 truncate">${fmt.escape(p.name)}</div>
                    <div class="text-[10.5px] text-ink-400">${fmt.escape(p.unit_name || "")} · ${fmt.escape(p.code || "-")}</div>
                  </div>
                  <div class="text-right shrink-0">
                    <div class="text-[11.5px] font-bold num text-rose-600 dark:text-rose-400">${fmt.qty(p.stock)} ${fmt.escape(p.unit_label || "")}</div>
                    ${ui.badge("Perlu Restok", "red")}
                  </div>
                </div>`).join("")}
              </div>`
              : `<div class="flex flex-col items-center justify-center h-[232px] gap-2 text-center">
                  <span class="w-12 h-12 rounded-full bg-brand-50 dark:bg-brand-950/60 text-brand-500 flex items-center justify-center"><span data-icon="check-circle" class="w-6 h-6"></span></span>
                  <div class="text-[12.5px] font-medium text-ink-600 dark:text-ink-300">Semua stok aman</div>
                  <div class="text-[11px] text-ink-400">Tidak ada barang di bawah stok minimum</div>
                </div>`,
          })}
        </div>

        <div class="grid grid-cols-1 xl:grid-cols-[1.55fr_1fr] gap-3">
          ${ui.card({
            title: "Transaksi Terakhir Hari Ini", icon: "receipt",
            sub: d.last_sales.length ? `${d.last_sales.length} transaksi terakhir` : "Belum ada transaksi hari ini",
            actions: `<button class="btn btn-xs" data-go-riwayat>Lihat semua <span data-icon="chevron-right" class="w-3 h-3"></span></button>`,
            pad: false,
            body: ui.table({
              compact: true,
              columns: [
                { label: "Nota", render: r => `<div class="min-w-0"><div class="font-semibold text-[11.5px] text-ink-800 dark:text-ink-100">${fmt.escape(r.number)}</div><div class="text-[10.5px] text-ink-400">${r.time} · ${fmt.escape(r.customer_name || "Umum")}</div></div>` },
                { label: "Item", render: r => `<span class="text-[11.5px] text-ink-500 dark:text-ink-400">${r.item_count || 0} item</span>`, cls: "hidden sm:table-cell" },
                { label: "Status", render: r => ui.payBadge(r.payment) },
                { label: "Total", cls: "text-right", render: r => `<span class="num font-semibold text-[12px]">${fmt.rp(r.total)}</span>` },
              ],
              rows: d.last_sales,
              emptyOpts: { icon: "receipt", title: "Belum ada transaksi hari ini", sub: "Tekan F12 atau tombol Transaksi Baru untuk mulai." },
            }),
          })}
          ${ui.card({
            title: "Metode Pembayaran", icon: "credit-card", sub: `Rekap ${fmt.month(fmt.monthNow())}`,
            body: `<div class="flex items-center gap-4 flex-wrap sm:flex-nowrap">${ui.donutChart(donutItems, { centerValue: fmt.rpShort(d.month.total).replace("Rp ", ""), centerLabel: "bulan ini" })}</div>
              <div class="mt-4 rounded-xl bg-gradient-to-br from-brand-50 via-sky-50/60 to-gold-50/70 dark:from-brand-950/40 dark:via-ink-900 dark:to-gold-950/25 border border-brand-100 dark:border-brand-900 p-3">
                <div class="flex items-center gap-2 text-[11px] font-semibold text-brand-800 dark:text-brand-300"><span data-icon="sparkles" class="w-3.5 h-3.5"></span> Ringkasan Bulan Ini</div>
                <div class="grid grid-cols-3 gap-2 mt-2">
                  <div><div class="text-[9.5px] uppercase text-brand-700/70 dark:text-brand-400/70">Transaksi</div><div class="text-[13px] font-bold num text-ink-800 dark:text-white">${d.month.count}</div></div>
                  <div><div class="text-[9.5px] uppercase text-brand-700/70 dark:text-brand-400/70">Penjualan</div><div class="text-[13px] font-bold num text-ink-800 dark:text-white">${fmt.rpShort(d.month.total)}</div></div>
                  <div><div class="text-[9.5px] uppercase text-brand-700/70 dark:text-brand-400/70">Laba kotor</div><div class="text-[13px] font-bold num text-brand-700 dark:text-brand-400">${fmt.rpShort(d.month.laba_kotor)}</div></div>
                </div>
              </div>`,
          })}
        </div>
      </div>`;

    root.querySelectorAll("[data-go-kasir]").forEach(b => b.onclick = () => go("#/kasir"));
    root.querySelectorAll("[data-go-riwayat]").forEach(b => b.onclick = () => go("#/riwayat"));
    root.querySelector("[data-refresh]").onclick = () => reRender(route);
    root.querySelector("[data-restock-request]").onclick = () => openRestockRequest();
  };

  function colorMap(color) {
    return {
    emerald: "#059669",   // green plant — ATK
    sky: "#0aabf0",       // sky blue   — Fotocopy
    sun: "#eab308",       // yellow     — Laminating
    gold: "#d69e27",      // gold       — Banner
    bronze: "#9a6a3a",    // turunan gold tua — Listrik
    amber: "#f59e0b",     // turunan gold muda — Pulsa
    rose: "#e11d48", violet: "#7c3aed", orange: "#ea580c", slate: "#64748b",
  }[color] || "#059669";
  }

  function openRestockRequest() {
    const d = window.app.dashboard || {};
    const items = d.low_stock || [];
    window.modal({
      title: "Pengajuan Restok Barang", icon: "package", size: "lg",
      body: items.length ? `<div class="space-y-2 max-h-[420px] overflow-y-auto pr-1">
        ${items.map(p => `<label class="flex items-center gap-3 rounded-xl border border-ink-200 dark:border-ink-800 p-2.5 cursor-pointer hover:border-brand-300 transition">
          <input type="checkbox" class="check w-4 h-4" data-restock-item="${p.id}" data-name="${fmt.escape(p.name)}" aria-label="Pilih barang" checked />
          <span class="flex-1 min-w-0"><span class="block text-[12px] font-semibold truncate">${fmt.escape(p.name)}</span>
          <span class="block text-[10.5px] text-ink-400">Stok ${fmt.qty(p.stock)} ${fmt.escape(p.unit_label || "")} · min ${fmt.qty(p.min_stock)}</span></span>
          <input type="number" min="1" value="${Math.max(1, Math.ceil(p.min_stock || 2) * 4)}" class="input input-sm w-20 num" data-qty="${p.id}" aria-label="Jumlah restok" />
        </label>`).join("")}</div>`
        : `<div class="text-[12px] text-ink-500">Tidak ada barang dengan stok menipis.</div>`,
      footer: `<button class="btn" data-close>Batal</button><button class="btn btn-primary" data-send>Kirim Pengajuan</button>`,
      footerOnly: true,
      onMount: ({ wrap, close }) => {
        const send = wrap.querySelector("[data-send]");
        wrap.querySelectorAll("[data-close]").forEach(b => b.onclick = close);
        send.onclick = async () => {
          const chosen = [...wrap.querySelectorAll("[data-restock-item]:checked")].map(chk => ({
            product_id: Number(chk.dataset.restockItem), name: chk.dataset.name,
            qty: Number(wrap.querySelector(`[data-qty="${chk.dataset.restockItem}"]`).value) || 1,
          }));
          if (!chosen.length) return toast("Pilih minimal satu barang", "warn");
          try {
            await apiCall("stock_request", { items: chosen });
            close();
            toast("Pengajuan restok berhasil dibuat", "success");
          } catch (err) { toast(err.message, "error"); }
        };
      },
    });
  }

  window.reRender = async function (routeFn) {
    await routeFn(true);
  };

  // =====================================================================
  // PRODUK & MASTER KATALOG
  // =====================================================================
  P["/produk"] = async function (params, ctx) {
    const root = ctx.root;
    root.innerHTML = ui.skeletonPage();
    const [{ units }, { products }, { categories }] = await Promise.all([
      apiCall("units", {}), apiCall("products", {}), apiCall("categories", {}),
    ]);
    window.app.units = units;
    window.app.categories = categories;
    let activeUnit = params.unit || "all";
    let search = "";

    root.innerHTML = `<div class="animate-slide-up space-y-4">
      ${ui.pageHeader({
        title: "Master Katalog Kode & Harga", icon: "package", breadcrumb: "Produk & Master Data",
        sub: "Kode otomatis per unit usaha, HPP, harga jual, dan stok. Barang fisik & jasa dalam satu tempat.",
        actions: `<button class="btn btn-sm" data-import><span data-icon="upload" class="w-3.5 h-3.5"></span> Import Excel</button>
          <button class="btn btn-sm" data-export><span data-icon="download" class="w-3.5 h-3.5"></span> Export Excel</button>
          <button class="btn btn-primary btn-sm" data-add><span data-icon="plus" class="w-3.5 h-3.5"></span> Tambah Produk</button>`,
      })}

      <div class="card overflow-hidden">
        <div class="px-4 pt-4 flex flex-wrap items-center gap-2 justify-between">
          <div class="flex flex-wrap items-center gap-1.5" data-unit-tabs>
            <button class="tab ${activeUnit === "all" ? "active" : ""}" data-unit="all">Semua</button>
            ${units.map(u => `<button class="tab ${activeUnit === u.code ? "active" : ""}" data-unit="${u.code}">
              <span class="inline-flex items-center gap-1.5"><span class="w-1.5 h-1.5 rounded-full" style="background:${colorMap(u.color)}"></span>${fmt.escape(u.short_name)}</span></button>`).join("")}
          </div>
          <div class="flex items-center gap-2">
            <div class="relative">
              <span class="absolute left-2.5 top-1/2 -translate-y-1/2 text-ink-400 w-3.5 h-3.5" data-icon="search"></span>
              <input class="input input-sm pl-8 w-[180px]" placeholder="Cari kode / nama…" data-search />
            </div>
            <span class="text-[10.5px] text-ink-400" data-count-label></span>
          </div>
        </div>
        <div data-table class="mt-3"></div>
      </div>
    </div>`;

    const tableBox = root.querySelector("[data-table]");
    const countLabel = root.querySelector("[data-count-label]");

    function render() {
      const filtered = products.filter(p =>
        (activeUnit === "all" || p.unit_code === activeUnit) &&
        (!search || (p.name || "").toLowerCase().includes(search) || (p.code || "").toLowerCase().includes(search))
      );
      countLabel.textContent = `${filtered.length} item`;
      tableBox.innerHTML = ui.table({
        compact: true,
        columns: [
          { label: "", cls: "w-10", render: r => thumb(r) },
          { label: "Kode", render: r => r.code ? `<span class="font-mono text-[11px] font-semibold text-ink-700 dark:text-ink-200 bg-ink-100 dark:bg-ink-800 rounded-md px-1.5 py-0.5">${fmt.escape(r.code)}</span>` : `<span class="text-[10px] text-ink-400 italic">tanpa kode</span>` },
          { label: "Nama Produk / Jasa", render: r => `<div class="min-w-0"><div class="text-[12.5px] font-semibold text-ink-800 dark:text-ink-100 truncate max-w-[260px]">${fmt.escape(r.name)}</div>
            <div class="text-[10px] text-ink-400 flex items-center gap-1.5">${fmt.escape(r.category_name || "Tanpa kategori")} <span class="w-0.5 h-0.5 rounded-full bg-ink-300"></span>
            ${r.type === "barang" ? "Barang" : "Jasa"}</div></div>` },
          { label: "Unit Usaha", cls: "hidden md:table-cell", render: r => `<span class="inline-flex items-center gap-1.5 text-[11px] text-ink-600 dark:text-ink-300"><span class="w-1.5 h-1.5 rounded-full" style="background:${colorMap(r.unit_color)}"></span>${fmt.escape(r.unit_name || "-")}</span>` },
          { label: "HPP (Modal)", cls: "text-right hidden md:table-cell", render: r => `<span class="num text-[11.5px] text-ink-500 dark:text-ink-400">${fmt.rp(r.hpp)}</span>` },
          { label: "Harga Jual", cls: "text-right", render: r => `<span class="num text-[12px] font-semibold">${fmt.rp(r.price)}</span>` },
          { label: "Stok", cls: "text-right", render: r => `<div class="inline-flex flex-col items-end gap-0.5">
            ${r.type === "barang" ? `<span class="num text-[12px] font-semibold ${r.stock_low ? "text-rose-600 dark:text-rose-400" : ""}">${fmt.qty(r.stock)} <span class="text-[10px] font-normal text-ink-400">${fmt.escape(r.unit_label || "")}</span></span>
              ${r.stock_low ? ui.badge("Restok", "red") : ""}` : `<span class="text-[10.5px] text-ink-400 italic">jasa</span>`}
            </div>` },
          { label: "", cls: "w-24 text-right", render: r => `<div class="flex items-center justify-end gap-1">
            <button class="icon-btn !w-7 !h-7" data-edit="${r.id}" title="Ubah produk" aria-label="Ubah" title="Ubah"><span data-icon="edit" class="w-3.5 h-3.5"></span></button>
            <button class="icon-btn !w-7 !h-7 hover:!bg-rose-50 hover:!text-rose-600 dark:hover:!bg-rose-950/50" data-del="${r.id}" title="Hapus / nonaktifkan" aria-label="Hapus" title="Hapus"><span data-icon="trash" class="w-3.5 h-3.5"></span></button>
          </div>` },
        ],
        rows: filtered,
        emptyOpts: { icon: "package", title: "Belum ada produk", sub: "Tambahkan produk baru atau import dari Excel.", action: `<button class="btn btn-primary btn-sm mt-2" data-empty-add><span data-icon="plus" class="w-3.5 h-3.5"></span> Tambah Produk</button>` },
      });
      window.icons.hydrate(tableBox);
      tableBox.querySelectorAll("[data-edit]").forEach(b => b.onclick = () => openProductForm(products.find(p => p.id === Number(b.dataset.edit))));
      tableBox.querySelectorAll("[data-del]").forEach(b => b.onclick = () => deleteProduct(Number(b.dataset.del)));
      const ea = tableBox.querySelector("[data-empty-add]");
      if (ea) ea.onclick = openProductForm;
    }

    function thumb(p) {
      if (p.image_url || p.image) return `<img src="${p.image_url || p.image}" class="w-8 h-8 rounded-lg object-cover border border-ink-200 dark:border-ink-700" alt="" />`;
      return `<span class="w-8 h-8 rounded-lg flex items-center justify-center" style="background:${colorMap(p.unit_color)}1a;color:${colorMap(p.unit_color)}"><span data-icon="${unitIcon(p.unit_code)}" class="w-3.5 h-3.5"></span></span>`;
    }

    root.querySelectorAll("[data-unit]").forEach(b => b.onclick = () => {
      activeUnit = b.dataset.unit;
      root.querySelectorAll("[data-unit]").forEach(x => x.classList.toggle("active", x === b));
      render();
    });
    root.querySelector("[data-search]").addEventListener("input", debounce(e => { search = e.target.value.toLowerCase().trim(); render(); }, 180));
    root.querySelector("[data-add]").onclick = () => openProductForm();
    root.querySelector("[data-export]").onclick = async () => {
      try {
        const res = await apiCall("product_export_xlsx", {});
        ui.download(res.url); toast("Export Excel berhasil", "success");
      } catch (e) { toast(e.message, "error"); }
    };
    root.querySelector("[data-import]").onclick = () => openImportModal();

    render();

    async function openProductForm(existing) {
      const cats = categories;
      const unitOptions = units.map(u => ({ value: u.id, label: `${u.name}${u.no_code ? " (tanpa kode)" : ""}` }));
      const payload = existing || {};
      const unitDefault = payload.unit_id || (activeUnit !== "all" ? units.find(u => u.code === activeUnit)?.id : units[0]?.id);
      ui.formModal({
        title: existing ? "Ubah Produk / Jasa" : "Tambah Produk / Jasa", icon: "package", size: "lg",
        body: `<div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <div class="sm:col-span-2">${ui.input({ label: "Nama Produk / Jasa", name: "name", value: payload.name, placeholder: "mis. Buku Tulis 38 Lembar", required: true })}</div>
          <div>${ui.input({ label: "Unit Usaha", name: "unit_id", type: "select", options: unitOptions, value: unitDefault, attrs: "data-unit-select" })}</div>
          <div>${ui.input({ label: "Kategori", name: "category_id", type: "select", options: [{ value: "", label: "— Tanpa kategori —" }, ...cats.map(c => ({ value: c.id, label: `${c.name} (${c.unit_code})` }))], value: payload.category_id || "" })}</div>
          <div>${ui.input({ label: "Tipe", name: "type", type: "select", options: [{ value: "barang", label: "Barang fisik (punya stok)" }, { value: "jasa", label: "Jasa / layanan" }], value: payload.type || "barang" })}</div>
          <div>${ui.input({ label: "Satuan", name: "unit_label", value: payload.unit_label || "pcs", placeholder: "pcs / lembar / m²" })}</div>
          ${ui.moneyInput({ label: "Harga Modal (HPP)", name: "hpp", value: payload.hpp })}
          ${ui.moneyInput({ label: "Harga Jual", name: "price", value: payload.price })}
          <div>${ui.input({ label: "Stok Saat Ini", name: "stock", type: "number", value: payload.stock == null ? 0 : payload.stock, attrs: 'step="0.01" min="0"' })}</div>
          <div>${ui.input({ label: "Stok Minimum (peringatan)", name: "min_stock", type: "number", value: payload.min_stock == null ? 2 : payload.min_stock, attrs: 'step="0.01" min="0"' })}</div>
          <div class="sm:col-span-2 rounded-xl bg-ink-50 dark:bg-ink-800/60 border border-ink-200/70 dark:border-ink-700 px-3 py-2 flex items-center justify-between gap-2">
            <div class="text-[11px] text-ink-500 dark:text-ink-400"><span class="font-semibold text-ink-700 dark:text-ink-200">Kode otomatis</span> — dibuat otomatis dari unit usaha (rollover setelah 999 / 99)</div>
            <span class="font-mono text-[11.5px] font-bold text-brand-700 dark:text-brand-400" data-code-preview>${fmt.escape(payload.code || "—")}</span>
          </div>
          <div class="sm:col-span-2">${ui.input({ label: "Catatan (opsional)", name: "notes", type: "textarea", value: payload.notes, placeholder: "Keterangan tambahan, mis. spesifikasi bahan" })}</div>
        </div>`,
        okText: existing ? "Simpan Perubahan" : "Tambah Produk",
        onSubmit: async (data) => {
          data.id = existing ? existing.id : undefined;
          if (data.type === "jasa") data.stock = 0;
          const res = await apiCall("product_save", { product: data });
          await reloadProducts();
          toast(existing ? "Produk diperbarui" : `Produk ${res.product.code || ""} ditambahkan`, "success");
        },
        onMount: ({ wrap }) => {
          const unitSel = wrap.querySelector("[data-unit-select]");
          const preview = wrap.querySelector("[data-code-preview]");
          const update = async () => {
            try {
              const r = await apiCall("next_code", { unit_id: unitSel.value });
              preview.textContent = r.no_code ? "tanpa kode (listrik/pulsa)" : (r.code || "—");
            } catch (e) { preview.textContent = "—"; }
          };
          unitSel.addEventListener("change", update);
          if (!existing) update();
        },
      });
    }

    async function reloadProducts() {
      const res = await apiCall("products", {});
      products.splice(0, products.length, ...res.products);
      render();
      window.refreshHeaderData();
    }

    async function deleteProduct(id) {
      const p = products.find(x => x.id === id);
      const ok = await confirmDialog({
        title: "Hapus produk?", message: `"${p.name}" akan dihapus. Jika produk sudah dipakai transaksi, produk hanya dinonaktifkan.`,
        danger: true, okText: "Ya, hapus",
      });
      if (!ok) return;
      try {
        await apiCall("product_delete", { id });
        await reloadProducts();
        toast("Produk dihapus", "success");
      } catch (e) { toast(e.message, "error"); }
    }

    function openImportModal() {
      let excelData = null;
      window.modal({
        title: "Import Produk dari Excel", icon: "upload", size: "md",
        body: `<div class="space-y-3">
          <div class="rounded-xl border border-dashed border-ink-300 dark:border-ink-700 bg-ink-50/60 dark:bg-ink-800/40 p-5 text-center">
            <span data-icon="upload" class="w-8 h-8 mx-auto text-ink-400"></span>
            <p class="text-[12px] text-ink-600 dark:text-ink-300 mt-1.5">Pilih file Excel (.xlsx) berisi daftar produk</p>
            <input type="file" accept=".xlsx" class="hidden" data-file aria-label="Impor berkas Excel" />
            <button class="btn btn-sm mt-2" data-pick>Pilih File</button>
            <div class="text-[10.5px] text-ink-400 mt-2" data-file-name>Belum ada file dipilih</div>
          </div>
          <div class="text-[11px] text-ink-500 dark:text-ink-400">Butuh format kolom yang benar? <button class="link" data-template>Unduh template import</button></div>
          <div data-import-result></div>
        </div>`,
        okText: "Mulai Import",
        onSubmit: async ({ close }) => {
          if (!excelData) return toast("Pilih file Excel terlebih dahulu", "warn");
          try {
            const res = await apiCall("product_import", { data: excelData });
            window.toast(`${res.created} produk baru, ${res.updated} diperbarui${res.errors ? `, ${res.errors} gagal` : ""}`, res.errors ? "warn" : "success");
            await reloadProducts();
            close();
          } catch (e) { toast(e.message, "error"); }
        },
        onMount: ({ wrap }) => {
          const file = wrap.querySelector("[data-file]");
          const name = wrap.querySelector("[data-file-name]");
          wrap.querySelector("[data-pick]").onclick = () => file.click();
          wrap.querySelector("[data-template]").onclick = async () => {
            try { const r = await apiCall("product_import_template", {}); ui.download(r.url); } catch (e) { toast(e.message, "error"); }
          };
          file.onchange = () => {
            const f = file.files[0];
            if (!f) return;
            name.textContent = `${f.name} (${(f.size / 1024).toFixed(1)} KB)`;
            const reader = new FileReader();
            reader.onload = () => { excelData = reader.result; };
            reader.readAsDataURL(f);
          };
        },
      });
    }
  };

  // =====================================================================
  // KATEGORI & UNIT USAHA
  // =====================================================================
  P["/kategori"] = async function (params, ctx) {
    const root = ctx.root;
    root.innerHTML = ui.skeletonPage();
    const [{ units }, { categories }] = await Promise.all([apiCall("units", {}), apiCall("categories", {})]);
    window.app.units = units;

    root.innerHTML = `<div class="animate-slide-up space-y-4">
      ${ui.pageHeader({
        title: "Kategori & Unit Usaha", icon: "layers", breadcrumb: "Produk & Master Data",
        sub: "Aturan penomoran otomatis, kategori produk, dan akun pendapatan tiap unit usaha.",
        actions: `<button class="btn btn-primary btn-sm" data-add-cat><span data-icon="plus" class="w-3.5 h-3.5"></span> Tambah Kategori</button>`,
      })}
      <div class="grid grid-cols-1 xl:grid-cols-2 gap-3">
        <div class="space-y-3">
          <div class="grid grid-cols-1 sm:grid-cols-2 gap-3" data-units>
            ${units.map(u => `
              <div class="card p-4 relative overflow-hidden">
                <div class="absolute inset-y-0 left-0 w-1" style="background:${colorMap(u.color)}"></div>
                <div class="flex items-start justify-between">
                  <span class="w-9 h-9 rounded-xl flex items-center justify-center" style="background:${colorMap(u.color)}1a;color:${colorMap(u.color)}">
                    <span data-icon="${unitIcon(u.code)}" class="w-4 h-4"></span></span>
                  ${u.no_code ? ui.badge("Tanpa Kode", "gray") : ui.badge(`${u.prefix}-${"0".repeat(u.pad_width)}1`, "green")}
                </div>
                <div class="font-semibold text-[12.5px] mt-2.5 text-ink-900 dark:text-white">${fmt.escape(u.name)}</div>
                <div class="text-[10.5px] text-ink-400 mt-0.5">${u.product_count} produk · Akun ${fmt.escape(u.revenue_code)}</div>
                <div class="mt-2 rounded-lg bg-ink-50 dark:bg-ink-800/60 px-2 py-1.5 text-[10px] text-ink-500 dark:text-ink-400 font-mono">
                  ${u.no_code ? "tidak menggunakan kode barang" : `${u.prefix}-001 s/d ${u.prefix}-${"9".repeat(u.pad_width)}${u.pad_width === 2 ? " → " + u.prefix + "-001" : " → " + u.prefix + "-0001"}`}
                </div>
              </div>`).join("")}
          </div>
          <div class="card card-pad">
            <div class="flex items-start gap-2.5">
              <span data-icon="info" class="w-4 h-4 text-sky-500 shrink-0 mt-0.5"></span>
              <div class="text-[11.5px] text-ink-500 dark:text-ink-400 leading-relaxed">
                <span class="font-semibold text-ink-700 dark:text-ink-200">Aturan Auto-Rollover:</span>
                ATK-001–ATK-999 lalu ATK-0001 · PR-001–PR-999 lalu PR-0001 ·
                LB-01–LB-99 lalu LB-001 · CT-001–CT-999 lalu CT-0001.
                Pulsa dan pembayaran listrik dikecualikan.
              </div>
            </div>
          </div>
        </div>
        ${ui.card({
          title: "Daftar Kategori", icon: "tag", sub: `${categories.length} kategori`,
          body: `<div class="space-y-1.5 max-h-[560px] overflow-y-auto pr-1">
            ${categories.map(c => `
              <div class="flex items-center gap-2.5 rounded-xl border border-ink-200/70 dark:border-ink-800 px-3 py-2">
                <span class="w-1.5 h-1.5 rounded-full" style="background:${colorMap((units.find(u => u.code === c.unit_code) || {}).color)}"></span>
                <div class="min-w-0 flex-1">
                  <div class="text-[12px] font-medium truncate">${fmt.escape(c.name)}</div>
                  <div class="text-[10px] text-ink-400">${fmt.escape(c.unit_code)}</div>
                </div>
                <button class="icon-btn !w-7 !h-7" data-cat-del="${c.id}" aria-label="Hapus kategori ${fmt.escape(c.name)}" title="Hapus kategori"><span data-icon="trash" class="w-3.5 h-3.5"></span></button>
              </div>`).join("") || ui.empty({ icon: "tag", title: "Belum ada kategori" })}
          </div>`,
        })}
      </div>
    </div>`;

    root.querySelector("[data-add-cat]").onclick = () => {
      ui.formModal({
        title: "Tambah Kategori", icon: "tag",
        body: `${ui.input({ label: "Unit Usaha", name: "unit_id", type: "select", options: units.map(u => ({ value: u.id, label: u.name })), value: units[0]?.id })}
          ${ui.input({ label: "Nama Kategori", name: "name", placeholder: "mis. Buku & Agenda", required: true })}`,
        okText: "Tambah",
        onSubmit: async (data) => {
          await apiCall("category_save", data);
          toast("Kategori ditambahkan", "success");
          reRender(route);
        },
      });
    };
    root.querySelectorAll("[data-cat-del]").forEach(b => b.onclick = async () => {
      const ok = await confirmDialog({ title: "Hapus kategori?", message: "Produk dalam kategori ini akan menjadi tanpa kategori.", danger: true });
      if (!ok) return;
      await apiCall("category_delete", { id: Number(b.dataset.catDel) });
      toast("Kategori dihapus", "success");
      reRender(route);
    });
  };

  /* Ikon khas per unit usaha — supaya ATK, Fotocopy, Laminating, Banner,
     Listrik, dan Pulsa langsung dikenali dari bentuk ikon, bukan warna saja. */
  function unitIcon(code) {
    return {
      ATK: "atk", FOTOCPY: "fotocopy", LAMINATING: "laminating",
      BANNER: "banner", LISTRIK: "listrik", PULSA: "pulsa",
    }[code] || "box";
  }
  window.unitIcon = unitIcon;

  // =====================================================================
  // PELANGGAN (BON / PEMDES)
  // =====================================================================
  P["/pelanggan"] = async function (params, ctx) {
    const root = ctx.root;
    root.innerHTML = ui.skeletonPage();
    const { customers } = await apiCall("customers", {});
    const totalPiutang = customers.reduce((a, c) => a + (c.piutang || 0), 0);

    root.innerHTML = `<div class="animate-slide-up space-y-4">
      ${ui.pageHeader({
        title: "Pelanggan Bon & Pemdes", icon: "users", breadcrumb: "Produk & Master Data",
        sub: "Database pelanggan yang dapat bertransaksi BON dan ditagih melalui invoice bulanan.",
        actions: `<button class="btn btn-primary btn-sm" data-add><span data-icon="plus" class="w-3.5 h-3.5"></span> Tambah Pelanggan</button>`,
      })}
      <div class="grid grid-cols-2 sm:grid-cols-4 gap-3">
        ${ui.kpi({ label: "Total Pelanggan", value: customers.length, icon: "users", tone: "blue", accent: "bg-sky-500" })}
        ${ui.kpi({ label: "Pelanggan BON", value: customers.filter(c => c.type !== "umum").length, icon: "file-text", tone: "sun", accent: "bg-sun-500" })}
        ${ui.kpi({ label: "Total Piutang", value: fmt.rp(totalPiutang), icon: "coins", tone: "rose", accent: "bg-rose-500" })}
        ${ui.kpi({ label: "Pelanggan Pemdes", value: customers.filter(c => c.type === "pemdes").length, icon: "building", tone: "sky", accent: "bg-sky-500" })}
      </div>
      ${ui.card({
        title: "Daftar Pelanggan", icon: "users", pad: false,
        actions: `<div class="relative"><span class="absolute left-2.5 top-1/2 -translate-y-1/2 text-ink-400 w-3.5 h-3.5" data-icon="search"></span>
          <input class="input input-sm pl-8 w-[190px]" placeholder="Cari pelanggan…" data-search /></div>`,
        body: `<div data-table class="mt-1"></div>`,
      })}
    </div>`;

    function typeBadge(t) {
      return { pemdes: ui.badge("PEMDES", "violet", "building"), sekolah: ui.badge("SEKOLAH", "blue", "building"), umum: ui.badge("UMUM", "gray") }[t] || ui.badge(t, "gray");
    }
    function render(list) {
      root.querySelector("[data-table]").innerHTML = ui.table({
        compact: true,
        columns: [
          { label: "Pelanggan", render: c => `<div class="flex items-center gap-2.5">${ui.avatar(c.name, "w-8 h-8 text-[10px]")}
            <div class="min-w-0"><div class="font-semibold text-[12px] truncate max-w-[220px]">${fmt.escape(c.name)}</div>
            <div class="text-[10.5px] text-ink-400 truncate max-w-[220px]">${fmt.escape(c.up || c.address || "-")}</div></div></div>` },
          { label: "Tipe", render: c => typeBadge(c.type) },
          { label: "Alamat", cls: "hidden lg:table-cell", render: c => `<span class="text-[11.5px] text-ink-500 dark:text-ink-400 truncate block max-w-[280px]">${fmt.escape(c.address || "-")}</span>` },
          { label: "Telepon", cls: "hidden md:table-cell", render: c => `<span class="text-[11.5px] num">${fmt.escape(c.phone || "-")}</span>` },
          { label: "Transaksi", cls: "text-center hidden sm:table-cell", render: c => `<span class="num text-[11.5px]">${c.sale_count || 0}</span>` },
          { label: "Piutang", cls: "text-right", render: c => c.piutang ? `<span class="num font-semibold text-[12px] text-sun-600 dark:text-sun-400">${fmt.rp(c.piutang)}</span>` : `<span class="text-[11px] text-ink-400">Lunas</span>` },
          { label: "", cls: "w-24 text-right", render: c => `<div class="flex justify-end gap-1">
            <button class="icon-btn !w-7 !h-7" data-edit="${c.id}" aria-label="Ubah data" title="Ubah"><span data-icon="edit" class="w-3.5 h-3.5"></span></button>
            <button class="icon-btn !w-7 !h-7 hover:!bg-rose-50 hover:!text-rose-600 dark:hover:!bg-rose-950/50" data-del="${c.id}" aria-label="Hapus data" title="Hapus"><span data-icon="trash" class="w-3.5 h-3.5"></span></button></div>` },
        ],
        rows: list,
        emptyOpts: { icon: "users", title: "Belum ada pelanggan" },
      });
      window.icons.hydrate(root);
      root.querySelectorAll("[data-edit]").forEach(b => b.onclick = () => form(customers.find(c => c.id === Number(b.dataset.edit))));
      root.querySelectorAll("[data-del]").forEach(b => b.onclick = () => remove(Number(b.dataset.del)));
    }

    function form(c) {
      c = c || {};
      ui.formModal({
        title: c.id ? "Ubah Pelanggan" : "Tambah Pelanggan", icon: "users", size: "lg",
        body: `<div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <div class="sm:col-span-2">${ui.input({ label: "Nama Pelanggan / Instansi", name: "name", value: c.name, required: true })}</div>
          <div>${ui.input({ label: "Tipe Pelanggan", name: "type", type: "select", options: [{ value: "pemdes", label: "Pemerintah Desa" }, { value: "sekolah", label: "Sekolah / Instansi" }, { value: "umum", label: "Umum (tidak bisa BON)" }, { value: "lainnya", label: "Lainnya" }], value: c.type || "lainnya" })}</div>
          <div>${ui.input({ label: "UP (Unit Pengguna)", name: "up", value: c.up, placeholder: "mis. Sekretariat Desa" })}</div>
          <div class="sm:col-span-2">${ui.input({ label: "Alamat", name: "address", type: "textarea", value: c.address, placeholder: "Alamat lengkap untuk invoice" })}</div>
          <div>${ui.input({ label: "Telepon", name: "phone", value: c.phone })}</div>
          <div>${ui.input({ label: "Email", name: "email", value: c.email })}</div>
          <div class="sm:col-span-2">${ui.input({ label: "Catatan", name: "notes", value: c.notes })}</div>
        </div>`,
        okText: c.id ? "Simpan" : "Tambah",
        onSubmit: async (data) => {
          data.id = c.id;
          await apiCall("customer_save", { customer: data });
          toast("Pelanggan tersimpan", "success");
          reRender(route);
        },
      });
    }
    async function remove(id) {
      const ok = await confirmDialog({ title: "Hapus pelanggan?", message: "Data pelanggan akan dihapus (dinonaktifkan bila punya riwayat transaksi).", danger: true });
      if (!ok) return;
      try { await apiCall("customer_delete", { id }); toast("Pelanggan dihapus", "success"); reRender(route); }
      catch (e) { toast(e.message, "error"); }
    }
    root.querySelector("[data-add]").onclick = () => form();
    root.querySelector("[data-search]").addEventListener("input", debounce(e => {
      const q = e.target.value.toLowerCase();
      render(customers.filter(c => c.name.toLowerCase().includes(q) || (c.up || "").toLowerCase().includes(q)));
    }, 150));
    render(customers);
  };

  // =====================================================================
  // PELANGGAN PLN
  // =====================================================================
  P["/pln"] = async function (params, ctx) {
    const root = ctx.root;
    root.innerHTML = ui.skeletonPage();
    const { customers } = await apiCall("pln_customers", {});

    root.innerHTML = `<div class="animate-slide-up space-y-4">
      ${ui.pageHeader({
        title: "Pelanggan Listrik PLN", icon: "zap", breadcrumb: "Produk & Master Data",
        sub: "Database IDPEL agar kasir tidak perlu mengetik ulang setiap bulan.",
        actions: `<button class="btn btn-primary btn-sm" data-add><span data-icon="plus" class="w-3.5 h-3.5"></span> Tambah IDPEL</button>`,
      })}
      <div class="grid grid-cols-2 sm:grid-cols-4 gap-3">
        ${ui.kpi({ label: "Total Pelanggan PLN", value: customers.length, icon: "users", tone: "blue", accent: "bg-sky-500" })}
        ${ui.kpi({ label: "Bertarif R1", value: customers.filter(c => (c.tarif || "").startsWith("R1")).length, icon: "zap", tone: "sun", accent: "bg-sun-500" })}
        ${ui.kpi({ label: "Bisnis / Instansi", value: customers.filter(c => /^[BU]/.test(c.tarif || "")).length, icon: "building", tone: "sky", accent: "bg-sky-500" })}
        ${ui.kpi({ label: "Admin + Layanan", value: fmt.rp((S().admin_bank_listrik || 0) + (S().biaya_layanan_listrik || 0)), icon: "coins", tone: "green", accent: "bg-brand-500", foot: "<span>dari Pengaturan</span>" })}
      </div>
      ${ui.card({
        title: "Daftar IDPEL", icon: "zap", pad: false,
        actions: `<div class="relative"><span class="absolute left-2.5 top-1/2 -translate-y-1/2 text-ink-400 w-3.5 h-3.5" data-icon="search"></span>
          <input class="input input-sm pl-8 w-[200px]" placeholder="Cari IDPEL / nama…" data-search /></div>`,
        body: `<div data-table class="mt-1"></div>`,
      })}
    </div>`;

    function render(list) {
      root.querySelector("[data-table]").innerHTML = ui.table({
        compact: true,
        columns: [
          { label: "IDPEL", render: c => `<span class="font-mono text-[11.5px] font-semibold bg-ink-100 dark:bg-ink-800 px-1.5 py-0.5 rounded">${fmt.escape(c.idpel)}</span>` },
          { label: "Nama Pelanggan", render: c => `<div class="font-semibold text-[12px]">${fmt.escape(c.name)}</div>` },
          { label: "Tarif / Daya", render: c => `<span class="text-[11.5px]">${fmt.escape(c.tarif || "-")} <span class="text-ink-400">/ ${fmt.escape(c.daya || "-")}</span></span>` },
          { label: "Alamat", cls: "hidden lg:table-cell", render: c => `<span class="text-[11.5px] text-ink-500 dark:text-ink-400 truncate block max-w-[300px]">${fmt.escape(c.address || "-")}</span>` },
          { label: "Tagihan Terakhir", cls: "text-right hidden md:table-cell", render: c => c.last ? `<div><div class="num text-[11.5px] font-semibold">${fmt.rp(c.last.total)}</div><div class="text-[10px] text-ink-400">${fmt.dateShort(c.last.date)}</div></div>` : `<span class="text-[11px] text-ink-400">—</span>` },
          { label: "", cls: "w-24 text-right", render: c => `<div class="flex justify-end gap-1">
            <button class="icon-btn !w-7 !h-7" data-edit="${c.id}" aria-label="Ubah data" title="Ubah"><span data-icon="edit" class="w-3.5 h-3.5"></span></button>
            <button class="icon-btn !w-7 !h-7 hover:!bg-rose-50 hover:!text-rose-600 dark:hover:!bg-rose-950/50" data-del="${c.id}" aria-label="Hapus data" title="Hapus"><span data-icon="trash" class="w-3.5 h-3.5"></span></button></div>` },
        ],
        rows: list,
        emptyOpts: { icon: "zap", title: "Belum ada pelanggan PLN" },
      });
      window.icons.hydrate(root);
      root.querySelectorAll("[data-edit]").forEach(b => b.onclick = () => form(customers.find(c => c.id === Number(b.dataset.edit))));
      root.querySelectorAll("[data-del]").forEach(b => b.onclick = async () => {
        const ok = await confirmDialog({ title: "Hapus IDPEL?", message: "Data pelanggan PLN akan dihapus.", danger: true });
        if (!ok) return;
        await apiCall("pln_delete", { id: Number(b.dataset.del) });
        toast("Pelanggan PLN dihapus", "success");
        reRender(route);
      });
    }

    function form(c) {
      c = c || {};
      ui.formModal({
        title: c.id ? "Ubah Pelanggan PLN" : "Tambah Pelanggan PLN", icon: "zap", size: "lg",
        body: `<div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <div>${ui.input({ label: "IDPEL / Nomor Meter", name: "idpel", value: c.idpel, required: true, placeholder: "12 digit" })}</div>
          <div>${ui.input({ label: "Nama Pelanggan", name: "name", value: c.name, required: true })}</div>
          <div>${ui.input({ label: "Tarif", name: "tarif", value: c.tarif, placeholder: "R1MT / R1M / B2" })}</div>
          <div>${ui.input({ label: "Daya", name: "daya", value: c.daya, placeholder: "900 VA / 1300 VA" })}</div>
          <div class="sm:col-span-2">${ui.input({ label: "Alamat", name: "address", type: "textarea", value: c.address })}</div>
          <div class="sm:col-span-2">${ui.input({ label: "Catatan", name: "notes", value: c.notes })}</div>
        </div>`,
        okText: c.id ? "Simpan" : "Tambah",
        onSubmit: async (data) => {
          data.id = c.id;
          await apiCall("pln_save", { customer: data });
          toast("Data pelanggan PLN tersimpan", "success");
          reRender(route);
        },
      });
    }
    root.querySelector("[data-add]").onclick = () => form();
    root.querySelector("[data-search]").addEventListener("input", debounce(e => {
      const q = e.target.value.toLowerCase();
      render(customers.filter(c => c.idpel.includes(q) || c.name.toLowerCase().includes(q)));
    }, 150));
    render(customers);
  };
})();
