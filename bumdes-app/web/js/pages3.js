/* pages3.js — laporan & akuntansi: jurnal, neraca saldo, laba rugi, ekuitas, pajak, gaji */
(function () {
  "use strict";
  window.PAGES = window.PAGES || {};
  const P = window.PAGES;
  const ui = window.ui;
  const S = () => window.app.settings || {};

  function money(v) { return `<span class="num ${v < 0 ? "text-rose-600 dark:text-rose-400" : ""}">${fmt.rp(v)}</span>`; }

  function exportButtons(kind, opts) {
    opts = opts || {};
    const xlsx = opts.noXlsx ? "" : `<button class="btn btn-sm" data-export="${kind}" data-format="xlsx"><span data-icon="file-spreadsheet" class="w-3.5 h-3.5 text-brand-600"></span> Excel</button>`;
    return `<button class="btn btn-sm" data-export="${kind}" data-format="pdf"><span data-icon="file-pdf" class="w-3.5 h-3.5 text-rose-600"></span> PDF F4</button>${xlsx}`;
  }

  function bindExports(root, getRange) {
    root.querySelectorAll("[data-export]").forEach(btn => btn.onclick = async () => {
      const original = btn.innerHTML;
      btn.disabled = true;
      btn.innerHTML = `<span class="w-3.5 h-3.5 border-2 border-current border-t-transparent rounded-full animate-spin"></span> Membuat…`;
      try {
        const range = getRange();
        const res = await apiCall("report_export", {
          kind: btn.dataset.export, format: btn.dataset.format,
          date_from: range.from, date_to: range.to, account_code: range.account_code,
          year: range.year,
        });
        toast(`${btn.dataset.format.toUpperCase()} berhasil dibuat`, "success");
        ui.download(res.url);
      } catch (e) { toast(e.message, "error"); }
      finally { btn.disabled = false; btn.innerHTML = original; window.icons.hydrate(btn); }
    });
  }

  function periodPicker(root, range, onChange) {
    return `<div class="flex flex-wrap items-center gap-1.5" data-range>
      <div class="seg">
        <button class="seg-btn" data-preset="month">Bulan ini</button>
        <button class="seg-btn" data-preset="lastmonth">Bulan lalu</button>
        <button class="seg-btn" data-preset="year">Tahun ini</button>
      </div>
      <span class="inline-flex items-center gap-1 text-ink-400" title="Rentang tanggal laporan"><span data-icon="calendar" class="w-3.5 h-3.5"></span></span>
      <input type="date" class="input input-sm w-[132px]" data-from value="${range.from}" aria-label="Tanggal mulai laporan" />
      <span class="text-[10.5px] text-ink-400">s/d</span>
      <input type="date" class="input input-sm w-[132px]" data-to value="${range.to}" aria-label="Tanggal akhir laporan" />
      <button class="btn btn-sm" data-apply title="Terapkan rentang" aria-label="Terapkan rentang tanggal"><span data-icon="refresh" class="w-3.5 h-3.5"></span></button>
    </div>`;
  }
  function bindPeriod(root, onChange) {
    const box = root.querySelector("[data-range]");
    if (!box) return;
    const from = box.querySelector("[data-from]"), to = box.querySelector("[data-to]");
    box.querySelectorAll("[data-preset]").forEach(b => b.onclick = () => {
      const r = window.ui.computePreset(b.dataset.preset);
      from.value = r.from; to.value = r.to; onChange(r.from, r.to);
    });
    box.querySelector("[data-apply]").onclick = () => onChange(from.value, to.value);
  }

  // =====================================================================
  // JURNAL & BUKU BESAR
  // =====================================================================
  P["/jurnal"] = async function (params, ctx) {
    const root = ctx.root;
    root.innerHTML = ui.skeletonPage();
    let range = { from: fmt.today().slice(0, 8) + "01", to: fmt.today() };
    let tab = "jurnal";

    root.innerHTML = `<div class="animate-slide-up space-y-4">
      ${ui.pageHeader({
        title: "Jurnal & Buku Besar", icon: "book", breadcrumb: "Laporan & Akuntansi",
        sub: "Pencatatan double-entry otomatis dari seluruh transaksi. Setiap jurnal seimbang debit-kredit.",
        actions: `${exportButtons("jurnal").replace(/data-export="jurnal"/g, 'data-export="jurnal"')}`,
      })}
      <div class="flex flex-wrap items-center justify-between gap-2">
        <div class="flex gap-1.5">
          <button class="tab ${tab === "jurnal" ? "active" : ""}" data-tab="jurnal">Jurnal Umum</button>
          <button class="tab ${tab === "buku" ? "active" : ""}" data-tab="buku">Buku Besar</button>
        </div>
        ${periodPicker(root, range, "x")}
      </div>
      <div data-content></div>
    </div>`;

    const content = root.querySelector("[data-content]");
    async function load() {
      root.querySelector("[data-range]").outerHTML = periodPicker(root, range, "x");
      bindPeriod(root, (from, to) => { range = { from, to }; load(); });
      bindExports(root, () => ({ ...range, account_code: window.app._bbAccount }));
      if (tab === "jurnal") {
        const res = await apiCall("report_journal", { date_from: range.from, date_to: range.to });
        const total = res.journals.reduce((a, j) => a + j.total, 0);
        content.innerHTML = ui.card({
          title: "Jurnal Umum", icon: "book", pad: false,
          sub: `${res.journals.length} jurnal · total nilai ${fmt.rp(total)}`,
          actions: `<div class="relative"><span class="absolute left-2.5 top-1/2 -translate-y-1/2 text-ink-400 w-3.5 h-3.5" data-icon="search"></span>
            <input class="input input-sm pl-8 w-[180px]" placeholder="Cari keterangan…" data-jsearch /></div>`,
          body: `<div class="mt-1" data-jtable></div>`,
        });
        window.icons.hydrate(content);
        const drawRows = (list) => {
          content.querySelector("[data-jtable]").innerHTML = ui.table({
            compact: true,
            columns: [
              { label: "Tanggal", render: j => `<div><div class="text-[11.5px] font-medium">${fmt.dateShort(j.biz_date)}</div></div>` },
              { label: "No. Bukti", render: j => `<span class="font-mono text-[11px]">${fmt.escape(j.number)}</span>${j.locked ? `<span data-icon="lock" class="inline-block w-3 h-3 ml-1 text-ink-400 align-middle"></span>` : ""}` },
              { label: "Keterangan", render: j => `<div class="text-[12px] font-medium truncate max-w-[420px]">${fmt.escape(j.description)}</div>
                <span class="badge badge-gray !text-[9px] mt-0.5">${fmt.escape(j.source || "manual")}</span>` },
              { label: "Ref", cls: "hidden md:table-cell", render: j => `<span class="font-mono text-[10px] text-ink-400">${fmt.escape(j.ref || "-")}</span>` },
              { label: "Nilai", cls: "text-right", render: j => `<span class="num font-semibold text-[11.5px]">${fmt.rp(j.total)}</span>` },
              { label: "", cls: "w-10 text-right", render: j => `<button class="icon-btn !w-7 !h-7" data-jview="${j.id}" aria-label="Lihat detail jurnal" title="Lihat detail"><span data-icon="eye" class="w-3.5 h-3.5"></span></button>` },
            ],
            rows: list,
            emptyOpts: { icon: "book", title: "Tidak ada jurnal di periode ini" },
          });
          window.icons.hydrate(content);
          content.querySelectorAll("[data-jview]").forEach(b => b.onclick = () => viewJournal(Number(b.dataset.jview)));
        };
        drawRows(res.journals);
        content.querySelector("[data-jsearch]").addEventListener("input", debounce(e => {
          const q = e.target.value.toLowerCase();
          drawRows(res.journals.filter(j => (j.description || "").toLowerCase().includes(q) || (j.number || "").toLowerCase().includes(q)));
        }, 150));
      } else {
        const { accounts } = await apiCall("accounts", {});
        const current = window.app._bbAccount || "1-100";
        const res = await apiCall("ledger", { account_code: current, date_from: range.from, date_to: range.to });
        content.innerHTML = `<div class="grid grid-cols-1 xl:grid-cols-[280px_1fr] gap-3">
          ${ui.card({ title: "Akun", icon: "list", pad: false, body: `<div class="p-2 space-y-0.5 max-h-[600px] overflow-y-auto">
            ${accounts.map(a => `<button class="w-full flex items-center justify-between gap-2 px-2.5 py-1.5 rounded-lg text-left text-[11.5px] ${a.code === current ? "bg-brand-50 dark:bg-brand-950/50 text-brand-800 dark:text-brand-300 font-semibold" : "hover:bg-ink-100 dark:hover:bg-ink-800"}" data-acc="${a.code}">
              <span class="min-w-0"><span class="font-mono text-[10px] text-ink-400">${a.code}</span><br/><span class="truncate block max-w-[190px]">${fmt.escape(a.name)}</span></span>
              <span class="badge badge-gray !text-[8.5px] !px-1">${a.normal}</span></button>`).join("")}
          </div>` })}
          ${ui.card({
            title: `Buku Besar — ${res.account ? res.account.name : current}`, icon: "book", pad: false,
            sub: `Saldo awal ${fmt.rp(res.opening)} · saldo akhir ${fmt.rp(res.closing)}`,
            body: `<div class="mt-1">${ui.table({
              compact: true,
              columns: [
                { label: "Tanggal", render: r => `<span class="text-[11.5px]">${fmt.dateShort(r.biz_date)}</span>` },
                { label: "No. Bukti", render: r => `<span class="font-mono text-[10.5px]">${fmt.escape(r.number || "")}</span>` },
                { label: "Keterangan", render: r => `<div class="text-[11.5px] truncate max-w-[320px]">${fmt.escape(r.description)}</div>` },
                { label: "Debit", cls: "text-right", render: r => r.debit ? money(r.debit) : `<span class="text-ink-300">—</span>` },
                { label: "Kredit", cls: "text-right", render: r => r.credit ? money(r.credit) : `<span class="text-ink-300">—</span>` },
                { label: "Saldo", cls: "text-right", render: r => `<span class="num font-semibold text-[11.5px]">${fmt.rp(r.balance)}</span>` },
              ],
              rows: res.rows,
              emptyOpts: { icon: "book", title: "Tidak ada mutasi pada akun ini" },
            })}</div>`,
          })}
        </div>`;
        window.icons.hydrate(content);
        content.querySelectorAll("[data-acc]").forEach(b => b.onclick = () => { window.app._bbAccount = b.dataset.acc; load(); });
        bindExports(root, () => ({ ...range, account_code: current }));
      }
    }

    async function viewJournal(id) {
      try {
        const { journal } = await apiCall("journal_get", { id });
        const totalD = journal.lines.reduce((a, l) => a + l.debit, 0);
        window.modal({
          title: `Jurnal ${journal.number}`, icon: "book", size: "lg", footer: false,
          body: `<div class="space-y-3">
            <div class="flex flex-wrap items-center gap-2">
              <span class="badge badge-green">${fmt.escape(journal.source)}</span>
              <span class="text-[11.5px] text-ink-500">${fmt.date(journal.date)}${journal.ref ? " · Ref " + fmt.escape(journal.ref) : ""}</span>
              ${journal.locked ? '<span class="badge badge-blue">Terkunci otomatis</span>' : ""}
            </div>
            <div class="text-[12.5px] font-medium">${fmt.escape(journal.description)}</div>
            <div class="table-wrap rounded-xl border border-ink-200 dark:border-ink-800">
              <table class="tbl tbl-compact"><thead><tr><th>Kode</th><th>Akun</th><th class="text-right">Debit</th><th class="text-right">Kredit</th></tr></thead>
              <tbody>${journal.lines.map(l => `<tr><td class="font-mono text-[10.5px]">${l.account_code}</td><td class="text-[11.5px] ${l.credit ? "pl-5" : ""}">${fmt.escape(l.name)}</td>
                <td class="text-right num text-[11.5px]">${l.debit ? fmt.rp(l.debit) : ""}</td><td class="text-right num text-[11.5px]">${l.credit ? fmt.rp(l.credit) : ""}</td></tr>`).join("")}</tbody>
              <tfoot><tr><td colspan="2" class="text-right">JUMLAH</td><td class="text-right num">${fmt.rp(totalD)}</td><td class="text-right num">${fmt.rp(totalD)}</td></tr></tfoot></table></div>
            <div class="text-[11px] ${journal.locked ? "text-brand-600 dark:text-brand-400" : "text-ink-400"} flex items-center gap-1.5">
              <span data-icon="shield-check" class="w-3.5 h-3.5"></span> ${journal.locked ? "Jurnal otomatis terkunci — seimbang ✓" : "Jurnal manual"}</div>
          </div>`,
        });
      } catch (e) { toast(e.message, "error"); }
    }

    root.querySelectorAll("[data-tab]").forEach(b => b.onclick = () => { tab = b.dataset.tab; load(); });
    await load();
  };

  // =====================================================================
  // NERACA SALDO
  // =====================================================================
  P["/neraca-saldo"] = async function (params, ctx) {
    const root = ctx.root;
    root.innerHTML = ui.skeletonPage();
    let range = { from: fmt.today().slice(0, 8) + "01", to: fmt.today() };

    async function load() {
      const tb = await apiCall("trial_balance", { date_from: range.from, date_to: range.to });
      const rows = tb.rows.filter(r => r.debit || r.credit);
      root.innerHTML = `<div class="animate-slide-up space-y-4">
        ${ui.pageHeader({
          title: "Neraca Saldo", icon: "scale", breadcrumb: "Laporan & Akuntansi",
          sub: `Saldo seluruh akun sampai ${fmt.date(range.to)} · ${tb.total_debit === tb.total_credit ? '<span class="text-brand-600 dark:text-brand-400 font-semibold">SEIMBANG ✓</span>' : '<span class="text-rose-600 font-semibold">TIDAK SEIMBANG</span>'}`,
          actions: exportButtons("neraca_saldo"),
        })}
        <div class="flex flex-wrap items-center justify-between gap-2">
          ${periodPicker(root, range, "x")}
          <div class="flex items-center gap-2 text-[11px] text-ink-500">
            <span class="pill pill-strong">Debit <b class="num ml-1">${fmt.rp(tb.total_debit)}</b></span>
            <span class="pill pill-strong">Kredit <b class="num ml-1">${fmt.rp(tb.total_credit)}</b></span>
          </div>
        </div>
        ${ui.card({
          title: "Daftar Saldo Akun", icon: "scale", pad: false,
          body: `<div class="mt-1">${ui.table({
            compact: true,
            columns: [
              { label: "Kode", render: r => `<span class="font-mono text-[11px] font-semibold">${r.code}</span>` },
              { label: "Nama Akun", render: r => `<span class="text-[12px]">${fmt.escape(r.name)}</span>` },
              { label: "Tipe", cls: "hidden sm:table-cell", render: r => ui.badge(r.type.charAt(0).toUpperCase() + r.type.slice(1), { aset: "blue", kewajiban: "amber", ekuitas: "violet", pendapatan: "green", beban: "rose" }[r.type] || "gray") },
              { label: "Debit", cls: "text-right", render: r => r.debit ? money(r.debit) : "" },
              { label: "Kredit", cls: "text-right", render: r => r.credit ? money(r.credit) : "" },
            ],
            rows,
            footer: `<td colspan="3" class="text-right">JUMLAH</td><td class="text-right num">${fmt.rp(tb.total_debit)}</td><td class="text-right num">${fmt.rp(tb.total_credit)}</td>`,
          })}</div>`,
        })}
      </div>`;
      window.icons.hydrate(root);
      bindPeriod(root, (from, to) => { range = { from, to }; load(); });
      bindExports(root, () => range);
    }
    await load();
  };

  // =====================================================================
  // LABA RUGI & NERACA
  // =====================================================================
  P["/laba-rugi"] = async function (params, ctx) {
    const root = ctx.root;
    root.innerHTML = ui.skeletonPage();
    let range = { from: fmt.today().slice(0, 8) + "01", to: fmt.today() };
    let tab = "laba";

    async function load() {
      const [inc, bs] = await Promise.all([
        apiCall("income_statement", { date_from: range.from, date_to: range.to }),
        apiCall("balance_sheet", { date_to: range.to }),
      ]);
      const margin = inc.total_pendapatan ? (inc.laba_bersih / inc.total_pendapatan) * 100 : 0;
      root.innerHTML = `<div class="animate-slide-up space-y-4">
        ${ui.pageHeader({
          title: "Laba Rugi & Neraca", icon: "bar-chart", breadcrumb: "Laporan & Akuntansi",
          sub: `Laporan keuangan periode ${fmt.dateShort(range.from)} – ${fmt.dateShort(range.to)} · format cetak F4`,
          actions: `${exportButtons("laba_rugi")}<span class="w-px h-5 bg-ink-200 dark:bg-ink-800"></span>${exportButtons("neraca")}`,
        })}
        <div class="flex flex-wrap items-center justify-between gap-2">
          <div class="flex gap-1.5">
            <button class="tab ${tab === "laba" ? "active" : ""}" data-tab="laba">Laba Rugi</button>
            <button class="tab ${tab === "neraca" ? "active" : ""}" data-tab="neraca">Neraca</button>
          </div>
          ${periodPicker(root, range, "x")}
        </div>
        <div class="grid grid-cols-2 lg:grid-cols-4 gap-3">
          ${ui.kpi({ label: "Pendapatan", value: fmt.rp(inc.total_pendapatan), icon: "trending-up", tone: "green", accent: "bg-brand-500", cls: "kpi-money", foot: `<span>HPP ${fmt.rpShort(inc.total_hpp)}</span>` })}
          ${ui.kpi({ label: "Laba Kotor", value: fmt.rp(inc.laba_kotor), icon: "coins", tone: "sky", accent: "bg-sky-500", cls: "kpi-money", foot: `<span>${inc.total_pendapatan ? ((inc.laba_kotor / inc.total_pendapatan) * 100).toFixed(1) : 0}% dari pendapatan</span>` })}
          ${ui.kpi({ label: "Beban Operasional", value: fmt.rp(inc.total_beban_operasional), icon: "truck", tone: "sun", accent: "bg-sun-400" })}
          ${ui.kpi({ label: "Laba Bersih", value: fmt.rp(inc.laba_bersih), icon: "gem", tone: "gold", accent: "bg-gold-500", cls: "kpi-money", foot: `<span>margin ${margin.toFixed(1)}%</span>` })}
        </div>
        <div data-content></div>
      </div>`;
      const content = root.querySelector("[data-content]");
      if (tab === "laba") {
        const section = (title, rows, tone) => `<div class="mb-4 last:mb-0">
          <div class="text-[10.5px] font-bold uppercase tracking-wide text-ink-400 mb-1.5">${title}</div>
          <div class="space-y-1">${rows.length ? rows.map(r => `<div class="flex items-center justify-between gap-3 text-[12px] py-1 border-b border-dashed border-ink-200/70 dark:border-ink-800 last:border-0">
            <span class="flex items-center gap-2 min-w-0"><span class="font-mono text-[9.5px] text-ink-400">${r.code}</span><span class="truncate">${fmt.escape(r.name)}</span></span>
            <span class="num shrink-0">${fmt.rp(r.amount)}</span></div>`).join("") : `<div class="text-[11.5px] text-ink-400 italic">Tidak ada</div>`}</div>
          <div class="flex justify-between mt-1.5 pt-1.5 border-t border-ink-300 dark:border-ink-600 text-[12px] font-semibold"><span>${title}</span><span class="num">${fmt.rp(tone)}</span></div>
        </div>`;
        content.innerHTML = `<div class="grid grid-cols-1 xl:grid-cols-[1.2fr_1fr] gap-3 items-start">
          ${ui.card({
            title: "Laporan Laba Rugi", icon: "bar-chart", sub: `${fmt.date(range.from)} – ${fmt.date(range.to)}`,
            actions: exportButtons("laba_rugi"),
            body: `<div>
              ${section("Pendapatan", inc.pendapatan.filter(p => !p.contra).map(p => ({ code: p.code, name: p.name, amount: p.amount })).concat(inc.total_kontra ? [{ code: "4-170", name: "Diskon & Retur", amount: -inc.total_kontra }] : []), inc.total_pendapatan)}
              ${section("Harga Pokok Penjualan", inc.hpp, inc.total_hpp)}
              <div class="flex justify-between items-center px-3 py-2.5 rounded-xl bg-brand-600 text-white mb-4">
                <span class="text-[12px] font-bold">LABA KOTOR</span><span class="text-[16px] font-bold num">${fmt.rp(inc.laba_kotor)}</span></div>
              ${section("Beban Operasional", inc.beban.filter(b => b.category === "operasional"), inc.total_beban_operasional)}
              ${section("Beban Non-Operasional (Pajak & Bagi Hasil)", inc.beban_non_operasional, inc.total_beban_non_operasional)}
              <div class="flex justify-between items-center px-3 py-2.5 rounded-xl ${inc.laba_bersih >= 0 ? "bg-brand-600" : "bg-rose-600"} text-white">
                <span class="text-[12px] font-bold">LABA / RUGI BERSIH</span><span class="text-[16px] font-bold num">${fmt.rp(inc.laba_bersih)}</span></div>
            </div>`,
          })}
          ${ui.card({
            title: "Pendapatan per Unit Usaha", icon: "pie-chart", sub: "Kontribusi terhadap omzet",
            body: `<div data-unit-chart>Memuat…</div>`,
          })}
        </div>`;
        apiCall("income_by_unit", { date_from: range.from, date_to: range.to }).then(res => {
          const colors = ["#059669", "#0aabf0", "#d69e27", "#eab308", "#9a6a3a", "#f59e0b"];
          const items = res.rows.map((r, i) => ({ label: r.name, value: Number(r.revenue) || 0, color: colors[i % colors.length] }));
          const box = content.querySelector("[data-unit-chart]");
          if (box) box.innerHTML = items.length ? `<div class="flex items-center gap-4">${ui.donutChart(items, { centerValue: fmt.rpShort(items.reduce((a, b) => a + b.value, 0)).replace("Rp ", ""), centerLabel: "total" })}</div>
            <div class="mt-3 space-y-1.5">${res.rows.map(r => `<div class="flex items-center justify-between text-[11px]"><span class="text-ink-500">${fmt.escape(r.name)}</span>
              <span class="text-ink-400">${r.trx} trx · margin <b class="num text-ink-700 dark:text-ink-200">${fmt.rp(r.revenue - r.cost)}</b></span></div>`).join("")}</div>` : ui.empty({ title: "Belum ada penjualan" });
        });
      } else {
        content.innerHTML = `<div class="grid grid-cols-1 xl:grid-cols-2 gap-3">
          ${bsCard("ASET", bs.aset, bs.total_aset, "sky")}
          <div class="space-y-3">
            ${bsCard("KEWAJIBAN", bs.kewajiban, bs.total_kewajiban, "amber")}
            ${bsCard("EKUITAS", bs.ekuitas, bs.total_ekuitas, "violet", `${bs.balance_ok ? '<span class="badge badge-green">SEIMBANG ✓</span>' : '<span class="badge badge-red">SELISIH ' + fmt.rp(bs.selisih) + '</span>'}`)}
            <div class="card card-pad flex items-center justify-between bg-brand-ribbon !border-0 text-white shadow-gold">
              <div><div class="text-[10px] uppercase tracking-wide text-white/70">Total Pasiva</div>
                <div class="text-[10px] text-white/60 mt-0.5">Kewajiban ${fmt.rp(bs.total_kewajiban)} + Ekuitas ${fmt.rp(bs.total_ekuitas)}</div></div>
              <div class="text-[18px] font-bold num">${fmt.rp(bs.total_pasiva)}</div>
            </div>
          </div>
        </div>`;
      }
      window.icons.hydrate(root);
      bindPeriod(root, (from, to) => { range = { from, to }; load(); });
      bindExports(root, () => ({ ...range }));
    }

    function bsCard(title, rows, total, tone, extra) {
      return `<div class="card">
        <div class="card-hd"><div class="min-w-0"><h3 class="card-title">${title}</h3>${extra ? `<div class="text-[10.5px] mt-1">${extra}</div>` : ""}</div></div>
        <div class="px-5 pb-4 space-y-1">
          ${rows.length ? rows.map(r => `<div class="flex items-center justify-between gap-3 text-[12px] py-1 border-b border-dashed border-ink-200/70 dark:border-ink-800 last:border-0">
            <span class="flex items-center gap-2 min-w-0"><span class="font-mono text-[9.5px] text-ink-400">${r.code}</span><span class="truncate">${fmt.escape(r.name)}</span></span>
            <span class="num shrink-0">${fmt.rp(r.amount)}</span></div>`).join("") : `<div class="text-[11.5px] text-ink-400 italic py-1">Tidak ada saldo</div>`}
          <div class="flex justify-between pt-2 border-t border-ink-300 dark:border-ink-600 text-[12.5px] font-bold"><span>Total ${title}</span><span class="num">${fmt.rp(total)}</span></div>
        </div>
      </div>`;
    }

    root.querySelectorAll("[data-tab]").forEach(b => b.onclick = () => { tab = b.dataset.tab; load(); });
    await load();
  };

  // =====================================================================
  // EKUITAS & ARUS KAS
  // =====================================================================
  P["/ekuitas"] = async function (params, ctx) {
    const root = ctx.root;
    root.innerHTML = ui.skeletonPage();
    let range = { from: fmt.today().slice(0, 8) + "01", to: fmt.today() };
    let tab = "ekuitas";

    async function load() {
      const [eq, cf] = await Promise.all([
        apiCall("equity_statement", { date_from: range.from, date_to: range.to }),
        apiCall("cash_flow", { date_from: range.from, date_to: range.to }),
      ]);
      root.innerHTML = `<div class="animate-slide-up space-y-4">
        ${ui.pageHeader({
          title: "Ekuitas & Arus Kas", icon: "trending-up", breadcrumb: "Laporan & Akuntansi",
          sub: "Perubahan ekuitas dan aliran kas metode langsung dari mutasi akun kas & bank.",
          actions: `${exportButtons("ekuitas", { noXlsx: false })}<span class="w-px h-5 bg-ink-200 dark:bg-ink-800"></span>${exportButtons("arus_kas")}`,
        })}
        <div class="flex flex-wrap items-center justify-between gap-2">
          <div class="flex gap-1.5">
            <button class="tab ${tab === "ekuitas" ? "active" : ""}" data-tab="ekuitas">Perubahan Ekuitas</button>
            <button class="tab ${tab === "kas" ? "active" : ""}" data-tab="kas">Arus Kas</button>
          </div>
          ${periodPicker(root, range, "x")}
        </div>
        <div data-content></div>
      </div>`;
      const content = root.querySelector("[data-content]");
      if (tab === "ekuitas") {
        content.innerHTML = ui.card({
          title: "Laporan Perubahan Ekuitas", icon: "trending-up", pad: false, sub: `${fmt.date(range.from)} – ${fmt.date(range.to)}`,
          body: `<div class="mt-1">${ui.table({
            compact: true,
            columns: [
              { label: "Komponen Ekuitas", render: r => `<span class="text-[11.5px] font-medium">${fmt.escape(r.name)}</span>` },
              { label: "Saldo Awal", cls: "text-right", render: r => money(r.opening) },
              { label: "Penambahan", cls: "text-right", render: r => r.add ? `<span class="num text-brand-600 dark:text-brand-400">${fmt.rp(r.add)}</span>` : "" },
              { label: "Pengurangan", cls: "text-right", render: r => r.reduce ? `<span class="num text-rose-600 dark:text-rose-400">${fmt.rp(r.reduce)}</span>` : "" },
              { label: "Saldo Akhir", cls: "text-right", render: r => `<span class="num font-semibold">${fmt.rp(r.closing)}</span>` },
            ],
            rows: eq.rows,
            footer: `<td class="text-right">TOTAL</td><td class="text-right num">${fmt.rp(eq.total_opening)}</td><td class="text-right num">${fmt.rp(eq.total_add)}</td><td class="text-right num">${fmt.rp(eq.total_reduce)}</td><td class="text-right num">${fmt.rp(eq.total_closing)}</td>`,
          })}</div>
          <div class="px-4 pb-4 pt-2">
            <div class="flex items-center justify-between rounded-xl bg-ink-50 dark:bg-ink-800/60 px-3 py-2.5">
              <div><div class="text-[11px] font-semibold text-ink-600 dark:text-ink-300">Laba/Rugi periode berjalan</div>
                <div class="text-[10px] text-ink-400">masuk ke ekuitas sebagai laba tahun berjalan</div></div>
              <span class="num font-bold text-[15px] ${eq.laba_berjalan >= 0 ? "text-brand-600 dark:text-brand-400" : "text-rose-600"}">${fmt.rp(eq.laba_berjalan)}</span>
            </div>
          </div>`,
        });
      } else {
        const cashRow = (label, v, bold, sign) => `<div class="flex items-center justify-between py-1.5 ${bold ? "font-semibold" : ""} text-[12px] ${bold ? "border-t border-ink-300 dark:border-ink-600" : "border-b border-dashed border-ink-200/60 dark:border-ink-800/60"}">
          <span class="${bold ? "" : "text-ink-500"}">${label}</span><span class="num ${sign === "-" ? "text-rose-600 dark:text-rose-400" : sign === "+" ? "text-brand-600 dark:text-brand-400" : ""}">${sign === "-" ? "-" : ""}${fmt.rp(v)}</span></div>`;
        content.innerHTML = `<div class="grid grid-cols-1 xl:grid-cols-[420px_1fr] gap-3 items-start">
          ${ui.card({
            title: "Laporan Arus Kas", icon: "coins", sub: "Metode langsung",
            body: `<div>
              ${cashRow("Saldo kas awal periode", cf.saldo_awal, true)}
              ${["operasi", "investasi", "pendanaan"].map(key => {
                const labels = { operasi: "Aktivitas Operasi", investasi: "Aktivitas Investasi", pendanaan: "Aktivitas Pendanaan" };
                const sec = cf[key];
                return `<div class="mt-2.5">
                  <div class="text-[10.5px] font-bold uppercase tracking-wide text-ink-400">${labels[key]}</div>
                  ${cashRow("Penerimaan", sec.masuk, false, "+")}
                  ${cashRow("Pengeluaran", sec.keluar, false, "-")}
                  ${cashRow("Arus kas neto", sec.neto, true)}
                </div>`;
              }).join("")}
              <div class="mt-3">${cashRow("Kenaikan (penurunan) kas", cf.kenaikan, true)}
              ${cashRow("SALDO KAS AKHIR", cf.saldo_akhir, true)}</div>
              <div class="mt-2 text-[10px] text-ink-400 flex items-center gap-1"><span data-icon="shield-check" class="w-3 h-3 text-brand-500"></span> Teverifikasi terhadap saldo buku kas</div>
            </div>`,
          })}
          ${ui.card({
            title: "Rincian Mutasi Kas & Bank", icon: "list", pad: false, sub: `${cf.details.operasi.masuk.length + cf.details.operasi.keluar.length + cf.details.investasi.masuk.length + cf.details.investasi.keluar.length + cf.details.pendanaan.masuk.length + cf.details.pendanaan.keluar.length} transaksi kas`,
            body: `<div class="mt-1 max-h-[560px] overflow-y-auto">${ui.table({
              compact: true,
              columns: [
                { label: "Tanggal", render: r => `<span class="text-[11px]">${fmt.dateShort(r.date)}</span>` },
                { label: "Uraian", render: r => `<span class="text-[11px] truncate block max-w-[260px]">${fmt.escape(r.desc)}</span>` },
                { label: "Kategori", render: r => ui.badge(r.cat || "-", "gray") },
                { label: "Masuk/Keluar", cls: "text-right", render: r => `<span class="num ${r.dir === "in" ? "text-brand-600 dark:text-brand-400" : "text-rose-600 dark:text-rose-400"}">${r.dir === "in" ? "+" : "-"}${fmt.rp(r.amount)}</span>` },
              ],
              rows: ["operasi", "investasi", "pendanaan"].flatMap(cat => [
                ...cf.details[cat].masuk.map(x => ({ ...x, cat, dir: "in" })),
                ...cf.details[cat].keluar.map(x => ({ ...x, cat, dir: "out" })),
              ]).sort((a, b) => (a.date > b.date ? 1 : -1)),
              emptyOpts: { icon: "coins", title: "Tidak ada mutasi kas" },
            })}</div>`,
          })}
        </div>`;
      }
      window.icons.hydrate(root);
      bindPeriod(root, (from, to) => { range = { from, to }; load(); });
      bindExports(root, () => ({ ...range }));
    }
    root.querySelectorAll("[data-tab]").forEach(b => b.onclick = () => { tab = b.dataset.tab; load(); });
    await load();
  };

  // =====================================================================
  // PAJAK & BAGI HASIL
  // =====================================================================
  P["/pajak"] = async function (params, ctx) {
    const root = ctx.root;
    root.innerHTML = ui.skeletonPage();
    let year = new Date().getFullYear();

    async function load() {
      const [ys, cl] = await Promise.all([
        apiCall("year_summary", { year }),
        apiCall("closings", {}),
      ]);
      const tax = ys.tax;
      let detail = { payments: [], outstanding: { pph_paid: 0, pades_paid: 0 } };
      if (tax) detail = await apiCall("tax_detail", { year });
      const s = S();
      const pphRate = Number(s.pph_rate || 0.5);
      root.innerHTML = `<div class="animate-slide-up space-y-4">
        ${ui.pageHeader({
          title: "Pajak & Bagi Hasil Desa", icon: "shield", breadcrumb: "Laporan & Akuntansi",
          sub: `PPh Final UMKM ${pphRate}% dari omzet (bukan PPN) · Bagi Hasil Desa (PADes) · tutup buku akhir Desember 00:00`,
          actions: `<div class="flex items-center gap-1.5">
            <input class="input input-sm w-[92px] num text-center" type="number" value="${year}" data-year min="2020" max="2100" aria-label="Tahun pajak" />
            ${exportButtons("pajak", { noXlsx: false })}
            ${!tax ? `<button class="btn btn-sm btn-primary" data-close-year><span data-icon="lock" class="w-3.5 h-3.5"></span> Tutup Buku ${year}</button>` : ""}
          </div>`,
        })}
        <div class="grid grid-cols-2 lg:grid-cols-4 gap-3">
          ${ui.kpi({ label: `Omzet ${year}`, value: fmt.rp(ys.summary.omzet), icon: "trending-up", tone: "green", accent: "bg-brand-500", cls: "kpi-money", foot: `<span>kas terealisasi ${fmt.rpShort(ys.summary.omzet_kas)}</span>` })}
          ${ui.kpi({ label: `PPh Final ${pphRate}%`, value: fmt.rp(tax ? tax.pph_amount : ys.preview.pph), icon: "percent", tone: "sun", accent: "bg-sun-400", foot: tax ? `<span>disetor ${fmt.rpShort(detail.outstanding.pph_paid || 0)}</span>` : `<span>estimasi otomatis</span>` })}
          ${ui.kpi({ label: "Bagi Hasil Desa (PADes)", value: fmt.rp(tax ? tax.pades_amount : ys.preview.pades), icon: "crown", tone: "gold", accent: "bg-gold-500", cls: "kpi-money", foot: `<span>mode ${fmt.escape(s.pades_mode || "persen")}</span>` })}
          ${ui.kpi({ label: "Cadangan Kas BUMDes", value: fmt.rp(tax ? tax.kas_bumdes_amount : ys.preview.kas_bumdes), icon: "coins", tone: "green", accent: "bg-brand-500", cls: "kpi-money", foot: `<span>${s.kas_bumdes_rate || 8}% dari omzet</span>` })}
        </div>
        <div class="grid grid-cols-1 xl:grid-cols-[1.15fr_1fr] gap-3 items-start">
          ${ui.card({
            title: tax ? `Perhitungan Tutup Buku ${year}` : `Estimasi & Parameter ${year}`, icon: "calc",
            sub: tax ? `Dibuat otomatis ${fmt.dateTime(tax.created_at)} · status ${tax.status}` : "Belum tutup buku — nilai masih estimasi berdasarkan pengaturan",
            body: `<div class="space-y-1.5 text-[12px]">
              ${[
                ["Omzet tahunan (seluruh penjualan)", ys.summary.omzet, true],
                ["Omzet kas terealisasi (tunai + QRIS)", ys.summary.omzet_kas],
                ["Laba bersih sebelum pajak", ys.summary.laba_bersih],
                [`PPh Final UMKM ${pphRate}% × omzet`, tax ? tax.pph_amount : ys.preview.pph, true],
                [`Bagi Hasil Desa — mode ${fmt.escape(s.pades_mode || "persen")}`, tax ? tax.pades_amount : ys.preview.pades, true],
                [`Cadangan Kas BUMDes ${s.kas_bumdes_rate || 8}%`, tax ? tax.kas_bumdes_amount : ys.preview.kas_bumdes],
              ].map(([l, v, b]) => `<div class="flex items-center justify-between py-1.5 ${b ? "border-b border-dashed border-ink-200/70 dark:border-ink-800" : ""}">
                <span class="text-ink-500">${l}</span><span class="num ${b ? "font-semibold" : ""}">${fmt.rp(v)}</span></div>`).join("")}
              <div class="flex items-center justify-between pt-2">
                <span class="font-bold">Laba bersih setelah pajak & bagi hasil</span>
                <span class="num font-bold text-[15px] ${(tax ? tax.net_profit : ys.summary.laba_bersih - ys.preview.pph - ys.preview.pades) >= 0 ? "text-brand-600 dark:text-brand-400" : "text-rose-600"}">${fmt.rp(tax ? tax.net_profit : ys.summary.laba_bersih - ys.preview.pph - ys.preview.pades)}</span></div>
            </div>
            <div class="mt-3 rounded-xl bg-sun-50 dark:bg-sun-950/30 border border-sun-200 dark:border-sun-900 p-3 text-[11px] text-sun-800 dark:text-sun-300 leading-relaxed">
              <b>Catatan:</b> PPh Final UMKM dihitung 0,5% dari omzet sesuai PP 55/2022. Mode PADes dapat diubah di Pengaturan: persentase omzet, nominal tetap, atau kas terealisasi (memperhitungkan piutang bon).
            </div>`,
          })}
          ${ui.card({
            title: "Penyetoran Pajak & PADes", icon: "banknote",
            body: tax ? `<div class="space-y-3">
                <div class="grid grid-cols-2 gap-2.5">
                  ${[["pph", "PPh Final", tax.pph_amount, detail.outstanding.pph_paid || 0], ["pades", "PADes", tax.pades_amount, detail.outstanding.pades_paid || 0]].map(([kind, label, total, paid]) => `
                    <div class="rounded-xl border border-ink-200 dark:border-ink-700 p-3">
                      <div class="text-[10.5px] uppercase font-semibold text-ink-400">${label}</div>
                      <div class="text-[15px] font-bold num mt-0.5">${fmt.rp(total)}</div>
                      <div class="text-[10.5px] text-ink-400 mt-0.5">Disetor ${fmt.rp(paid)} · sisa <b class="${total - paid > 0 ? "text-sun-600 dark:text-sun-400" : "text-brand-600 dark:text-brand-400"}">${fmt.rp(total - paid)}</b></div>
                      ${total - paid > 0 ? `<button class="btn btn-xs w-full mt-2" data-pay-tax="${kind}">Setor ${label}</button>` : `<span class="badge badge-green mt-2">LUNAS</span>`}
                    </div>`).join("")}
                </div>
                <div class="text-[10px] uppercase font-semibold text-ink-400 pt-1">Riwayat penyetoran</div>
                <div class="space-y-1">${(detail.payments || []).length ? detail.payments.map(p => `<div class="flex items-center justify-between text-[11px] rounded-lg border border-ink-200/70 dark:border-ink-800 px-2.5 py-1.5">
                  <span class="text-ink-500">${p.kind === "pph" ? "PPh Final" : "PADes"} · ${fmt.dateShort(p.date)}</span><span class="num font-semibold">${fmt.rp(p.amount)}</span></div>`).join("") : `<div class="text-[11px] text-ink-400 italic">Belum ada penyetoran</div>`}</div>
              </div>` : `<div class="text-[11.5px] text-ink-500">Tutup buku tahun <b>${year}</b> terlebih dahulu untuk membuat jurnal pajak & bagi hasil secara otomatis (tanggal 31 Desember 23:59).</div>`,
          })}
        </div>
        ${ui.card({
          title: "Riwayat Tutup Buku", icon: "history", pad: false, sub: "Tutup buku bulanan otomatis tiap tanggal 1, tahunan tiap Januari",
          body: `<div class="mt-1">${ui.table({
            compact: true,
            columns: [
              { label: "Periode", render: r => `<span class="text-[11.5px] font-medium">${r.type === "tahunan" ? "Tahun " + r.period : fmt.month(r.period)}</span>` },
              { label: "Jenis", render: r => ui.badge(r.type === "tahunan" ? "TAHUNAN" : "BULANAN", r.type === "tahunan" ? "violet" : "blue") },
              { label: "Ditutup pada", render: r => `<span class="text-[11px] text-ink-500">${fmt.dateTime(r.closed_at)}</span>` },
              { label: "Omzet", cls: "text-right", render: r => `<span class="num text-[11.5px]">${fmt.rp(r.summary.omzet || 0)}</span>` },
              { label: "Laba Bersih", cls: "text-right", render: r => `<span class="num text-[11.5px] font-semibold">${fmt.rp(r.type === "tahunan" ? r.summary.net_profit : (r.summary.laba_bersih || 0))}</span>` },
            ],
            rows: cl.closings.concat ? cl.closings : [],
            emptyOpts: { icon: "history", title: "Belum ada riwayat tutup buku" },
          })}</div>`,
        })}
      </div>`;
      window.icons.hydrate(root);
      bindExports(root, () => ({ from: `${year}-01-01`, to: `${year}-12-31`, year }));
      root.querySelector("[data-year]").onchange = e => { year = Number(e.target.value) || year; load(); };
      const closeBtn = root.querySelector("[data-close-year]");
      if (closeBtn) closeBtn.onclick = async () => {
        const ok = await confirmDialog({
          title: `Tutup Buku Tahun ${year}?`, detail: `Omzet: <b>${fmt.rp(ys.summary.omzet)}</b> · PPh ${fmt.rp(ys.preview.pph)} · PADes ${fmt.rp(ys.preview.pades)}`,
          message: "Jurnal PPh Final, bagi hasil desa, dan cadangan kas akan dibuat otomatis. Tindakan ini tidak dapat dibatalkan.",
          okText: "Ya, tutup buku", danger: true,
        });
        if (!ok) return;
        try { await apiCall("close_year", { year }); toast(`Tutup buku tahun ${year} selesai`, "success"); load(); window.refreshHeaderData(); }
        catch (e) { toast(e.message, "error"); }
      };
      root.querySelectorAll("[data-pay-tax]").forEach(b => b.onclick = () => {
        const kind = b.dataset.payTax;
        const max = kind === "pph" ? (detail.outstanding.pph || 0) - (detail.outstanding.pph_paid || 0) : (detail.outstanding.pades || 0) - (detail.outstanding.pades_paid || 0);
        ui.formModal({
          title: `Setor ${kind === "pph" ? "PPh Final" : "PADes"} ${year}`, icon: "banknote", size: "sm",
          body: `${ui.moneyInput({ label: "Nominal setoran", name: "amount", value: max })}
            <div class="grid grid-cols-2 gap-2.5 mt-3">${ui.input({ label: "Metode", name: "method", type: "select", options: [{ value: "tunai", label: "Tunai" }, { value: "qris", label: "QRIS / Bank" }], value: "tunai" })}
            ${ui.input({ label: "Tanggal", name: "date", type: "date", value: fmt.today() })}</div>
            <div class="mt-3">${ui.input({ label: "Catatan", name: "note" })}</div>`,
          okText: "Simpan Penyetoran",
          onSubmit: async (d) => { await apiCall("tax_pay", { year, kind, ...d }); toast("Penyetoran tercatat", "success"); load(); },
        });
      });
    }
    await load();
  };

  // =====================================================================
  // SLIP GAJI PENGURUS
  // =====================================================================
  P["/gaji"] = async function (params, ctx) {
    const root = ctx.root;
    root.innerHTML = ui.skeletonPage();
    let period = fmt.monthNow();

    async function load() {
      const [res, emps] = await Promise.all([apiCall("payrolls", { period }), apiCall("employees", {})]);
      const total = res.payrolls.reduce((a, p) => a + p.total, 0);
      const unpaid = res.payrolls.filter(p => p.status !== "DIBAYAR").length;
      root.innerHTML = `<div class="animate-slide-up space-y-4">
        ${ui.pageHeader({
          title: "Slip Gaji Pengurus", icon: "briefcase", breadcrumb: "Laporan & Akuntansi",
          sub: "Gaji pokok default Rp 500.000 + tunjangan − potongan. Otomatis terjurnal ke beban gaji (6-100).",
          actions: `<button class="btn btn-sm" data-emp><span data-icon="users" class="w-3.5 h-3.5"></span> Data Pengurus</button>
            <button class="btn btn-primary btn-sm" data-add><span data-icon="plus" class="w-3.5 h-3.5"></span> Buat Slip Gaji</button>`,
        })}
        <div class="grid grid-cols-2 lg:grid-cols-4 gap-3">
          ${ui.kpi({ label: "Slip Gaji Periode Ini", value: res.payrolls.length, icon: "file-text", tone: "blue", accent: "bg-sky-500", foot: `<span>${fmt.month(period)}</span>` })}
          ${ui.kpi({ label: "Total Gaji", value: fmt.rp(total), icon: "coins", tone: "green", accent: "bg-brand-500" })}
          ${ui.kpi({ label: "Belum Dibayar", value: unpaid, icon: "clock", tone: "sun", accent: "bg-sun-500" })}
          ${ui.kpi({ label: "Pengurus Aktif", value: emps.employees.filter(e => e.active).length, icon: "users", tone: "sky", accent: "bg-sky-500" })}
        </div>
        <div class="flex flex-wrap items-center justify-between gap-2">
          <div class="flex items-center gap-1.5">
            <input type="month" class="input input-sm w-[160px]" value="${period}" data-period aria-label="Periode penggajian" />
            <button class="btn btn-sm" data-refresh aria-label="Muat ulang data" title="Muat ulang"><span data-icon="refresh" class="w-3.5 h-3.5"></span></button>
          </div>
          <div class="text-[11px] text-ink-500">Periode <b>${fmt.month(period)}</b></div>
        </div>
        ${ui.card({
          title: "Daftar Slip Gaji", icon: "briefcase", pad: false,
          body: `<div class="mt-1">${ui.table({
            compact: true,
            columns: [
              { label: "No. Slip", render: p => `<span class="font-mono text-[11px] font-semibold">${fmt.escape(p.number)}</span><div class="text-[10px] text-ink-400">${fmt.dateShort(p.date)}</div>` },
              { label: "Penerima", render: p => `<div class="flex items-center gap-2">${ui.avatar(p.employee_name, "w-7 h-7 text-[9px]")}<div><div class="text-[11.5px] font-semibold">${fmt.escape(p.employee_name)}</div><div class="text-[10px] text-ink-400">${fmt.escape(p.position || "")}</div></div></div>` },
              { label: "Gaji Pokok", cls: "text-right hidden md:table-cell", render: p => `<span class="num text-[11px]">${fmt.rp(p.base_salary)}</span>` },
              { label: "Tunjangan", cls: "text-right hidden lg:table-cell", render: p => `<span class="num text-[11px] text-brand-600 dark:text-brand-400">${fmt.rp(p.tunjangan)}</span>` },
              { label: "Potongan", cls: "text-right hidden lg:table-cell", render: p => `<span class="num text-[11px] text-rose-600 dark:text-rose-400">${fmt.rp(p.potongan)}</span>` },
              { label: "Total Diterima", cls: "text-right", render: p => `<span class="num font-bold text-[12px]">${fmt.rp(p.total)}</span>` },
              { label: "Status", render: p => p.status === "DIBAYAR" ? ui.badge("DIBAYAR", "green") : ui.badge("DIBUAT", "amber") },
              { label: "", cls: "w-28 text-right", render: p => `<div class="flex justify-end gap-1">
                <button class="icon-btn !w-7 !h-7" data-pdf="${p.id}" title="PDF F4"><span data-icon="file-pdf" class="w-3.5 h-3.5"></span></button>
                ${p.status !== "DIBAYAR" ? `<button class="icon-btn !w-7 !h-7" data-pay="${p.id}" title="Bayar"><span data-icon="banknote" class="w-3.5 h-3.5"></span></button>` : ""}
              </div>` },
            ],
            rows: res.payrolls,
            emptyOpts: {
              icon: "briefcase",
              title: `Belum ada slip gaji untuk ${fmt.month(period)}`,
              sub: "Buat slip gaji baru, atau pilih periode lain di atas. Slip otomatis terjurnal ke beban gaji (6-100).",
              action: `<button class="btn btn-sm btn-primary mt-1" data-add-2><span data-icon="plus" class="w-3.5 h-3.5"></span> Buat Slip Gaji</button>`,
            },
          })}</div>`,
        })}
      </div>`;
      window.icons.hydrate(root);
      root.querySelector("[data-period]").onchange = e => { period = e.target.value; load(); };
      root.querySelector("[data-refresh]").onclick = () => load();
      root.querySelector("[data-add]").onclick = () => openCreate(res.employees);
      const add2 = root.querySelector("[data-add-2]");
      if (add2) add2.onclick = () => openCreate(res.employees);
      root.querySelector("[data-emp]").onclick = () => openEmployees(emps.employees);
      root.querySelectorAll("[data-pdf]").forEach(b => b.onclick = async () => {
        try { const r = await apiCall("payroll_pdf", { id: Number(b.dataset.pdf) }); toast("Slip gaji PDF (F4) dibuat", "success"); ui.download(r.url); }
        catch (e) { toast(e.message, "error"); }
      });
      root.querySelectorAll("[data-pay]").forEach(b => b.onclick = async () => {
        const ok = await confirmDialog({ title: "Bayar slip gaji?", message: "Jurnal pembayaran gaji akan dibuat otomatis (utang gaji → kas).", okText: "Ya, bayar" });
        if (!ok) return;
        try { await apiCall("payroll_pay", { id: Number(b.dataset.pay) }); toast("Gaji dibayarkan", "success"); load(); window.refreshHeaderData(); }
        catch (e) { toast(e.message, "error"); }
      });
    }

    function openCreate(employees) {
      if (!employees.length) return toast("Tambahkan data pengurus terlebih dahulu", "warn");
      const opts = employees.map(e => ({ value: e.id, label: `${e.name} — ${e.position || "-"}` }));
      ui.formModal({
        title: "Buat Slip Gaji", icon: "briefcase", size: "md",
        body: `<div class="grid grid-cols-2 gap-3">
          <div class="col-span-2">${ui.input({ label: "Penerima", name: "employee_id", type: "select", options: opts, value: opts[0].value, attrs: "data-emp-sel" })}</div>
          <div>${ui.input({ label: "Periode", name: "period", type: "month", value: period })}</div>
          <div>${ui.input({ label: "Tanggal Slip", name: "date", type: "date", value: fmt.today() })}</div>
          ${ui.moneyInput({ label: "Gaji Pokok", name: "base_salary", value: employees[0].base_salary || S().slip_gaji_pokok || 500000, attrs: "data-bs" })}
          ${ui.moneyInput({ label: "Tunjangan", name: "tunjangan", value: employees[0].tunjangan || 0, attrs: "data-tj" })}
          ${ui.moneyInput({ label: "Potongan", name: "potongan", value: employees[0].potongan || 0, attrs: "data-pt" })}
          <div class="flex items-end"><div class="w-full rounded-xl bg-brand-50 dark:bg-brand-950/30 border border-brand-200 dark:border-brand-900 px-3 py-2 flex justify-between items-baseline">
            <span class="text-[10.5px] font-semibold text-brand-800 dark:text-brand-300">TOTAL</span><span class="num font-bold text-[15px] text-brand-700 dark:text-brand-300" data-total-slip>Rp 0</span></div></div>
        </div>`,
        okText: "Buat Slip Gaji",
        onSubmit: async (d) => {
          const res = await apiCall("payroll_create", { payroll: d });
          toast("Slip gaji dibuat & terjurnal otomatis", "success");
          load();
          const pdf = await apiCall("payroll_pdf", { id: res.payroll.id });
          ui.download(pdf.url);
        },
        onMount: ({ wrap }) => {
          const sel = wrap.querySelector("[data-emp-sel]");
          const bs = wrap.querySelector("[data-bs]"), tj = wrap.querySelector("[data-tj]"), pt = wrap.querySelector("[data-pt]");
          const total = () => wrap.querySelector("[data-total-slip]").textContent = fmt.rp((fmt.parse(bs.value) || 0) + (fmt.parse(tj.value) || 0) - (fmt.parse(pt.value) || 0));
          sel.onchange = () => {
            const e = employees.find(x => String(x.id) === sel.value);
            bs.value = fmt.num(e.base_salary); tj.value = fmt.num(e.tunjangan); pt.value = fmt.num(e.potongan); total();
          };
          [bs, tj, pt].forEach(i => i.addEventListener("input", total));
          total();
        },
      });
    }

    function openEmployees(list) {
      window.modal({
        title: "Data Pengurus / Karyawan", icon: "users", size: "lg",
        body: `<div class="space-y-2" data-emps>
          ${list.map(e => `<div class="flex items-center gap-2.5 rounded-xl border border-ink-200 dark:border-ink-800 px-3 py-2">
            ${ui.avatar(e.name, "w-8 h-8 text-[10px]")}
            <div class="min-w-0 flex-1"><div class="text-[12px] font-semibold">${fmt.escape(e.name)}</div><div class="text-[10.5px] text-ink-400">${fmt.escape(e.position || "-")} · pokok ${fmt.rp(e.base_salary)}</div></div>
            <button class="icon-btn !w-7 !h-7" data-eedit="${e.id}" aria-label="Ubah data karyawan" title="Ubah"><span data-icon="edit" class="w-3.5 h-3.5"></span></button>
          </div>`).join("")}
        </div>
        <button class="btn btn-sm btn-primary mt-3" data-eadd><span data-icon="plus" class="w-3.5 h-3.5"></span> Tambah Pengurus</button>`,
        footer: false,
        onMount: ({ wrap, close }) => {
          const empForm = (e) => {
            e = e || {};
            ui.formModal({
              title: e.id ? "Ubah Pengurus" : "Tambah Pengurus", icon: "users",
              body: `${ui.input({ label: "Nama", name: "name", value: e.name, required: true })}
                <div class="mt-3">${ui.input({ label: "Jabatan", name: "position", value: e.position, placeholder: "Ketua / Bendahara / Kasir" })}</div>
                <div class="grid grid-cols-3 gap-2.5 mt-3">${ui.moneyInput({ label: "Gaji Pokok", name: "base_salary", value: e.base_salary || 500000 })}
                  ${ui.moneyInput({ label: "Tunjangan", name: "tunjangan", value: e.tunjangan || 0 })}
                  ${ui.moneyInput({ label: "Potongan", name: "potongan", value: e.potongan || 0 })}</div>
                <div class="mt-3">${ui.input({ label: "No. Rekening / HP", name: "bank_account", value: e.bank_account })}</div>`,
              okText: "Simpan",
              onSubmit: async (d) => { d.id = e.id; await apiCall("employee_save", { employee: d }); toast("Data pengurus tersimpan", "success"); close(); load(); },
            });
          };
          wrap.querySelector("[data-eadd]").onclick = () => empForm();
          wrap.querySelectorAll("[data-eedit]").forEach(b => b.onclick = () => empForm(list.find(x => x.id === Number(b.dataset.eedit))));
        },
      });
    }
    await load();
  };
})();
