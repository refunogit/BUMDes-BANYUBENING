/* pages2.js — riwayat, piutang & invoice, kas, laporan, pengaturan */
(function () {
  "use strict";
  window.PAGES = window.PAGES || {};
  const P = window.PAGES;
  const ui = window.ui;
  const S = () => window.app.settings || {};

  // =====================================================================
  // RIWAYAT PENJUALAN
  // =====================================================================
  P["/riwayat"] = async function (params, ctx) {
    const root = ctx.root;
    root.innerHTML = ui.skeletonPage();
    let filter = { date_from: fmt.today(), date_to: fmt.today(), payment: "", q: "", limit: 25, offset: 0 };

    root.innerHTML = `<div class="animate-slide-up space-y-4">
      ${ui.pageHeader({
        title: "Riwayat Penjualan", icon: "history", breadcrumb: "Transaksi & Riwayat",
        sub: "Semua transaksi kasir: tunai, QRIS, dan BON. Klik untuk detail & cetak ulang struk.",
        actions: `<button class="btn btn-sm" data-export-xlsx><span data-icon="file-spreadsheet" class="w-3.5 h-3.5"></span> Rekap Excel</button>
          <button class="btn btn-primary btn-sm" data-go-kasir><span data-icon="cart" class="w-3.5 h-3.5"></span> Transaksi Baru</button>`,
      })}
      <div class="card p-3.5 space-y-3">
        ${ui.periodBar({ active: "today", from: fmt.today(), to: fmt.today() })}
        <div class="flex flex-wrap items-center gap-2">
          <div class="relative flex-1 min-w-[200px] max-w-[320px]">
            <span class="absolute left-2.5 top-1/2 -translate-y-1/2 text-ink-400 w-3.5 h-3.5" data-icon="search"></span>
            <input class="input input-sm pl-8" placeholder="Cari nomor nota / pelanggan…" data-search />
          </div>
          <select class="input input-sm w-[150px]" data-payment aria-label="Filter metode pembayaran">
            <option value="">Semua metode</option><option value="tunai">Tunai</option><option value="qris">QRIS</option><option value="bon">Bon / Piutang</option>
          </select>
          <div class="flex-1"></div>
          <div id="sales-summary" class="flex items-center gap-3 text-[11px] text-ink-500"></div>
        </div>
      </div>
      <div class="card overflow-hidden">
        <div data-table></div>
        <div class="px-4 py-3 border-t border-ink-200/80 dark:border-ink-800 flex items-center justify-between" data-pagination></div>
      </div>
    </div>`;

    let current = { sales: [], total: 0 };
    async function load() {
      const res = await apiCall("sales", { date_from: filter.date_from, date_to: filter.date_to, payment: filter.payment || undefined, q: filter.q || undefined, limit: filter.limit, offset: filter.offset });
      current = res;
      renderTable(res);
    }

    function renderTable(res) {
      const sum = res.summary || {};
      root.querySelector("#sales-summary").innerHTML = `
        <span>${res.total} transaksi</span><span class="w-px h-3 bg-ink-200 dark:bg-ink-700"></span>
        <span>Total <b class="num text-ink-700 dark:text-ink-200">${fmt.rp(sum.total)}</b></span>
        <span class="w-px h-3 bg-ink-200 dark:bg-ink-700"></span>
        <span>Omzet <b class="num text-brand-600 dark:text-brand-400">${fmt.rp(sum.omzet)}</b></span>`;
      root.querySelector("[data-table]").innerHTML = ui.table({
        compact: true,
        columns: [
          { label: "Waktu", render: r => `<div><div class="text-[11.5px] font-medium">${fmt.dateShort(r.biz_date)}</div><div class="text-[10px] text-ink-400 num">${fmt.time(r.date)}</div></div>` },
          { label: "No. Nota", render: r => `<div><div class="font-mono text-[11px] font-semibold">${fmt.escape(r.number)}</div>
            ${r.voided ? ui.badge("DIBATALKAN", "gray") : r.off_hours ? `<span class="badge badge-amber !text-[8.5px] !py-0">Luar Jam</span>` : ""}</div>` },
          { label: "Pelanggan", cls: "hidden md:table-cell", render: r => `<span class="text-[11.5px] truncate block max-w-[180px]">${fmt.escape(r.customer_name || "Umum")}</span>` },
          { label: "Item", cls: "text-center hidden sm:table-cell", render: r => `<span class="num text-[11px]">${r.item_count}</span>` },
          { label: "Metode", render: r => r.voided ? ui.badge("Batal", "gray") : ui.payBadge(r.payment) },
          { label: "Total", cls: "text-right", render: r => `<div class="num font-semibold text-[12px] ${r.voided ? "line-through text-ink-400" : ""}">${fmt.rp(r.total)}</div>
            <div class="text-[9.5px] text-ink-400">Omzet ${fmt.rp(r.omzet)}</div>` },
          { label: "", cls: "w-28 text-right", render: r => `<div class="flex justify-end gap-1">
            <button class="icon-btn !w-7 !h-7" data-detail="${r.id}" title="Detail"><span data-icon="eye" class="w-3.5 h-3.5"></span></button>
            <button class="icon-btn !w-7 !h-7" data-receipt="${r.id}" title="Struk"><span data-icon="printer" class="w-3.5 h-3.5"></span></button>
            ${!r.voided ? `<button class="icon-btn !w-7 !h-7 hover:!bg-rose-50 hover:!text-rose-600 dark:hover:!bg-rose-950/50" data-void="${r.id}" title="Batalkan"><span data-icon="x" class="w-3.5 h-3.5"></span></button>` : ""}
          </div>` },
        ],
        rows: res.sales,
        emptyOpts: { icon: "receipt", title: "Tidak ada transaksi", sub: "Ubah rentang tanggal atau mulai transaksi baru." },
      });
      window.icons.hydrate(root);
      root.querySelectorAll("[data-detail]").forEach(b => b.onclick = () => showDetail(Number(b.dataset.detail)));
      root.querySelectorAll("[data-receipt]").forEach(b => b.onclick = () => window.showReceiptPreview(Number(b.dataset.receipt)));
      root.querySelectorAll("[data-void]").forEach(b => b.onclick = () => voidSale(Number(b.dataset.void)));
      const pages = Math.ceil(res.total / filter.limit) || 1;
      const pageNo = Math.floor(filter.offset / filter.limit) + 1;
      root.querySelector("[data-pagination]").innerHTML = `
        <div class="text-[11px] text-ink-400">Halaman ${pageNo} dari ${pages}</div>
        <div class="flex gap-1.5">
          <button class="btn btn-sm" data-prev ${filter.offset <= 0 ? "disabled" : ""}><span data-icon="chevron-left" class="w-3.5 h-3.5"></span> Sebelumnya</button>
          <button class="btn btn-sm" data-next ${filter.offset + filter.limit >= res.total ? "disabled" : ""}>Berikutnya <span data-icon="chevron-right" class="w-3.5 h-3.5"></span></button>
        </div>`;
      window.icons.hydrate(root.querySelector("[data-pagination]"));
      root.querySelector("[data-prev]").onclick = () => { filter.offset = Math.max(0, filter.offset - filter.limit); load(); };
      root.querySelector("[data-next]").onclick = () => { filter.offset += filter.limit; load(); };
    }

    async function showDetail(id) {
      try {
        const { sale } = await apiCall("sale_get", { id });
        window.modal({
          title: `Detail Transaksi ${sale.number}`, icon: "receipt", size: "lg", footer: false,
          body: `<div class="space-y-3">
            <div class="grid grid-cols-2 sm:grid-cols-4 gap-2">
              ${[["Tanggal", fmt.date(sale.date)], ["Kasir", sale.cashier || "-"], ["Pelanggan", sale.customer_name || "Umum"], ["Metode", sale.status_label]]
                .map(([l, v]) => `<div class="rounded-lg bg-ink-50 dark:bg-ink-800/60 px-2.5 py-1.5"><div class="text-[9.5px] uppercase text-ink-400">${l}</div><div class="text-[11.5px] font-semibold mt-0.5">${fmt.escape(v)}</div></div>`).join("")}
            </div>
            <div class="table-wrap rounded-xl border border-ink-200 dark:border-ink-800">
              <table class="tbl tbl-compact">
                <thead><tr><th>Item</th><th class="text-center">Qty</th><th class="text-right">Harga</th><th class="text-right">Subtotal</th></tr></thead>
                <tbody>${sale.items.map(i => `<tr><td><div class="text-[11.5px] font-medium">${fmt.escape(i.name)}</div><div class="text-[10px] text-ink-400 font-mono">${fmt.escape(i.code || "-")}</div></td>
                  <td class="text-center num text-[11.5px]">${fmt.qty(i.qty)} ${fmt.escape(i.unit_label || "")}</td>
                  <td class="text-right num text-[11.5px]">${fmt.rp(i.price)}</td>
                  <td class="text-right num text-[11.5px] font-semibold">${fmt.rp(i.subtotal)}</td></tr>`).join("")}</tbody>
              </table></div>
            <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div class="rounded-xl border border-ink-200 dark:border-ink-800 p-3 space-y-1 text-[11.5px]">
                ${[["Subtotal", sale.subtotal], ["Diskon", -sale.discount], ["Pembulatan", sale.rounding], ["Total", sale.total], ["Dibayar", sale.paid], ["Kembalian", sale.change]]
                  .map(([l, v], i) => `<div class="flex justify-between ${i === 3 ? "font-bold text-[13px] pt-1 border-t border-ink-200 dark:border-ink-700" : "text-ink-500"}"><span>${l}</span><span class="num">${fmt.rp(v)}</span></div>`).join("")}
              </div>
              <div class="rounded-xl border border-ink-200 dark:border-ink-800 p-3">
                <div class="text-[10px] uppercase font-semibold text-ink-400 mb-1.5">Jurnal Otomatis</div>
                <div class="space-y-1">${(sale.journal || []).map(j => `<div class="flex items-center justify-between text-[10.5px]">
                  <span class="truncate ${j.debit ? "text-ink-700 dark:text-ink-200" : "text-ink-500 pl-2"}">${j.debit ? "Dr" : "Cr"} ${fmt.escape(j.name)}</span>
                  <span class="num shrink-0 ml-2">${fmt.rp(j.debit || j.credit)}</span></div>`).join("")}</div>
              </div>
            </div>
            ${sale.receivable ? `<div class="rounded-xl bg-sun-50 dark:bg-sun-950/30 border border-sun-200 dark:border-sun-900 px-3 py-2 text-[11.5px]">
              Piutang: ${fmt.rp(sale.receivable.amount - sale.receivable.paid_total)} · jatuh tempo ${fmt.dateShort(sale.receivable.due_date)} · status ${sale.receivable.status}</div>` : ""}
            ${sale.voided ? `<div class="rounded-xl bg-ink-100 dark:bg-ink-800 px-3 py-2 text-[11.5px] text-ink-600 dark:text-ink-300">Dibatalkan: ${fmt.escape(sale.void_reason || "")}</div>` : ""}
            <div class="flex gap-2 justify-end">
              <button class="btn btn-sm" data-print><span data-icon="printer" class="w-3.5 h-3.5"></span> Cetak Struk</button>
              <button class="btn btn-sm" data-preview><span data-icon="eye" class="w-3.5 h-3.5"></span> Pratinjau</button>
            </div>
          </div>`,
          onMount: ({ wrap, close }) => {
            wrap.querySelectorAll("[data-close]").forEach(b => b.onclick = close);
            wrap.querySelector("[data-preview]").onclick = () => { close(); window.showReceiptPreview(id); };
            wrap.querySelector("[data-print]").onclick = async () => { try { await apiCall("sale_print", { id }); toast("Dikirim ke printer", "success"); } catch (e) { toast(e.message, "error"); } };
          },
        });
      } catch (e) { toast(e.message, "error"); }
    }

    async function voidSale(id) {
      let reason = "Dibatalkan kasir";
      const ok = await new Promise(resolve => {
        const m = window.modal({
          title: "Batalkan Transaksi", icon: "alert-triangle", size: "sm",
          body: `<div class="space-y-3"><p class="text-[12px] text-ink-500">Pembatalan akan membuat jurnal balik otomatis dan mengembalikan stok. Tindakan ini tercatat di audit log.</p>
            ${ui.input({ label: "Alasan pembatalan", name: "reason", value: "Salah input", attrs: 'data-reason' })}</div>`,
          okText: "Ya, batalkan", dismissible: true,
          onSubmit: ({ wrap, close }) => {
            reason = wrap.querySelector("[data-reason]").value || reason;
            window.PAGES && resolve(true);
            close();
          },
        });
      });
      if (!ok) return;
      try { await apiCall("sale_void", { id, reason }); toast("Transaksi dibatalkan", "success"); load(); window.refreshHeaderData(); }
      catch (e) { toast(e.message, "error"); }
    }

    root.querySelector("[data-go-kasir]").onclick = () => go("#/kasir");
    root.querySelector("[data-search]").addEventListener("input", debounce(e => { filter.q = e.target.value.trim(); filter.offset = 0; load(); }, 250));
    root.querySelector("[data-payment]").onchange = e => { filter.payment = e.target.value; filter.offset = 0; load(); };
    root.querySelector("[data-export-xlsx]").onclick = async () => {
      try {
        const res = await apiCall("report_export", { kind: "rekap_penjualan", format: "xlsx", date_from: filter.date_from, date_to: filter.date_to });
        ui.download(res.url); toast("Rekap Excel diunduh", "success");
      } catch (e) { toast(e.message, "error"); }
    };
    ui.bindPeriodBar(root, (from, to) => { filter.date_from = from; filter.date_to = to; filter.offset = 0; load(); });
    load();
  };

  // =====================================================================
  // PIUTANG, INVOICE & PELANGGAN
  // =====================================================================
  P["/piutang"] = async function (params, ctx) {
    const root = ctx.root;
    root.innerHTML = ui.skeletonPage();
    let tab = params.tab || "piutang";
    let data = { receivables: [], summary: {}, by_customer: [] };
    let invoices = { invoices: [], summary: {} };

    async function loadAll() {
      const [r, i] = await Promise.all([
        apiCall("receivables", { status: "BELUM_LUNAS,SEBAGIAN" }),
        apiCall("invoices", {}),
      ]);
      data = r; invoices = i;
    }
    await loadAll();
    window.app.customersCache = window.app.customersCache || (await apiCall("customers", {})).customers;

    root.innerHTML = `<div class="animate-slide-up space-y-4">
      ${ui.pageHeader({
        title: "Buku Piutang & Invoice", icon: "file-text", breadcrumb: "Transaksi & Riwayat",
        sub: "Rekap bon pelanggan, pelunasan piutang, dan penerbitan invoice tagihan Pemdes (F4).",
        actions: `<button class="btn btn-sm" data-new-invoice><span data-icon="plus" class="w-3.5 h-3.5"></span> Buat Invoice Pemdes</button>
          <button class="btn btn-primary btn-sm" data-pay-piutang><span data-icon="banknote" class="w-3.5 h-3.5"></span> Terima Pembayaran</button>`,
      })}
      <div class="grid grid-cols-2 lg:grid-cols-4 gap-3">
        ${ui.kpi({ label: "Total Piutang", value: fmt.rp(data.summary.remaining), icon: "coins", tone: "rose", accent: "bg-rose-500", foot: `<span>${data.summary.count || 0} tagihan belum lunas</span>` })}
        ${ui.kpi({ label: "Sudah Terbayar", value: fmt.rp(data.summary.paid), icon: "check-circle", tone: "green", accent: "bg-brand-500" })}
        ${ui.kpi({ label: "Lewat Jatuh Tempo", value: data.summary.overdue || 0, icon: "clock", tone: "sun", accent: "bg-sun-500", foot: "<span>tagihan perlu ditagih</span>" })}
        ${ui.kpi({ label: "Total Invoice", value: fmt.rp(invoices.summary.balance), icon: "file-text", tone: "sky", accent: "bg-sky-500", foot: `<span>${invoices.invoices.length} invoice · sisa tagihan</span>` })}
      </div>

      <div class="flex items-center gap-1.5">
        <button class="tab ${tab === "piutang" ? "active" : ""}" data-tab="piutang">Piutang / Bon</button>
        <button class="tab ${tab === "invoice" ? "active" : ""}" data-tab="invoice">Invoice Pemdes</button>
        <button class="tab ${tab === "bayar" ? "active" : ""}" data-tab="bayar">Riwayat Pembayaran</button>
      </div>
      <div data-content></div>
    </div>`;

    function renderTab() {
      root.querySelectorAll("[data-tab]").forEach(b => b.classList.toggle("active", b.dataset.tab === tab));
      const box = root.querySelector("[data-content]");
      if (tab === "piutang") box.innerHTML = renderPiutang();
      else if (tab === "invoice") box.innerHTML = renderInvoices();
      else return renderPayments(box);
      window.icons.hydrate(box);
      if (tab === "piutang") {
        box.querySelectorAll("[data-pay]").forEach(b => b.onclick = () => openPay(Number(b.dataset.pay)));
        box.querySelectorAll("[data-detail-rec]").forEach(b => b.onclick = () => recDetail(Number(b.dataset.detailRec)));
      } else if (tab === "invoice") {
        box.querySelectorAll("[data-invoice]").forEach(b => b.onclick = () => openInvoiceEditor(Number(b.dataset.invoice)));
        box.querySelectorAll("[data-del-inv]").forEach(b => b.onclick = () => deleteInvoice(Number(b.dataset.delInv)));
        box.querySelectorAll("[data-pdf]").forEach(b => b.onclick = async () => {
          try { const r = await apiCall("invoice_pdf", { id: Number(b.dataset.pdf) }); toast("PDF invoice dibuat", "success"); ui.download(r.url); }
          catch (e) { toast(e.message, "error"); }
        });
      }
    }

    function renderPiutang() {
      const byCust = data.by_customer || [];
      return `<div class="space-y-3">
        ${byCust.length ? `<div class="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-3">
          ${byCust.map(c => `<div class="card p-3.5">
            <div class="flex items-center gap-2.5">
              ${ui.avatar(c.name, "w-9 h-9 text-[11px]")}
              <div class="min-w-0 flex-1"><div class="text-[12.5px] font-semibold truncate">${fmt.escape(c.name)}</div>
              <div class="text-[10px] text-ink-400">${c.n} tagihan · ${c.type === "pemdes" ? "Pemdes" : c.type}</div></div>
              <button class="btn btn-xs btn-primary" data-invoice-cust="${c.id}">Tagih</button>
            </div>
            <div class="mt-2.5 flex items-baseline justify-between">
              <span class="text-[10px] uppercase text-ink-400">Sisa piutang</span>
              <span class="text-[16px] font-bold num text-sun-600 dark:text-sun-400">${fmt.rp(c.remaining)}</span>
            </div>
          </div>`).join("")}
        </div>` : ""}
        ${ui.card({
          title: "Daftar Piutang / Bon", icon: "file-text", pad: false, sub: "Tagihan BON yang belum lunas",
          body: `<div class="mt-1">${ui.table({
            compact: true,
            columns: [
              { label: "No. Nota", render: r => `<span class="font-mono text-[11px] font-semibold">${fmt.escape(r.sale_number || `#${r.id}`)}</span>` },
              { label: "Pelanggan", render: r => `<div class="text-[11.5px] font-medium">${fmt.escape(r.customer_name)}</div><div class="text-[10px] text-ink-400">${fmt.dateShort(r.sale_date)}</div>` },
              { label: "Jatuh Tempo", cls: "hidden sm:table-cell", render: r => {
                const late = r.due_date && r.due_date < fmt.today();
                return `<span class="text-[11px] ${late ? "text-rose-600 font-semibold" : "text-ink-500"}">${fmt.dateShort(r.due_date)}</span>${late ? `<div class="text-[9px] text-rose-500">lewat tempo</div>` : ""}`;
              }},
              { label: "Jumlah", cls: "text-right", render: r => `<span class="num text-[11.5px]">${fmt.rp(r.amount)}</span>` },
              { label: "Sisa", cls: "text-right", render: r => `<span class="num font-bold text-[12px] text-sun-600 dark:text-sun-400">${fmt.rp(r.remaining)}</span>` },
              { label: "Status", render: r => r.status === "LUNAS" ? ui.badge("LUNAS", "green") : r.status === "SEBAGIAN" ? ui.badge("SEBAGIAN", "blue") : ui.badge("BELUM LUNAS", "amber") },
              { label: "", cls: "w-24 text-right", render: r => `<div class="flex justify-end gap-1">
                <button class="icon-btn !w-7 !h-7" data-pay="${r.id}" title="Terima bayar"><span data-icon="banknote" class="w-3.5 h-3.5"></span></button>
                <button class="icon-btn !w-7 !h-7" data-detail-rec="${r.id}" aria-label="Lihat detail piutang" title="Lihat detail"><span data-icon="eye" class="w-3.5 h-3.5"></span></button></div>` },
            ],
            rows: data.receivables,
            emptyOpts: { icon: "check-circle", title: "Tidak ada piutang", sub: "Semua tagihan BON sudah lunas." },
          })}</div>`,
        })}
      </div>`;
    }

    function renderInvoices() {
      return ui.card({
        title: "Invoice Tagihan", icon: "file-text", pad: false, sub: `${invoices.invoices.length} invoice · format cetak F4 215 × 330 mm`,
        body: `<div class="mt-1">${ui.table({
          compact: true,
          columns: [
            { label: "No. Invoice", render: r => `<div><span class="font-mono text-[11px] font-semibold">${fmt.escape(r.number)}</span>
              <div class="text-[10px] text-ink-400">${fmt.dateShort(r.date)} · jatuh tempo ${fmt.dateShort(r.due_date)}</div></div>` },
            { label: "Tagihan Untuk", render: r => `<div class="text-[11.5px] font-medium truncate max-w-[200px]">${fmt.escape(r.recipient)}</div><div class="text-[10px] text-ink-400 truncate max-w-[200px]">${fmt.escape(r.up || "")}</div>` },
            { label: "Total", cls: "text-right", render: r => `<span class="num text-[11.5px]">${fmt.rp(r.total)}</span>` },
            { label: "Sisa", cls: "text-right", render: r => `<span class="num font-semibold text-[11.5px] ${r.balance > 0 ? "text-sun-600 dark:text-sun-400" : "text-brand-600 dark:text-brand-400"}">${fmt.rp(r.balance)}</span>` },
            { label: "Status", render: r => ({ paid: ui.badge("PAID", "green"), unpaid: ui.badge("UNPAID", "red"), partial: ui.badge("PARTIAL", "amber") }[r.status] || ui.badge(r.status, "gray")) },
            { label: "", cls: "w-28 text-right", render: r => `<div class="flex justify-end gap-1">
              <button class="icon-btn !w-7 !h-7" data-invoice="${r.id}" title="Editor & Pratinjau"><span data-icon="edit" class="w-3.5 h-3.5"></span></button>
              <button class="icon-btn !w-7 !h-7" data-pdf="${r.id}" title="Unduh PDF"><span data-icon="file-pdf" class="w-3.5 h-3.5"></span></button>
              <button class="icon-btn !w-7 !h-7 hover:!bg-rose-50 hover:!text-rose-600" data-del-inv="${r.id}" title="Hapus" aria-label="Hapus" title="Hapus"><span data-icon="trash" class="w-3.5 h-3.5"></span></button></div>` },
          ],
          rows: invoices.invoices,
          emptyOpts: { icon: "file-text", title: "Belum ada invoice", sub: "Buat invoice dari tagihan BON Pemdes.", action: `<button class="btn btn-primary btn-sm mt-2" data-empty-inv><span data-icon="plus" class="w-3.5 h-3.5"></span> Buat Invoice</button>` },
        })}</div>`,
      });
    }

    async function renderPayments(box) {
      const { payments } = await apiCall("receivable_history", {});
      box.innerHTML = ui.card({
        title: "Riwayat Pembayaran Piutang", icon: "banknote", pad: false,
        body: `<div class="mt-1">${ui.table({
          compact: true,
          columns: [
            { label: "Tanggal", render: r => `<span class="text-[11.5px]">${fmt.dateShort(r.date)}</span>` },
            { label: "Pelanggan", render: r => `<span class="text-[11.5px] font-medium">${fmt.escape(r.customer_name)}</span>` },
            { label: "Metode", render: r => ui.badge(r.method === "qris" ? "QRIS" : "TUNAI", r.method === "qris" ? "blue" : "green") },
            { label: "Jumlah", cls: "text-right", render: r => `<span class="num font-semibold text-brand-600 dark:text-brand-400">${fmt.rp(r.amount)}</span>` },
            { label: "Catatan", cls: "hidden md:table-cell", render: r => `<span class="text-[11px] text-ink-500">${fmt.escape(r.note || "-")}</span>` },
          ],
          rows: payments,
          emptyOpts: { icon: "banknote", title: "Belum ada pembayaran" },
        })}</div>`,
      });
      window.icons.hydrate(box);
    }

    function openPay(id) {
      const rec = data.receivables.find(r => r.id === id);
      if (!rec) return;
      ui.formModal({
        title: "Terima Pembayaran Piutang", icon: "banknote",
        body: `<div class="rounded-xl bg-ink-50 dark:bg-ink-800/60 px-3 py-2 text-[12px] mb-3">
            <div class="font-semibold">${fmt.escape(rec.customer_name)}</div>
            <div class="text-ink-500">${fmt.escape(rec.sale_number || "")} · sisa <b class="num">${fmt.rp(rec.remaining)}</b></div></div>
          ${ui.moneyInput({ label: "Nominal Pembayaran", name: "amount", value: rec.remaining })}
          <div class="grid grid-cols-2 gap-2.5 mt-3">
            ${ui.input({ label: "Metode", name: "method", type: "select", options: [{ value: "tunai", label: "Tunai (Kas Laci)" }, { value: "qris", label: "Transfer / QRIS" }], value: "tunai" })}
            ${ui.input({ label: "Tanggal", name: "date", type: "date", value: fmt.today() })}
          </div>
          <div class="mt-3">${ui.input({ label: "Catatan", name: "note", placeholder: "mis. pelunasan bon bulan lalu" })}</div>`,
        okText: "Simpan Pembayaran",
        onSubmit: async (dataIn) => {
          await apiCall("receivable_pay", { id, amount: dataIn.amount, method: dataIn.method, date: dataIn.date, note: dataIn.note });
          toast("Pembayaran piutang tercatat", "success");
          await loadAll(); renderHeaderStats(); renderTab(); window.refreshHeaderData();
        },
      });
    }

    function recDetail(id) {
      const rec = data.receivables.find(r => r.id === id);
      if (!rec) return;
      window.modal({
        title: "Detail Piutang", icon: "file-text", size: "sm", footer: false,
        body: `<div class="space-y-2 text-[12px]">
          ${[["Pelanggan", rec.customer_name], ["Nota", rec.sale_number], ["Tanggal", fmt.date(rec.sale_date)], ["Jatuh tempo", fmt.date(rec.due_date)], ["Jumlah", fmt.rp(rec.amount)], ["Dibayar", fmt.rp(rec.paid_total)], ["Sisa", fmt.rp(rec.remaining)]]
            .map(([l, v]) => `<div class="flex justify-between border-b border-dashed border-ink-200 dark:border-ink-800 pb-1.5"><span class="text-ink-500">${l}</span><span class="font-semibold num">${v}</span></div>`).join("")}
          <button class="btn btn-primary w-full mt-2" data-close>Tutup</button></div>`,
        onMount: ({ wrap, close }) => { wrap.querySelectorAll("[data-close]").forEach(b => b.onclick = close); },
      });
    }

    async function deleteInvoice(id) {
      const ok = await confirmDialog({ title: "Hapus invoice?", message: "Invoice yang belum ada pembayaran dapat dihapus.", danger: true });
      if (!ok) return;
      try { await apiCall("invoice_delete", { id }); toast("Invoice dihapus", "success"); invoices = await apiCall("invoices", {}); renderTab(); }
      catch (e) { toast(e.message, "error"); }
    }

    function renderHeaderStats() {}

    // ---- invoice editor (split view) ----
    async function openInvoiceEditor(id) {
      const customers = window.app.customersCache || [];
      let inv = null;
      if (id) inv = (await apiCall("invoice_get", { id })).invoice;
      else {
        const pemdes = customers.find(c => c.type === "pemdes") || customers[0];
        const draft = await apiCall("invoice_build", { customer_id: pemdes.id, period: fmt.monthNow() });
        inv = {
          id: null, number: draft.number, customer_id: pemdes.id, recipient: pemdes.name, up: pemdes.up,
          address: pemdes.address, date: fmt.today(), due_date: `${fmt.monthNow()}-25`, status: "unpaid",
          total: draft.total || 0, paid_total: 0, balance: draft.total || 0, items: draft.items || [],
          notes: S().invoice_notes, terms: S().invoice_terms, title: "INVOICE", signed_by: S().nama_bendahara,
        };
        window.app._invoiceDraftSaleIds = [];
      }
      let items = (inv.items || []).map(i => ({ ...i }));
      const wrapRoot = document.getElementById("overlay-root");
      wrapRoot.innerHTML = `<div class="fixed inset-0 z-40 bg-ink-950/40 backdrop-blur-[2px] flex items-stretch justify-end">
        <div class="bg-ink-100 dark:bg-ink-950 w-full max-w-[1280px] flex flex-col shadow-pop animate-slide-in">
          <div class="h-[58px] shrink-0 glass border-b border-ink-200/80 dark:border-ink-800 flex items-center gap-3 px-4">
            <span data-icon="file-text" class="w-[18px] h-[18px] text-brand-600"></span>
            <div class="min-w-0"><div class="text-[13px] font-bold text-ink-900 dark:text-white">Pratinjau & Editor Invoice Pemdes</div>
              <div class="text-[10.5px] text-ink-500">Format F4 215 × 330 mm · kustomisasi teks sebelum cetak</div></div>
            <div class="flex-1"></div>
            <button class="btn btn-sm" data-inv-pdf><span data-icon="file-pdf" class="w-3.5 h-3.5"></span> Unduh PDF (F4)</button>
            <button class="btn btn-sm btn-primary" data-inv-print><span data-icon="printer" class="w-3.5 h-3.5"></span> Cetak Invoice</button>
            <button class="icon-btn" data-inv-close aria-label="Tutup pratinjau invoice" title="Tutup"><span data-icon="x" class="w-4 h-4"></span></button>
          </div>
          <div class="flex-1 overflow-y-auto p-4">
            <div class="grid grid-cols-1 lg:grid-cols-[380px_1fr] gap-4 max-w-[1200px] mx-auto">
              <div class="card card-pad space-y-3 h-fit lg:sticky lg:top-0">
                <div class="text-[11px] font-bold uppercase tracking-wide text-ink-400">Editor Invoice</div>
                <div>${ui.input({ label: "Judul Dokumen", name: "title", value: inv.title || "INVOICE", attrs: "data-inv-title" })}</div>
                <div>${ui.input({ label: "Tujuan (TAGIHAN UNTUK)", name: "recipient", value: inv.recipient, attrs: "data-inv-recipient" })}</div>
                <div class="grid grid-cols-2 gap-2.5">
                  <div>${ui.input({ label: "UP", name: "up", value: inv.up || "", attrs: "data-inv-up" })}</div>
                  <div>${ui.input({ label: "Referensi", name: "reference", value: inv.number, attrs: "data-inv-ref" })}</div>
                </div>
                <div>${ui.input({ label: "Alamat", name: "address", type: "textarea", value: inv.address || "", attrs: "data-inv-address" })}</div>
                <div class="grid grid-cols-2 gap-2.5">
                  <div>${ui.input({ label: "Tanggal", name: "date", type: "date", value: inv.date, attrs: "data-inv-date" })}</div>
                  <div>${ui.input({ label: "Jatuh Tempo", name: "due_date", type: "date", value: inv.due_date, attrs: "data-inv-due" })}</div>
                </div>
                <div class="grid grid-cols-2 gap-2.5">
                  <div>${ui.input({ label: "Status", name: "status", type: "select", options: [{ value: "unpaid", label: "Unpaid" }, { value: "paid", label: "Paid" }, { value: "partial", label: "Partially Paid" }], value: inv.status, attrs: "data-inv-status" })}</div>
                  <div>${ui.input({ label: "Penandatangan", name: "signed_by", value: inv.signed_by || S().nama_bendahara, attrs: "data-inv-signer" })}</div>
                </div>
                <div>${ui.input({ label: "Keterangan", name: "notes", type: "textarea", value: inv.notes, attrs: "data-inv-notes" })}</div>
                <div>${ui.input({ label: "Syarat & Ketentuan", name: "terms", type: "textarea", value: inv.terms, attrs: "data-inv-terms", attrs2: "" })}</div>
                <div class="pt-2 border-t border-ink-200 dark:border-ink-800">
                  <div class="flex items-center justify-between mb-2">
                    <div class="text-[11px] font-bold uppercase tracking-wide text-ink-400">Item Tagihan</div>
                    <div class="flex gap-1">
                      <button class="btn btn-xs" data-inv-pull><span data-icon="refresh" class="w-3 h-3"></span> Ambil Bon</button>
                      <button class="btn btn-xs btn-primary" data-inv-add-row><span data-icon="plus" class="w-3 h-3"></span> Item</button>
                    </div>
                  </div>
                  <div class="space-y-1.5" data-inv-items></div>
                </div>
              </div>
              <div class="flex flex-col items-center gap-3">
                <div class="text-[10.5px] text-ink-500 flex items-center gap-1.5"><span data-icon="eye" class="w-3.5 h-3.5"></span> Pratinjau dokumen F4</div>
                <div class="w-full max-w-[520px] bg-white shadow-pop rounded-sm" data-inv-preview style="aspect-ratio:215/330"></div>
              </div>
            </div>
          </div>
        </div>
      </div>`;

      const box = wrapRoot;
      window.icons.hydrate(box);
      const q = s => box.querySelector(s);
      const fields = {
        title: q("[data-inv-title]"), recipient: q("[data-inv-recipient]"), up: q("[data-inv-up]"),
        reference: q("[data-inv-ref]"), address: q("[data-inv-address]"), date: q("[data-inv-date]"),
        due: q("[data-inv-due]"), status: q("[data-inv-status]"), signer: q("[data-inv-signer]"),
        notes: q("[data-inv-notes]"), terms: q("[data-inv-terms]"),
      };

      function renderItems() {
        q("[data-inv-items]").innerHTML = items.map((it, i) => `
          <div class="rounded-lg border border-ink-200 dark:border-ink-700 p-2 space-y-1.5">
            <div class="flex items-center gap-1.5">
              <input class="input input-sm flex-1 !text-[11px]" value="${fmt.escape(it.name || "")}" data-item-name="${i}" placeholder="Nama barang / jenis transaksi" />
              <button class="icon-btn !w-6 !h-6 hover:!bg-rose-50 hover:!text-rose-600" data-item-del="${i}" aria-label="Hapus baris" title="Hapus baris"><span data-icon="x" class="w-3 h-3"></span></button>
            </div>
            <div class="grid grid-cols-[1fr_70px_90px] gap-1.5">
              <input class="input input-sm !text-[10.5px] font-mono" value="${fmt.escape(it.code || "")}" data-item-code="${i}" placeholder="Kode/No" />
              <input class="input input-sm text-right num !text-[10.5px]" value="${fmt.num(it.qty || 1)}" data-item-qty="${i}" />
              <input class="input input-sm text-right num !text-[10.5px]" value="${fmt.num(it.price || 0)}" data-item-price="${i}" />
            </div>
          </div>`).join("");
        q("[data-inv-items]").querySelectorAll("[data-item-del]").forEach(b => b.onclick = () => { items.splice(Number(b.dataset.itemDel), 1); renderItems(); renderPreview(); });
        q("[data-inv-items]").querySelectorAll("[data-item-name]").forEach(inp => inp.addEventListener("input", e => { items[Number(e.target.dataset.itemName)].name = e.target.value; renderPreview(); }));
        q("[data-inv-items]").querySelectorAll("[data-item-code]").forEach(inp => inp.addEventListener("input", e => { items[Number(e.target.dataset.itemCode)].code = e.target.value; renderPreview(); }));
        q("[data-inv-items]").querySelectorAll("[data-item-qty]").forEach(inp => inp.addEventListener("input", e => { items[Number(e.target.dataset.itemQty)].qty = fmt.parse(e.target.value) || 1; renderPreview(); }));
        q("[data-inv-items]").querySelectorAll("[data-item-price]").forEach(inp => inp.addEventListener("input", e => {
          const raw = e.target.value.replace(/[^\d]/g, ""); e.target.value = raw ? fmt.num(Number(raw)) : "";
          items[Number(e.target.dataset.itemPrice)].price = Number(raw || 0); renderPreview();
        }));
      }

      function total() { return items.reduce((a, i) => a + Math.round((Number(i.qty) || 1) * (Number(i.price) || 0)), 0); }

      function renderPreview() {
        const s = S();
        const inv2 = {
          title: fields.title.value || "INVOICE", number: fields.reference.value, recipient: fields.recipient.value,
          up: fields.up.value, address: fields.address.value, date: fields.date.value, due_date: fields.due.value,
          status: fields.status.value, notes: fields.notes.value, terms: fields.terms.value, signed_by: fields.signer.value,
          total: total(), paid_total: inv.paid_total || 0, balance: total() - (inv.paid_total || 0),
        };
        q("[data-inv-preview]").innerHTML = window.invoicePreviewHTML(inv2, items, s);
      }

      const onField = () => renderPreview();
      Object.values(fields).forEach(f => { f.addEventListener("input", onField); f.addEventListener("change", onField); });
      q("[data-inv-add-row]").onclick = () => { items.push({ code: "", name: "Item baru", qty: 1, price: 0, unit_label: "" }); renderItems(); renderPreview(); };
      q("[data-inv-pull]").onclick = async () => {
        try {
          const draft = await apiCall("invoice_build", { customer_id: inv.customer_id || (customers.find(c => c.type === "pemdes") || customers[0]).id, period: fmt.monthNow() });
          if (!draft.items || !draft.items.length) return toast("Tidak ada bon yang belum diinvoice", "info");
          const existing = new Set(items.map(i => i.code));
          draft.items.forEach(i => { if (!existing.has(i.code)) items.push(i); });
          renderItems(); renderPreview(); toast(`${draft.items.length} tagihan BON ditarik`, "success");
        } catch (e) { toast(e.message, "error"); }
      };
      q("[data-inv-close]").onclick = () => wrapRoot.innerHTML = "";

      async function save() {
        const payload = {
          id: inv.id, customer_id: inv.customer_id,
          title: fields.title.value, recipient: fields.recipient.value, up: fields.up.value,
          address: fields.address.value, date: fields.date.value, due_date: fields.due.value,
          status: fields.status.value, notes: fields.notes.value, terms: fields.terms.value,
          signed_by: fields.signer.value,
          number: inv.number,
          items: items.map(i => ({ code: i.code, name: i.name, qty: i.qty, price: i.price, unit_label: i.unit_label })),
        };
        const res = await apiCall("invoice_save", { invoice: payload });
        inv = res.invoice;
        return inv;
      }

      q("[data-inv-pdf]").onclick = async () => {
        try {
          const saved = await save();
          const res = await apiCall("invoice_pdf", { id: saved.id });
          toast("PDF F4 berhasil dibuat", "success");
          ui.download(res.url);
          invoices = await apiCall("invoices", {});
        } catch (e) { toast(e.message, "error"); }
      };
      q("[data-inv-print]").onclick = async () => {
        try {
          const saved = await save();
          const res = await apiCall("invoice_print", { id: saved.id });
          toast("Invoice dibuka untuk dicetak", "success");
          ui.download(res.url);
          invoices = await apiCall("invoices", {});
        } catch (e) { toast(e.message, "error"); }
      };

      renderItems(); renderPreview();
    }

    // Invoice preview (HTML renderer untuk pratinjau F4)
    window.invoicePreviewHTML = function (inv, items, s) {
      const total = items.reduce((a, i) => a + Math.round((Number(i.qty) || 1) * (Number(i.price) || 0)), 0);
      const statusMap = { paid: ["PAID", "bg-brand-50 text-brand-700 border-brand-300"], unpaid: ["UNPAID", "bg-rose-50 text-rose-700 border-rose-300"], partial: ["PARTIALLY PAID", "bg-sun-50 text-sun-700 border-sun-300"] };
      const [label, cls] = statusMap[inv.status] || statusMap.unpaid;
      return `<div class="p-5 text-[6.5px] leading-[1.45] text-ink-900" style="font-family:Inter,sans-serif">
        <div class="flex items-start justify-between gap-2 pb-2 border-b-2 border-brand-700">
          <div class="flex items-start gap-2">
            ${(window.app.media && window.app.media.logo)
              ? `<img src="${window.app.media.logo}" alt="Logo BUMDes" class="w-9 h-9 rounded-full object-contain" />`
              : ui.logoMark("w-9 h-9")}
            <div><div class="text-[9px] font-extrabold leading-tight">${fmt.escape((s.nama_bumdes || "BUMDes Banyu Bening").toUpperCase())}</div>
              <div class="text-[5.5px] text-brand-700 font-semibold">${fmt.escape(s.subjudul_bumdes || "")}</div>
              <div class="text-[5.2px] text-ink-500">${fmt.escape(s.alamat_bumdes || "")}</div>
              <div class="text-[5.2px] text-ink-500">Telp. ${fmt.escape(s.telp_bumdes || "")} · ${fmt.escape(s.email_bumdes || "")}</div></div>
          </div>
          <div class="text-right"><div class="text-[14px] font-black tracking-tight">INVOICE</div>
            <div class="font-mono font-bold text-[6px]">${fmt.escape(inv.number || "")}</div>
            <div class="mt-1 inline-block border ${cls} rounded px-1.5 py-0.5 text-[5.2px] font-bold">${label}</div></div>
        </div>
        <div class="grid grid-cols-2 gap-2 my-2">
          <div class="rounded border border-ink-200 bg-ink-50 p-1.5">
            <div class="text-[5px] uppercase font-bold text-ink-400">Tagihan Untuk</div>
            <div class="font-bold text-[6.3px] mt-0.5">${fmt.escape(inv.recipient || "")}</div>
            <div class="text-[5.5px] text-ink-500">UP: ${fmt.escape(inv.up || "-")}</div>
            <div class="text-[5.5px] text-ink-500">${fmt.escape(inv.address || "-")}</div>
          </div>
          <div class="text-[5.5px] space-y-0.5 text-right">
            <div><span class="text-ink-400">Tanggal:</span> <b>${fmt.dateShort(inv.date)}</b></div>
            <div><span class="text-ink-400">Jatuh tempo:</span> <b>${fmt.dateShort(inv.due_date)}</b></div>
            <div><span class="text-ink-400">Referensi:</span> <b>${fmt.escape(inv.number || "-")}</b></div>
          </div>
        </div>
        <table class="w-full border-collapse text-[5.6px]">
          <thead><tr class="bg-brand-700 text-white">
            <th class="border border-brand-700 px-1 py-0.5 w-4">No</th><th class="border border-brand-700 px-1 py-0.5 text-left">Kode Barang/Transaksi</th>
            <th class="border border-brand-700 px-1 py-0.5 text-left">Nama Barang / Jenis Transaksi</th>
            <th class="border border-brand-700 px-1 py-0.5 w-8">QTY</th><th class="border border-brand-700 px-1 py-0.5 text-right w-14">Harga</th>
            <th class="border border-brand-700 px-1 py-0.5 text-right w-14">Total</th></tr></thead>
          <tbody>${items.map((i, idx) => `<tr class="${idx % 2 ? "bg-ink-50" : ""}">
            <td class="border border-ink-200 px-1 py-0.5 text-center">${idx + 1}</td><td class="border border-ink-200 px-1 py-0.5 font-mono">${fmt.escape(i.code || "-")}</td>
            <td class="border border-ink-200 px-1 py-0.5">${fmt.escape(i.name || "")}</td><td class="border border-ink-200 px-1 py-0.5 text-center">${fmt.qty(i.qty || 1)}</td>
            <td class="border border-ink-200 px-1 py-0.5 text-right num">${fmt.rp(i.price || 0)}</td><td class="border border-ink-200 px-1 py-0.5 text-right num">${fmt.rp(Math.round((i.qty || 1) * (i.price || 0)))}</td></tr>`).join("")}</tbody>
        </table>
        <div class="flex justify-end mt-2"><div class="w-[46%] text-[5.8px]">
          <div class="flex justify-between py-0.5"><span>Subtotal</span><span class="num">${fmt.rp(total)}</span></div>
          <div class="flex justify-between py-0.5 bg-brand-50 font-bold border-t border-b border-brand-200"><span>Total</span><span class="num">${fmt.rp(total)}</span></div>
          <div class="flex justify-between py-0.5"><span>Total Terbayar</span><span class="num">${fmt.rp(inv.paid_total || 0)}</span></div>
          <div class="flex justify-between py-0.5 bg-sun-50 font-bold"><span>Sisa Tagihan</span><span class="num">${fmt.rp(Math.max(0, total - (inv.paid_total || 0)))}</span></div>
        </div></div>
        <div class="grid grid-cols-[1.4fr_1fr] gap-3 mt-2 text-[5.2px]">
          <div><b>Keterangan:</b> ${fmt.escape(inv.notes || "-")}<div class="mt-1"><b>S&amp;K:</b> ${fmt.escape((inv.terms || "").replace(/\n/g, " "))}</div></div>
          <div class="text-center"><div>${fmt.escape(s.desa || "Plipir")}, ${fmt.date(inv.date)}</div><div class="mt-0.5">Bendahara BUMDes,</div>
            <div class="h-8"></div><div class="font-bold underline">${fmt.escape(inv.signed_by || s.nama_bendahara || "")}</div></div>
        </div>
        <div class="mt-1 pt-1 border-t border-ink-200 text-[4.6px] text-ink-400 text-center">Dokumen ini dicetak otomatis oleh Aplikasi BUMDes Banyu Bening · sah tanpa tanda tangan basah</div>
      </div>`;
    };

    root.querySelectorAll("[data-tab]").forEach(b => b.onclick = () => { tab = b.dataset.tab; renderTab(); });
    root.querySelector("[data-new-invoice]").onclick = () => openInvoiceEditor(null);
    root.querySelector("[data-pay-piutang]").onclick = () => {
      if (!data.receivables.length) return toast("Tidak ada piutang", "info");
      openPay(data.receivables[0].id);
    };
    root.addEventListener("click", e => {
      const inv2 = e.target.closest("[data-invoice-cust]");
      if (inv2) openInvoiceEditor(null);
      const empty = e.target.closest("[data-empty-inv]");
      if (empty) openInvoiceEditor(null);
    });
    renderTab();
  };

  // =====================================================================
  // KAS & OPERASIONAL
  // =====================================================================
  P["/kas"] = async function (params, ctx) {
    const root = ctx.root;
    root.innerHTML = ui.skeletonPage();
    let range = { from: fmt.today().slice(0, 8) + "01", to: fmt.today() };
    let tab = "pengeluaran";

    async function load() {
      const [accounts, exp, deposits, payables, low] = await Promise.all([
        apiCall("cash_accounts", {}), apiCall("expenses", { date_from: range.from, date_to: range.to }),
        apiCall("deposits", {}), apiCall("payables", {}), apiCall("stock_alerts", {}),
      ]);
      window.app._kasData = { accounts, exp, deposits, payables, low };
      render(accounts, exp, deposits, payables, low);
    }

    function render(accounts, exp, deposits, payables, low) {
      const totalCash = accounts.total;
      root.innerHTML = `<div class="animate-slide-up space-y-4">
        ${ui.pageHeader({
          title: "Kas & Operasional", icon: "wallet", breadcrumb: "Transaksi & Riwayat",
          sub: "Kas laci tunai, saldo QRIS, deposit PPOB, pengeluaran operasional, dan restok barang.",
          actions: `<button class="btn btn-sm" data-deposit><span data-icon="coins" class="w-3.5 h-3.5"></span> Setor Deposit PPOB</button>
            <button class="btn btn-sm" data-expense><span data-icon="plus" class="w-3.5 h-3.5"></span> Pengeluaran</button>
            <button class="btn btn-primary btn-sm" data-restock><span data-icon="package" class="w-3.5 h-3.5"></span> Restok Barang</button>`,
        })}
        <div class="grid grid-cols-1 sm:grid-cols-3 gap-3">
          ${ui.kpi({ label: "Kas Tunai (Laci)", value: fmt.rp(accounts.accounts.find(a => a.code === "1-100")?.balance || 0), icon: "wallet", tone: "blue", accent: "bg-sky-500", foot: `<span class="font-mono text-[10px]">1-100</span>` })}
          ${ui.kpi({ label: "Saldo QRIS GoPay", value: fmt.rp(accounts.accounts.find(a => a.code === "1-101")?.balance || 0), icon: "qr", tone: "sky", accent: "bg-sky-500", foot: `<span class="font-mono text-[10px]">1-101</span>` })}
          ${ui.kpi({ label: "Deposit PPOB", value: fmt.rp(deposits.balance), icon: "smartphone", tone: "green", accent: "bg-brand-500", foot: `<span class="font-mono text-[10px]">1-130</span> <span class="text-ink-400">· listrik & pulsa</span>` })}
        </div>
        <div class="flex items-center gap-1.5 flex-wrap">
          <button class="tab ${tab === "pengeluaran" ? "active" : ""}" data-tab="pengeluaran">Pengeluaran</button>
          <button class="tab ${tab === "deposit" ? "active" : ""}" data-tab="deposit">Deposit PPOB</button>
          <button class="tab ${tab === "restok" ? "active" : ""}" data-tab="restok">Restok & Utang</button>
          <div class="flex-1"></div>
          ${ui.periodBar({ active: "month", from: range.from, to: range.to })}
        </div>
        <div data-content></div>
      </div>`;
      renderTab(accounts, exp, deposits, payables, low);
      root.querySelectorAll("[data-tab]").forEach(b => b.onclick = () => { tab = b.dataset.tab; render(accounts, exp, deposits, payables, low); });
      root.querySelector("[data-expense]").onclick = () => openExpense(exp.accounts);
      root.querySelector("[data-deposit]").onclick = () => openDeposit();
      root.querySelector("[data-restock]").onclick = () => openRestock();
      ui.bindPeriodBar(root, (from, to) => { range = { from, to }; load(); });
    }

    function renderTab(accounts, exp, deposits, payables, low) {
      const box = root.querySelector("[data-content]");
      if (tab === "pengeluaran") {
        box.innerHTML = ui.card({
          title: "Pengeluaran Operasional", icon: "receipt", pad: false,
          sub: `Total periode: ${fmt.rp(exp.summary.total)}`,
          body: `<div class="mt-1">${ui.table({
            compact: true,
            columns: [
              { label: "Tanggal", render: r => `<span class="text-[11.5px]">${fmt.dateShort(r.date)}</span>` },
              { label: "Keterangan", render: r => `<div class="text-[12px] font-medium">${fmt.escape(r.description)}</div><div class="text-[10px] text-ink-400 font-mono">${fmt.escape(r.number)}</div>` },
              { label: "Akun Beban", cls: "hidden md:table-cell", render: r => `<span class="text-[10.5px] text-ink-500">${fmt.escape(r.account_name || r.account_code)}</span>` },
              { label: "Metode", render: r => ui.badge(r.method === "qris" ? "QRIS" : r.method === "kredit" ? "KREDIT" : "TUNAI", r.method === "kredit" ? "amber" : r.method === "qris" ? "blue" : "green") },
              { label: "Jumlah", cls: "text-right", render: r => `<span class="num font-semibold text-rose-600 dark:text-rose-400">${fmt.rp(r.amount)}</span>` },
              { label: "", cls: "w-12 text-right", render: r => `<button class="icon-btn !w-7 !h-7 hover:!bg-rose-50 hover:!text-rose-600" data-del-exp="${r.id}" aria-label="Hapus" title="Hapus"><span data-icon="trash" class="w-3.5 h-3.5"></span></button>` },
            ],
            rows: exp.expenses,
            emptyOpts: { icon: "receipt", title: "Belum ada pengeluaran", sub: "Catat biaya operasional harian di sini." },
          })}</div>`,
        });
        window.icons.hydrate(box);
        box.querySelectorAll("[data-del-exp]").forEach(b => b.onclick = async () => {
          const ok = await confirmDialog({ title: "Hapus pengeluaran?", message: "Jurnal otomatis ikut dihapus.", danger: true });
          if (!ok) return;
          try { await apiCall("expense_delete", { id: Number(b.dataset.delExp) }); toast("Pengeluaran dihapus", "success"); load(); }
          catch (e) { toast(e.message, "error"); }
        });
      } else if (tab === "deposit") {
        box.innerHTML = ui.card({
          title: "Mutasi Deposit PPOB", icon: "smartphone", pad: false,
          sub: `Saldo saat ini: ${fmt.rp(deposits.balance)} · masuk ${fmt.rp(deposits.total_in)} · keluar ${fmt.rp(deposits.total_out)}`,
          body: `<div class="mt-1">${ui.table({
            compact: true,
            columns: [
              { label: "Tanggal", render: r => `<span class="text-[11.5px]">${fmt.dateShort(r.date)}</span>` },
              { label: "Jenis", render: r => r.direction === "IN" ? ui.badge("SETORAN", "green", "arrow-down") : ui.badge("PENARIKAN", "rose", "arrow-up") },
              { label: "Metode", render: r => ui.badge(r.method === "qris" ? "QRIS" : "TUNAI", r.method === "qris" ? "blue" : "green") },
              { label: "Catatan", cls: "hidden md:table-cell", render: r => `<span class="text-[11px] text-ink-500">${fmt.escape(r.note || "-")}</span>` },
              { label: "Jumlah", cls: "text-right", render: r => `<span class="num font-semibold ${r.direction === "IN" ? "text-brand-600 dark:text-brand-400" : "text-rose-600 dark:text-rose-400"}">${r.direction === "IN" ? "+" : "-"}${fmt.rp(r.amount)}</span>` },
            ],
            rows: deposits.deposits,
            emptyOpts: { icon: "smartphone", title: "Belum ada mutasi deposit", sub: "Setor saldo deposit untuk layanan listrik & pulsa." },
          })}</div>`,
        });
      } else {
        box.innerHTML = `<div class="grid grid-cols-1 xl:grid-cols-2 gap-3">
          ${ui.card({ title: "Barang Stok Menipis", icon: "package", sub: `${low.items.length} barang`, body: low.items.length ? `<div class="space-y-1.5 max-h-[340px] overflow-y-auto">${low.items.map(p => `
            <div class="flex items-center justify-between rounded-lg border border-ink-200/70 dark:border-ink-800 px-2.5 py-1.5">
              <div class="min-w-0"><div class="text-[11.5px] font-medium truncate">${fmt.escape(p.name)}</div><div class="text-[10px] text-ink-400">${fmt.escape(p.unit_name || "")}</div></div>
              <div class="text-right"><div class="text-[11px] font-bold num text-rose-600 dark:text-rose-400">${fmt.qty(p.stock)} ${fmt.escape(p.unit_label || "")}</div>
                <button class="text-[9.5px] link" data-restock-one="${p.id}">restok</button></div>
            </div>`).join("")}</div>` : ui.empty({ icon: "check-circle", title: "Semua stok aman" }) })}
          ${ui.card({ title: "Utang Usaha", icon: "file-text", sub: `Sisa: ${fmt.rp(payables.total)}`, body: payables.payables.length ? `<div class="space-y-1.5 max-h-[280px] overflow-y-auto">${payables.payables.map(p => `
            <div class="flex items-center justify-between rounded-lg border border-ink-200/70 dark:border-ink-800 px-2.5 py-1.5">
              <div><div class="text-[11.5px] font-medium">${fmt.escape(p.supplier || "Supplier")}</div><div class="text-[10px] text-ink-400">${fmt.dateShort(p.date)}</div></div>
              <div class="text-right"><div class="text-[11px] font-bold num">${fmt.rp(p.amount - p.paid)}</div>
                ${p.amount - p.paid > 0 ? `<button class="text-[9.5px] link" data-pay-payable="${p.id}">bayar</button>` : `<span class="badge badge-green">Lunas</span>`}</div>
            </div>`).join("")}</div>` : ui.empty({ icon: "check-circle", title: "Tidak ada utang" }) })}
        </div>
        <div class="card mt-3" data-restock-history></div>`;
        window.icons.hydrate(box);
        box.querySelectorAll("[data-restock-one]").forEach(b => b.onclick = () => openRestock(Number(b.dataset.restockOne)));
        box.querySelectorAll("[data-pay-payable]").forEach(b => b.onclick = () => payPayable(Number(b.dataset.payPayable), payables.payables, load));
        apiCall("restocks", {}).then(res => {
          box.querySelector("[data-restock-history]").innerHTML = `<div class="card-hd"><h3 class="card-title">Riwayat Restok</h3></div>
            <div class="table-wrap">${ui.table({
              compact: true,
              columns: [
                { label: "No.", render: r => `<span class="font-mono text-[11px]">${fmt.escape(r.number)}</span>` },
                { label: "Tanggal", render: r => `<span class="text-[11.5px]">${fmt.dateShort(r.date)}</span>` },
                { label: "Supplier", render: r => `<span class="text-[11.5px]">${fmt.escape(r.supplier || "-")}</span>` },
                { label: "Item", render: r => `<span class="text-[11px] text-ink-500">${r.items.map(i => `${i.name} (${fmt.qty(i.qty)})`).join(", ").slice(0, 60)}</span>`, cls: "hidden md:table-cell" },
                { label: "Total", cls: "text-right", render: r => `<span class="num text-[11.5px] font-semibold">${fmt.rp(r.total)}</span>` },
              ],
              rows: res.restocks,
            })}</div>`;
          window.icons.hydrate(box);
        });
      }
    }

    function openExpense(accountsList) {
      ui.formModal({
        title: "Catat Pengeluaran", icon: "receipt",
        body: `<div>${ui.input({ label: "Akun Beban", name: "account_code", type: "select", options: accountsList.map(a => ({ value: a.code, label: `${a.code} — ${a.name}` })), value: "6-160" })}</div>
          <div class="mt-3">${ui.input({ label: "Keterangan", name: "description", placeholder: "mis. pembelian kertas HVS 2 rim" })}</div>
          <div class="mt-3">${ui.moneyInput({ label: "Jumlah", name: "amount" })}</div>
          <div class="grid grid-cols-2 gap-2.5 mt-3">
            ${ui.input({ label: "Metode", name: "method", type: "select", options: [{ value: "tunai", label: "Tunai (kas laci)" }, { value: "qris", label: "QRIS / Transfer" }, { value: "kredit", label: "Kredit (utang)" }], value: "tunai" })}
            ${ui.input({ label: "Tanggal", name: "date", type: "date", value: fmt.today() })}
          </div>`,
        okText: "Simpan Pengeluaran",
        onSubmit: async (d) => {
          await apiCall("expense_create", { expense: d });
          toast("Pengeluaran tercatat & jurnal dibuat", "success");
          load(); window.refreshHeaderData();
        },
      });
    }

    function openDeposit() {
      ui.formModal({
        title: "Setor / Tarik Deposit PPOB", icon: "smartphone",
        body: `<div>${ui.input({ label: "Jenis", name: "direction", type: "select", options: [{ value: "IN", label: "Setoran (tambah saldo)" }, { value: "OUT", label: "Penarikan (kurangi saldo)" }], value: "IN" })}</div>
          <div class="mt-3">${ui.moneyInput({ label: "Nominal", name: "amount", value: 2500000 })}</div>
          <div class="grid grid-cols-2 gap-2.5 mt-3">
            ${ui.input({ label: "Sumber / Tujuan Dana", name: "method", type: "select", options: [{ value: "tunai", label: "Kas Tunai" }, { value: "qris", label: "QRIS / Bank" }], value: "tunai" })}
            ${ui.input({ label: "Tanggal", name: "date", type: "date", value: fmt.today() })}
          </div>
          <div class="mt-3">${ui.input({ label: "Catatan", name: "note" })}</div>`,
        okText: "Simpan",
        onSubmit: async (d) => {
          await apiCall("deposit_create", { deposit: d });
          toast("Mutasi deposit tersimpan", "success");
          load(); window.refreshHeaderData();
        },
      });
    }

    async function openRestock(preselect) {
      const { products } = await apiCall("products", { type: "barang" });
      let rows = [{ product_id: preselect || "", qty: 1, cost: 0 }];
      window.modal({
        title: "Restok Barang Masuk", icon: "package", size: "lg",
        body: `<div class="space-y-3">
          <div class="grid grid-cols-2 gap-2.5">
            <div>${ui.input({ label: "Supplier", name: "supplier", placeholder: "Toko Grosir Sinar Jaya" })}</div>
            <div>${ui.input({ label: "Tanggal", name: "date", type: "date", value: fmt.today() })}</div>
          </div>
          <div class="grid grid-cols-2 gap-2.5">
            ${ui.input({ label: "Pembayaran", name: "method", type: "select", options: [{ value: "tunai", label: "Tunai (kas laci)" }, { value: "qris", label: "QRIS / Bank" }, { value: "kredit", label: "Kredit (utang usaha)" }], value: "tunai" })}
            <div>${ui.input({ label: "Catatan", name: "note" })}</div>
          </div>
          <div class="rounded-xl border border-ink-200 dark:border-ink-800 overflow-hidden">
            <div class="px-3 py-2 bg-ink-50 dark:bg-ink-800/60 flex items-center justify-between">
              <span class="text-[11px] font-semibold uppercase text-ink-500">Item Restok</span>
              <button class="btn btn-xs" data-add-row><span data-icon="plus" class="w-3 h-3"></span> Baris</button>
            </div>
            <div class="p-2.5 space-y-2" data-rows></div>
          </div>
          <div class="flex items-center justify-between rounded-xl bg-brand-50 dark:bg-brand-950/30 border border-brand-200 dark:border-brand-900 px-3 py-2">
            <span class="text-[11px] font-semibold text-brand-800 dark:text-brand-300">Total Restok</span>
            <span class="text-[16px] font-bold num text-brand-700 dark:text-brand-300" data-total-restock>Rp 0</span>
          </div>
        </div>`,
        footer: `<button class="btn" data-close>Batal</button><button class="btn btn-primary" data-save-restock>Simpan Restok</button>`,
        onMount: ({ wrap, close }) => {
          wrap.querySelectorAll("[data-close]").forEach(b => b.onclick = close);
          const rowsBox = wrap.querySelector("[data-rows]");
          const productOpts = products.map(p => `<option value="${p.id}" data-price="${p.hpp}">${fmt.escape(p.name)} (${fmt.escape(p.code || "-")}) · stok ${fmt.qty(p.stock)}</option>`).join("");
          function renderRows() {
            rowsBox.innerHTML = rows.map((r, i) => `<div class="grid grid-cols-[1fr_64px_96px_28px] gap-1.5 items-center">
              <select class="input input-sm" data-row-product="${i}">${`<option value="">— pilih barang —</option>`}${productOpts}</select>
              <input class="input input-sm text-right num" data-row-qty="${i}" value="${r.qty}" />
              <input class="input input-sm text-right num" data-row-cost="${i}" value="${fmt.num(r.cost)}" />
              <button class="icon-btn !w-7 !h-7 hover:!bg-rose-50 hover:!text-rose-600" data-row-del="${i}" aria-label="Hapus baris" title="Hapus baris"><span data-icon="x" class="w-3 h-3"></span></button>
            </div>`).join("");
            rowsBox.querySelectorAll("[data-row-product]").forEach(sel => {
              sel.value = rows[Number(sel.dataset.rowProduct)].product_id || "";
              sel.onchange = e => {
                const i = Number(e.target.dataset.rowProduct);
                rows[i].product_id = e.target.value;
                const p = products.find(x => String(x.id) === e.target.value);
                if (p) { rows[i].cost = p.hpp; rowsBox.querySelector(`[data-row-cost="${i}"]`).value = fmt.num(p.hpp); }
                refresh();
              };
            });
            rowsBox.querySelectorAll("[data-row-qty]").forEach(inp => inp.oninput = e => { rows[Number(e.target.dataset.rowQty)].qty = Number(e.target.value) || 0; refresh(); });
            rowsBox.querySelectorAll("[data-row-cost]").forEach(inp => inp.oninput = e => {
              const i = Number(e.target.dataset.rowCost);
              const raw = e.target.value.replace(/[^\d]/g, "");
              e.target.value = raw ? fmt.num(Number(raw)) : "";
              rows[i].cost = Number(raw || 0); refresh();
            });
            rowsBox.querySelectorAll("[data-row-del]").forEach(b => b.onclick = () => { rows.splice(Number(b.dataset.rowDel), 1); if (!rows.length) rows.push({ product_id: "", qty: 1, cost: 0 }); renderRows(); });
            window.icons.hydrate(rowsBox);
          }
          function refresh() {
            const total = rows.reduce((a, r) => a + Math.round(r.qty * r.cost), 0);
            wrap.querySelector("[data-total-restock]").textContent = fmt.rp(total);
          }
          wrap.querySelector("[data-add-row]").onclick = () => { rows.push({ product_id: "", qty: 1, cost: 0 }); renderRows(); };
          renderRows(); refresh();
          wrap.querySelector("[data-save-restock]").onclick = async () => {
            const valid = rows.filter(r => r.product_id && r.qty > 0);
            if (!valid.length) return toast("Pilih minimal satu barang", "warn");
            try {
              await apiCall("restock_create", {
                restock: {
                  supplier: wrap.querySelector("[name=supplier]").value,
                  date: wrap.querySelector("[name=date]").value,
                  method: wrap.querySelector("[name=method]").value,
                  note: wrap.querySelector("[name=note]").value,
                  items: valid.map(r => ({ product_id: Number(r.product_id), qty: r.qty, cost: r.cost })),
                },
              });
              close(); toast("Restok tersimpan, stok & jurnal diperbarui", "success"); load(); window.refreshHeaderData();
            } catch (e) { toast(e.message, "error"); }
          };
        },
      });
    }

    function payPayable(id, list, reload) {
      const p = list.find(x => x.id === id);
      if (!p) return;
      ui.formModal({
        title: "Bayar Utang Usaha", icon: "banknote", size: "sm",
        body: `<div class="text-[12px] mb-2">${fmt.escape(p.supplier || "Supplier")} · sisa <b class="num">${fmt.rp(p.amount - p.paid)}</b></div>
          ${ui.moneyInput({ label: "Nominal", name: "amount", value: p.amount - p.paid })}
          <div class="mt-3">${ui.input({ label: "Metode", name: "method", type: "select", options: [{ value: "tunai", label: "Tunai" }, { value: "qris", label: "QRIS / Bank" }], value: "tunai" })}</div>`,
        okText: "Bayar",
        onSubmit: async (d) => { await apiCall("payable_pay", { id, amount: d.amount, method: d.method }); toast("Pembayaran utang tercatat", "success"); reload(); },
      });
    }

    await load();
  };
})();
