/* kasir.js — halaman Kasir (POS) 3-panel dengan kalkulator unit usaha */
(function () {
  "use strict";
  window.PAGES = window.PAGES || {};
  const P = window.PAGES;
  const ui = window.ui;
  const S = () => window.app.settings || {};

  /* Warna unit usaha — selaras palet merek (plant, sky, gold, yellow). */
  const colorMap = {
    emerald: "#059669",   // green plant — ATK
    sky: "#0aabf0",       // sky blue   — Fotocopy
    sun: "#eab308",       // yellow     — Laminating
    gold: "#d69e27",      // gold       — Banner
    bronze: "#9a6a3a",    // turunan gold tua — Listrik
    amber: "#d69e27",     // turunan gold muda — Pulsa
    rose: "#e11d48", violet: "#7c3aed", orange: "#ea580c", slate: "#64748b",
  };

  P["/kasir"] = async function (params, ctx) {
    const root = ctx.root;
    // state kasir
    const cart = [];
    let activeUnit = "all", search = "", payment = "tunai", customerId = "", paidInput = 0, cartDiscount = 0;
    let data = { products: [], customers: [], pln_customers: [], tarif: {} };

    root.innerHTML = `<div class="animate-slide-up space-y-3">
      <div class="flex flex-wrap items-center justify-between gap-2.5">
        <div class="flex items-center gap-2">
          <h1 class="text-xl font-bold tracking-tight text-ink-900 dark:text-white flex items-center gap-2">
            <span data-icon="cart" class="w-5 h-5 text-brand-600"></span> Kasir (POS)</h1>
          <span class="pill pill-strong" data-offhours-hint></span>
        </div>
        <div class="flex items-center gap-2">
          <span class="pill pill-strong hidden sm:flex"><span data-icon="clock" class="w-3.5 h-3.5 text-ink-400"></span><span class="num" data-clock>—</span></span>
          <button class="btn btn-sm" data-shift-info><span data-icon="banknote" class="w-3.5 h-3.5"></span> <span data-shift-label>Shift</span></button>
          <button class="btn btn-sm" data-clear><span data-icon="rotate-ccw" class="w-3.5 h-3.5"></span> Reset</button>
        </div>
      </div>

      <div class="grid grid-cols-1 xl:grid-cols-[1.5fr_1fr] gap-3 items-start">
        <!-- KATALOG -->
        <section class="card overflow-hidden">
          <div class="p-3.5 border-b border-ink-200/80 dark:border-ink-800 space-y-2.5">
            <div class="relative">
              <span class="absolute left-3 top-1/2 -translate-y-1/2 text-ink-400 w-4 h-4" data-icon="search"></span>
              <input class="input pl-9 pr-20 h-11 text-[13.5px]" placeholder="Cari produk / kode / scan barcode…" data-search autofocus />
              <kbd class="absolute right-3 top-1/2 -translate-y-1/2 text-[10px] text-ink-400 border border-ink-200 dark:border-ink-700 rounded px-1.5 py-0.5">F12</kbd>
            </div>
            <div class="flex flex-wrap items-center gap-1.5" data-unit-tabs>
              <button class="tab !py-1 active" data-unit="all">Semua</button>
              ${["ATK", "FOTOCPY", "LAMINATING", "BANNER", "LISTRIK", "PULSA"].map(c => {
                const names = { ATK: "ATK", FOTOCPY: "Fotocopy", LAMINATING: "Laminating", BANNER: "Banner", LISTRIK: "Listrik PLN", PULSA: "Pulsa" };
                return `<button class="tab !py-1" data-unit="${c}">${names[c]}</button>`;
              }).join("")}
            </div>
          </div>
          <div class="p-3.5" data-catalog>
            <div class="flex items-center justify-center h-[300px]"><span class="w-6 h-6 border-2 border-brand-500/30 border-t-brand-500 rounded-full animate-spin"></span></div>
          </div>
        </section>

        <!-- KERANJANG -->
        <section class="card flex flex-col xl:sticky xl:top-3 overflow-hidden">
          <div class="px-4 pt-3.5 pb-2.5 border-b border-ink-200/80 dark:border-ink-800">
            <div class="flex items-center justify-between">
              <div class="flex items-center gap-2">
                <h3 class="card-title">Keranjang</h3>
                <span class="badge badge-green" data-cart-count>0 item</span>
              </div>
              <button class="icon-btn !w-8 !h-8" data-clear-cart title="Kosongkan"><span data-icon="trash" class="w-4 h-4"></span></button>
            </div>
          </div>
          <div class="px-3 py-2 max-h-[38vh] xl:max-h-[42vh] overflow-y-auto" data-cart></div>
          <div class="px-4 py-3 border-t border-ink-200/80 dark:border-ink-800 space-y-2.5">
            <div class="flex items-center justify-between gap-2">
              <label class="text-[11.5px] text-ink-500">Pelanggan</label>
              <select class="input input-sm w-[62%]" data-customer aria-label="Pelanggan untuk bon">
                <option value="">Pelanggan Umum</option>
              </select>
            </div>
            <div class="flex items-center justify-between gap-2">
              <label class="text-[11.5px] text-ink-500">Diskon nota</label>
              <input class="input input-sm w-[62%] text-right num" data-discount placeholder="Rp 0" value="0" aria-label="Diskon transaksi" />
            </div>
            <div class="flex items-center justify-between">
              <span class="text-[11.5px] text-ink-500">Pembulatan</span>
              <div class="inline-flex gap-1">
                <button class="btn btn-xs" data-round="-500">-500</button>
                <button class="btn btn-xs" data-round="0">0</button>
                <button class="btn btn-xs" data-round="500">+500</button>
              </div>
            </div>
          </div>
          <div class="px-4 py-3 border-t-2 border-dashed border-ink-200 dark:border-ink-800 bg-ink-50/60 dark:bg-ink-800/30">
            <div class="flex justify-between text-[12px] text-ink-500"><span>Subtotal</span><span class="num" data-subtotal>Rp 0</span></div>
            <div class="flex justify-between text-[12px] text-ink-500 mt-0.5"><span>Diskon</span><span class="num" data-discount-view>Rp 0</span></div>
            <div class="flex justify-between text-[12px] text-ink-500 mt-0.5"><span>Pembulatan</span><span class="num" data-rounding-view>Rp 0</span></div>
            <div class="flex justify-between items-baseline mt-1.5 pt-1.5 border-t border-ink-200 dark:border-ink-700">
              <span class="text-[12px] font-semibold text-ink-700 dark:text-ink-200">TOTAL</span>
              <span class="text-[22px] font-bold num text-brand-700 dark:text-brand-400" data-total>Rp 0</span>
            </div>
          </div>
          <div class="px-4 pb-4 pt-2.5 space-y-2.5">
            <div class="grid grid-cols-3 gap-1.5" data-pay-tabs>
              <button class="btn !py-2.5 !rounded-xl flex-col !gap-0.5 border-brand-200 bg-brand-50 text-brand-700 hover:bg-brand-100 dark:bg-brand-950/50 dark:text-brand-300 dark:border-brand-900" data-pay="tunai">
                <span data-icon="banknote" class="w-4 h-4"></span><span class="text-[10.5px] font-bold">TUNAI</span></button>
              <button class="btn !py-2.5 !rounded-xl flex-col !gap-0.5" data-pay="qris">
                <span data-icon="qr" class="w-4 h-4"></span><span class="text-[10.5px] font-bold">QRIS</span></button>
              <button class="btn !py-2.5 !rounded-xl flex-col !gap-0.5" data-pay="bon">
                <span data-icon="file-text" class="w-4 h-4"></span><span class="text-[10.5px] font-bold">BON</span></button>
            </div>
            <div data-pay-panel></div>
            <button class="btn btn-primary w-full !py-3 !text-[14px] !rounded-xl" data-checkout disabled>
              <span data-icon="check-circle" class="w-4 h-4"></span> Proses Pembayaran <kbd class="text-[9px] opacity-80">F9</kbd>
            </button>
          </div>
        </section>
      </div>
    </div>`;

    // ---------------- load data ----------------
    const res = await apiCall("pos_products", {});
    Object.assign(data, res);
    window.app.pos = data;

    const catalogBox = root.querySelector("[data-catalog]");
    const cartBox = root.querySelector("[data-cart]");

    // customer options
    const custSel = root.querySelector("[data-customer]");
    data.customers.forEach(c => {
      const opt = document.createElement("option");
      opt.value = c.id;
      opt.textContent = `${c.name}${c.type === "pemdes" ? " (Pemdes)" : c.type === "sekolah" ? " (Sekolah)" : ""}`;
      if (c.type === "umum") opt.textContent = "Pelanggan Umum";
      custSel.appendChild(opt);
    });
    custSel.addEventListener("change", () => {
      customerId = custSel.value;
      if (customerId) {
        const c = data.customers.find(x => String(x.id) === customerId);
        if (c && c.type === "umum" && payment === "bon") setPayment("tunai");
      }
      if (payment === "bon" && !customerId) toast("Transaksi BON wajib memilih pelanggan terdaftar", "warn");
      renderPayPanel();
    });

    // ---------------- catalog ----------------
    function productCard(p) {
      const isService = p.type === "jasa";
      const low = p.stock_low;
      const icon = window.unitIcon(p.unit_code);
      return `<button class="group text-left rounded-xl border border-ink-200/80 dark:border-ink-800 bg-white dark:bg-ink-900 p-2.5 hover:border-brand-400 hover:shadow-card transition active:scale-[.98] ${low ? "ring-1 ring-rose-200 dark:ring-rose-900" : ""}" data-product="${p.id}">
        <div class="flex items-start justify-between gap-1.5">
          <span class="w-9 h-9 rounded-lg flex items-center justify-center shrink-0" style="background:${colorMap[p.unit_color] || "#059669"}1f;color:${colorMap[p.unit_color] || "#059669"}">
            <span data-icon="${icon}" class="w-4 h-4"></span></span>
          ${p.code ? `<span class="font-mono text-[9px] font-bold text-ink-400 bg-ink-100 dark:bg-ink-800 px-1.5 py-0.5 rounded">${fmt.escape(p.code)}</span>` : ""}
        </div>
        <div class="text-[11.5px] font-semibold text-ink-800 dark:text-ink-100 mt-2 leading-snug truncate-2 min-h-[32px]">${fmt.escape(p.name)}</div>
        <div class="flex items-end justify-between mt-1.5 gap-1">
          <span class="num text-[12.5px] font-bold text-brand-700 dark:text-brand-400">${fmt.rp(p.price)}</span>
          ${isService ? `<span class="text-[9px] text-ink-400">/${fmt.escape(p.unit_label || "jasa")}</span>`
            : `<span class="text-[9.5px] font-semibold ${low ? "text-rose-600" : "text-ink-400"}">${fmt.qty(p.stock)} ${fmt.escape(p.unit_label || "")}</span>`}
        </div>
      </button>`;
    }

    function renderCatalog() {
      const list = data.products.filter(p =>
        (activeUnit === "all" || p.unit_code === activeUnit) &&
        (!search || (p.name || "").toLowerCase().includes(search) || (p.code || "").toLowerCase().includes(search))
      );
      const special = activeUnit === "all" || activeUnit === "BANNER" || activeUnit === "LISTRIK" || activeUnit === "PULSA";
      let specialTiles = "";
      if (special && !search) {
        if (activeUnit === "LISTRIK" || activeUnit === "all") specialTiles += specialTile("pln", "Loket Listrik PLN", "Bayar tagihan pascabayar", "zap", "rose");
        if (activeUnit === "PULSA" || activeUnit === "all") specialTiles += specialTile("pulsa", "Pulsa & Paket Data", "Isi pulsa semua operator", "smartphone", "orange");
        if (activeUnit === "BANNER" || activeUnit === "all") specialTiles += specialTile("banner", "Cetak Banner", "Hitung per m² + desain", "image", "violet");
        if (activeUnit === "FOTOCPY" || activeUnit === "all") specialTiles += specialTile("foto", "Fotocopy Cepat", "Input jumlah lembar", "printer", "sky");
      }
      catalogBox.innerHTML = `<div class="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-2">
        ${specialTiles}${list.map(productCard).join("")}
      </div>
      ${!list.length && !specialTiles ? ui.empty({ icon: "search", title: "Produk tidak ditemukan", sub: "Coba kata kunci lain atau ubah unit usaha." }) : ""}`;
      window.icons.hydrate(catalogBox);
      catalogBox.querySelectorAll("[data-product]").forEach(b => b.onclick = () => addProduct(Number(b.dataset.product)));
      catalogBox.querySelectorAll("[data-special]").forEach(b => b.onclick = () => openSpecial(b.dataset.special));
    }

    function specialTile(kind, title, sub, icon, color) {
      return `<button class="text-left rounded-xl border-2 border-dashed border-ink-200 dark:border-ink-700 bg-gradient-to-br from-white to-ink-50 dark:from-ink-900 dark:to-ink-800/60 p-2.5 hover:border-brand-400 transition active:scale-[.98] group" data-special="${kind}">
        <div class="flex items-start justify-between">
          <span class="w-9 h-9 rounded-lg flex items-center justify-center" style="background:${colorMap[color]}1a;color:${colorMap[color]}"><span data-icon="${icon}" class="w-4 h-4"></span></span>
          <span class="badge badge-gray !text-[8.5px] !px-1.5">FORM</span>
        </div>
        <div class="text-[11.5px] font-bold text-ink-800 dark:text-ink-100 mt-2 leading-snug">${title}</div>
        <div class="text-[9.5px] text-ink-400">${sub}</div>
      </button>`;
    }

    // ---------------- cart ----------------
    function cartTotals() {
      const subtotal = cart.reduce((a, i) => a + i.subtotal, 0);
      const total = Math.max(0, subtotal - cartDiscount + rounding);
      return { subtotal, discount: cartDiscount, rounding, total };
    }
    let rounding = 0;
    function renderCart() {
      const t = cartTotals();
      root.querySelector("[data-cart-count]").textContent = `${cart.reduce((a, i) => a + (i.kind === "catalog" && i.type === "barang" ? i.qty : 1), 0)} item`;
      if (!cart.length) {
        cartBox.innerHTML = `<div class="empty py-8"><span data-icon="cart" class="w-8 h-8 text-ink-300 dark:text-ink-600"></span>
          <div class="text-[12px] text-ink-400">Keranjang kosong</div><div class="text-[10.5px] text-ink-400">Klik produk untuk menambahkan</div></div>`;
      } else {
        cartBox.innerHTML = cart.map((item, idx) => `
          <div class="flex items-start gap-2 py-2 border-b border-dashed border-ink-200/70 dark:border-ink-800 last:border-0">
            <div class="min-w-0 flex-1">
              <div class="text-[11.5px] font-semibold text-ink-800 dark:text-ink-100 leading-snug">${fmt.escape(item.name)}</div>
              <div class="flex items-center gap-1.5 mt-1">
                ${item.kind === "catalog" && item.type === "barang" ? `
                  <div class="inline-flex items-center rounded-lg border border-ink-200 dark:border-ink-700 overflow-hidden">
                    <button class="w-5 h-5 flex items-center justify-center text-ink-500 hover:bg-ink-100 dark:hover:bg-ink-700" data-qty-minus="${idx}">−</button>
                    <span class="px-1.5 text-[10.5px] font-bold num min-w-[22px] text-center">${fmt.qty(item.qty)}</span>
                    <button class="w-5 h-5 flex items-center justify-center text-ink-500 hover:bg-ink-100 dark:hover:bg-ink-700" data-qty-plus="${idx}">+</button>
                  </div>` : `<span class="text-[10px] text-ink-400">${fmt.escape(item.unit_label || "")} · 1x</span>`}
                <span class="text-[10px] text-ink-400 num">@${fmt.rp(item.price)}</span>
              </div>
            </div>
            <div class="text-right shrink-0">
              <div class="num text-[11.5px] font-bold">${fmt.rp(item.subtotal)}</div>
              <button class="text-[9.5px] text-rose-500 hover:underline mt-0.5" data-remove="${idx}">Hapus</button>
            </div>
          </div>`).join("");
      }
      window.icons.hydrate(cartBox);
      cartBox.querySelectorAll("[data-remove]").forEach(b => b.onclick = () => { cart.splice(Number(b.dataset.remove), 1); renderCart(); });
      cartBox.querySelectorAll("[data-qty-plus]").forEach(b => b.onclick = () => changeQty(Number(b.dataset.qtyPlus), 1));
      cartBox.querySelectorAll("[data-qty-minus]").forEach(b => b.onclick = () => changeQty(Number(b.dataset.qtyMinus), -1));
      root.querySelector("[data-subtotal]").textContent = fmt.rp(t.subtotal);
      root.querySelector("[data-discount-view]").textContent = t.discount ? "-" + fmt.rp(t.discount) : "Rp 0";
      root.querySelector("[data-rounding-view]").textContent = fmt.rp(t.rounding);
      root.querySelector("[data-total]").textContent = fmt.rp(t.total);
      root.querySelector("[data-checkout]").disabled = !cart.length;
      renderPayPanel();
    }

    function changeQty(idx, delta) {
      const item = cart[idx];
      if (!item) return;
      const max = item.stock != null ? item.stock : Infinity;
      const next = Math.min(max, Math.max(1, item.qty + delta));
      if (delta > 0 && next >= max && max !== Infinity) { toast(`Stok ${item.name} hanya ${max}`, "warn"); return; }
      item.qty = next;
      item.subtotal = Math.round(item.price * next);
      renderCart();
    }

    function addProduct(id) {
      const p = data.products.find(x => x.id === id);
      if (!p) return;
      const existing = cart.findIndex(i => i.product_id === id && i.kind === "catalog");
      if (existing >= 0) {
        const item = cart[existing];
        const max = p.type === "barang" ? p.stock : Infinity;
        if (item.qty + 1 > max) { toast(`Stok ${p.name} tidak cukup`, "warn"); return; }
        item.qty += 1; item.subtotal = Math.round(item.price * item.qty);
      } else {
        if (p.type === "barang" && p.stock <= 0) { toast(`Stok ${p.name} habis`, "error"); return; }
        cart.push({
          kind: "catalog", product_id: p.id, name: p.name, price: p.price, hpp: p.hpp,
          qty: 1, unit_label: p.unit_label, type: p.type, unit_id: p.unit_id, stock: p.stock,
          subtotal: p.price,
        });
      }
      renderCart();
    }

    root.querySelector("[data-search]").addEventListener("input", debounce(e => {
      search = e.target.value.toLowerCase().trim(); renderCatalog();
    }, 130));
    root.querySelector("[data-search]").addEventListener("keydown", e => {
      if (e.key === "Enter") {
        const first = data.products.find(p => (!search || p.name.toLowerCase().includes(search) || (p.code || "").toLowerCase().includes(search)));
        if (first) { addProduct(first.id); e.target.value = ""; search = ""; renderCatalog(); }
      }
    });
    root.querySelectorAll("[data-unit]").forEach(b => b.onclick = () => {
      activeUnit = b.dataset.unit;
      root.querySelectorAll("[data-unit]").forEach(x => x.classList.toggle("active", x === b));
      renderCatalog();
    });
    root.querySelector("[data-clear]").onclick = () => resetCart();
    root.querySelector("[data-clear-cart]").onclick = () => resetCart();
    root.querySelector("[data-discount]").addEventListener("input", e => {
      const raw = e.target.value.replace(/[^\d]/g, "");
      e.target.value = raw ? fmt.num(Number(raw)) : "";
      cartDiscount = Number(raw || 0);
      renderCart();
    });
    root.querySelectorAll("[data-round]").forEach(b => b.onclick = () => { rounding = Number(b.dataset.round) * (cart.length ? 1 : 0); renderCart(); });
    root.querySelector("[data-pay-tabs]").querySelectorAll("[data-pay]").forEach(b => b.onclick = () => setPayment(b.dataset.pay));

    function resetCart() {
      if (!cart.length) return;
      cart.length = 0; cartDiscount = 0; rounding = 0; paidInput = 0;
      const disc = root.querySelector("[data-discount]"); if (disc) disc.value = "0";
      renderCart();
    }

    // ---------------- payment ----------------
    function setPayment(p) {
      if (p === "bon" && !customerId) {
        const firstBon = data.customers.find(c => c.type !== "umum");
        if (firstBon) { customerId = String(firstBon.id); root.querySelector("[data-customer]").value = customerId; toast(`Pelanggan BON: ${firstBon.name}`, "info"); }
        else { toast("Belum ada pelanggan terdaftar untuk BON", "warn"); return; }
      }
      payment = p;
      paidInput = 0;
      root.querySelectorAll("[data-pay-tabs] [data-pay]").forEach(b => {
        const active = b.dataset.pay === p;
        b.className = "btn !py-2.5 !rounded-xl flex-col !gap-0.5 " + (active
          ? b.dataset.pay === "tunai" ? "!border-brand-500 !bg-brand-500 !text-white"
            : b.dataset.pay === "qris" ? "!border-sky-500 !bg-sky-500 !text-white"
              : "!border-sun-500 !bg-sun-500 !text-white"
          : "");
      });
      renderPayPanel();
    }

    function renderPayPanel() {
      const box = root.querySelector("[data-pay-panel]");
      const t = cartTotals();
      if (payment === "tunai") {
        const suggestions = [t.total, 50000, 100000, 200000].filter((v, i, arr) => v >= t.total && arr.indexOf(v) === i).slice(0, 4);
        box.innerHTML = `<div class="rounded-xl bg-ink-50 dark:bg-ink-800/60 border border-ink-200 dark:border-ink-700 p-2.5 space-y-2">
          <div class="flex items-center justify-between">
            <label class="text-[11px] font-medium text-ink-500">Uang Diterima</label>
            <span class="text-[10px] text-ink-400">Kembalian: <span class="font-bold num text-brand-600 dark:text-brand-400" data-change>Rp 0</span></span>
          </div>
          <input class="input text-right num font-bold text-[15px] h-10" data-paid placeholder="Rp 0" aria-label="Jumlah dibayar" value="${paidInput ? fmt.num(paidInput) : ""}" />
          <div class="flex flex-wrap gap-1">${suggestions.map(v => `<button class="btn btn-xs" data-suggest="${v}">${fmt.num(v)}</button>`).join("")}<button class="btn btn-xs" data-suggest="exact">Uang Pas</button></div>
        </div>`;
        const inp = box.querySelector("[data-paid]");
        inp.addEventListener("input", () => {
          const raw = inp.value.replace(/[^\d]/g, "");
          inp.value = raw ? fmt.num(Number(raw)) : "";
          paidInput = Number(raw || 0);
          const change = paidInput - cartTotals().total;
          box.querySelector("[data-change]").textContent = fmt.rp(Math.max(0, change));
        });
        box.querySelectorAll("[data-suggest]").forEach(b => b.onclick = () => {
          paidInput = b.dataset.suggest === "exact" ? cartTotals().total : Number(b.dataset.suggest);
          inp.value = fmt.num(paidInput);
          box.querySelector("[data-change]").textContent = fmt.rp(Math.max(0, paidInput - cartTotals().total));
        });
        window.icons.hydrate(box);
      } else if (payment === "qris") {
        const qr = (window.app.media && window.app.media.qris) || "";
        box.innerHTML = `<div class="rounded-xl border border-sky-200 dark:border-sky-900 bg-sky-50/60 dark:bg-sky-950/30 p-2.5 flex items-center gap-3">
          ${qr
            ? `<img src="${qr}" class="w-16 h-16 rounded-lg bg-white p-1 border border-sky-200 dark:border-sky-800" alt="QRIS" />`
            : `<span class="w-16 h-16 rounded-lg bg-white border border-dashed border-sky-300 dark:border-sky-700 flex items-center justify-center text-sky-300 dark:text-sky-600"><span data-icon="qr" class="w-7 h-7"></span></span>`}
          <div class="min-w-0">
            <div class="text-[11px] font-bold text-sky-700 dark:text-sky-300">QRIS GoPay Merchant</div>
            <div class="text-[10px] text-ink-500 dark:text-ink-400 mt-0.5">Nominal: <span class="font-bold num text-ink-800 dark:text-white">${fmt.rp(t.total)}</span></div>
            <button class="link text-[10px] mt-0.5" data-qris-zoom>Perbesar QR</button>
          </div>
        </div>`;
        box.querySelector("[data-qris-zoom]").onclick = () => showQris(t.total);
      } else {
        const cust = data.customers.find(c => String(c.id) === customerId);
        box.innerHTML = `<div class="rounded-xl border border-sun-200 dark:border-sun-900 bg-sun-50/70 dark:bg-sun-950/30 p-2.5">
          <div class="flex items-center gap-2 text-[11px] font-semibold text-sun-800 dark:text-sun-300"><span data-icon="file-text" class="w-3.5 h-3.5"></span> Bon / Piutang — ${cust ? fmt.escape(cust.name) : "pilih pelanggan"}</div>
          <div class="text-[10px] text-ink-500 dark:text-ink-400 mt-1">Tagihan masuk akun 1-110 Piutang Usaha dan direkap untuk invoice bulanan.</div>
          <div class="mt-1.5">${ui.input({ label: "Jatuh tempo", name: "due_date", type: "date", sm: true, value: defaultDue(), attrs: "data-due" })}</div>
        </div>`;
        window.icons.hydrate(box);
      }
    }

    function defaultDue() {
      const d = new Date(); d.setDate(d.getDate() + 30);
      return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
    }

    function showQris(total) {
      const qr = (window.app.media && window.app.media.qris) || "";
      const s = S();
      window.modal({
        title: "Pembayaran QRIS GoPay", icon: "qr", size: "sm", footer: false,
        body: `<div class="text-center space-y-3">
          <div class="inline-flex flex-col items-center rounded-2xl border-2 border-sky-200 dark:border-sky-800 bg-white p-3">
            ${qr
              ? `<img src="${qr}" class="w-[240px] h-[240px] object-contain" alt="QRIS" />`
              : `<div class="w-[240px] h-[240px] flex flex-col items-center justify-center text-ink-400">
                   <span data-icon="qr" class="w-14 h-14"></span>
                   <div class="text-[10.5px] mt-2 text-center px-4 leading-snug">Gambar QRIS belum diunggah.<br/>Buka <b>Pengaturan → Printer & QRIS</b> untuk mengunggahnya.</div>
                 </div>`}
            <div class="mt-2 text-[10px] font-bold text-ink-700">QRIS · ${fmt.escape(s.qris_merchant || "GoPay Merchant")}</div>
            <div class="text-[9px] text-ink-400 font-mono">${fmt.escape(s.qris_nmid || "")}</div>
          </div>
          <div class="text-[12px] text-ink-500">Nominal tagihan</div>
          <div class="text-3xl font-bold num text-ink-900 dark:text-white">${fmt.rp(total)}</div>
          <div class="text-[11px] text-ink-400 flex items-center justify-center gap-1.5"><span data-icon="info" class="w-3.5 h-3.5"></span> Konfirmasi setelah pembayaran masuk di aplikasi GoPay Merchant</div>
          <button class="btn btn-primary w-full !py-2.5" data-close><span data-icon="check" class="w-4 h-4"></span> Pembayaran Diterima</button>
        </div>`,
        onMount: ({ wrap, close }) => { wrap.querySelectorAll("[data-close]").forEach(b => b.onclick = close); },
      });
    }

    // ---------------- special forms ----------------
    async function openSpecial(kind) {
      if (kind === "pln") return openPlnForm();
      if (kind === "pulsa") return openPulsaForm();
      if (kind === "banner") return openBannerForm();
      if (kind === "foto") return openFotoForm();
    }

    async function openPlnForm() {
      const tarif = data.tarif || {};
      window.modal({
        title: "Loket Pembayaran Listrik PLN", icon: "zap", size: "md",
        body: `<div class="space-y-3" data-pln-form>
          <div class="rounded-xl bg-rose-50/70 dark:bg-rose-950/30 border border-rose-100 dark:border-rose-900 p-3">
            <label class="label !text-rose-700 dark:!text-rose-300">Cari IDPEL / Nama Pelanggan</label>
            <div class="flex gap-1.5">
              <input class="input input-sm" data-idpel placeholder="Ketik IDPEL atau nama…" aria-label="Cari pelanggan PLN" />
              <button class="btn btn-sm" data-idpel-find aria-label="Cari pelanggan" title="Cari pelanggan"><span data-icon="search" class="w-3.5 h-3.5"></span></button>
            </div>
            <div class="mt-2 space-y-1" data-pln-results></div>
          </div>
          <div class="grid grid-cols-2 gap-2.5">
            <div class="col-span-2 rounded-xl border border-ink-200 dark:border-ink-700 p-2.5 bg-ink-50/60 dark:bg-ink-800/40 text-[11px]" data-pln-selected>
              <span class="text-ink-400">Belum ada pelanggan dipilih</span>
            </div>
            <div>${ui.input({ label: "IDPEL", name: "idpel", attrs: "data-f-idpel" })}</div>
            <div>${ui.input({ label: "Nama", name: "name", attrs: "data-f-name" })}</div>
            <div>${ui.moneyInput({ label: "Tagihan Listrik", name: "tagihan", attrs: "data-f-tagihan" })}</div>
            <div>${ui.moneyInput({ label: "Denda (jika ada)", name: "denda", attrs: "data-f-denda" })}</div>
            <div>${ui.moneyInput({ label: "Admin Bank", name: "admin", value: tarif.admin_bank_listrik || 1900, attrs: "data-f-admin" })}</div>
            <div>${ui.moneyInput({ label: "Biaya Layanan", name: "layanan", value: tarif.biaya_layanan_listrik || 2500, attrs: "data-f-layanan" })}</div>
            <div>${ui.input({ label: "Pemakaian (kWh)", name: "pemakaian", attrs: "data-f-pemakaian" })}</div>
            <div>${ui.input({ label: "BL/TH", name: "blth", attrs: "data-f-blth" })}</div>
          </div>
          <div class="rounded-xl border-2 border-rose-200 dark:border-rose-900 overflow-hidden" data-pln-summary></div>
        </div>`,
        footer: `<button class="btn" data-close>Batal</button><button class="btn btn-primary" data-add-pln><span data-icon="cart" class="w-4 h-4"></span> Tambah ke Keranjang</button>`,
        onMount: ({ wrap, close }) => {
          ui.hydrateMoney(wrap);
          wrap.querySelectorAll("[data-close]").forEach(b => b.onclick = close);
          const q = name => wrap.querySelector(`[data-f-${name}]`);
          const results = wrap.querySelector("[data-pln-results]");
          const selected = wrap.querySelector("[data-pln-selected]");
          let chosen = null;

          const calc = async () => {
            try {
              const r = await apiCall("calc_pln", {
                tagihan: fmt.parse(q("tagihan").value), denda: fmt.parse(q("denda").value),
                admin: fmt.parse(q("admin").value), layanan: fmt.parse(q("layanan").value),
              });
              wrap.querySelector("[data-pln-summary]").innerHTML = `
                <div class="bg-rose-50/60 dark:bg-rose-950/20 px-3 py-2 space-y-1 text-[11.5px]">
                  <div class="flex justify-between"><span class="text-ink-500">Tagihan + denda</span><span class="num">${fmt.rp(r.tagihan + r.denda)}</span></div>
                  <div class="flex justify-between"><span class="text-ink-500">Admin bank</span><span class="num">${fmt.rp(r.admin)}</span></div>
                  <div class="flex justify-between"><span class="text-ink-500">Biaya layanan</span><span class="num">${fmt.rp(r.layanan)}</span></div>
                  <div class="flex justify-between text-ink-400"><span>Subtotal sebelum pembulatan</span><span class="num">${fmt.rp(r.raw_total)}</span></div>
                  <div class="flex justify-between"><span class="text-ink-500">Pembulatan ke Rp 500</span><span class="num text-brand-600 dark:text-brand-400">+${fmt.rp(r.selisih)}</span></div>
                  <div class="flex justify-between items-baseline pt-1 border-t border-rose-200 dark:border-rose-900">
                    <span class="font-bold text-rose-700 dark:text-rose-300">TOTAL BAYAR</span>
                    <span class="text-[18px] font-bold num text-rose-700 dark:text-rose-300">${fmt.rp(r.total)}</span></div>
                  <div class="text-[10px] text-ink-400 pt-0.5">Omzet BUMDes: layanan ${fmt.rp(r.layanan)} + selisih ${fmt.rp(r.selisih)} = <span class="font-semibold">${fmt.rp(r.revenue)}</span></div>
                </div>`;
            } catch (e) {}
          };
          ["tagihan", "denda", "admin", "layanan"].forEach(n => q(n).addEventListener("blur", calc));
          ["tagihan", "denda", "admin", "layanan"].forEach(n => q(n).addEventListener("change", calc));
          calc();

          const searchPln = async () => {
            const term = wrap.querySelector("[data-idpel]").value.trim().toLowerCase();
            if (!term) return;
            try {
              const res = await apiCall("pln_customers", { q: term });
              const list = (res.customers || []).slice(0, 5);
              results.innerHTML = list.length ? list.map(c => `
                <button class="w-full text-left rounded-lg bg-white dark:bg-ink-900 border border-ink-200 dark:border-ink-700 px-2.5 py-1.5 hover:border-rose-300" data-pick="${c.id}">
                  <div class="text-[11px] font-semibold">${fmt.escape(c.name)}</div>
                  <div class="text-[10px] text-ink-400 font-mono">${fmt.escape(c.idpel)} · ${fmt.escape(c.tarif || "")} / ${fmt.escape(c.daya || "")}</div>
                </button>`).join("") : `<div class="text-[10.5px] text-ink-400">Pelanggan tidak ditemukan. Tambah di menu Pelanggan Listrik PLN.</div>`;
              window.icons.hydrate(results);
              results.querySelectorAll("[data-pick]").forEach(b => b.onclick = async () => {
                const found = list.find(c => c.id === Number(b.dataset.pick));
                chosen = found;
                selected.innerHTML = `<div class="flex items-center justify-between"><div><div class="font-bold text-[11.5px] ${"text-ink-800 dark:text-white"}">${fmt.escape(found.name)}</div>
                  <div class="text-[10px] text-ink-400 font-mono">${fmt.escape(found.idpel)} · ${fmt.escape(found.tarif || "")} / ${fmt.escape(found.daya || "")}</div>
                  <div class="text-[10px] text-ink-400">${fmt.escape(found.address || "")}</div></div>
                  <span class="badge badge-red">Terpilih</span></div>`;
                q("idpel").value = found.idpel;
                q("name").value = found.name;
                const last = await apiCall("pln_lookup", { idpel: found.idpel });
                if (last.found && last.last_tagihan) q("tagihan").value = fmt.num(last.last_tagihan);
                calc();
              });
            } catch (e) { toast(e.message, "error"); }
          };
          wrap.querySelector("[data-idpel-find]").onclick = searchPln;
          wrap.querySelector("[data-idpel]").addEventListener("keydown", e => { if (e.key === "Enter") { e.preventDefault(); searchPln(); } });
          wrap.querySelector("[data-add-pln]").onclick = async () => {
            const idpel = q("idpel").value.trim();
            const tagihan = fmt.parse(q("tagihan").value);
            if (!idpel) return toast("IDPEL wajib diisi", "warn");
            if (tagihan <= 0) return toast("Tagihan listrik wajib diisi", "warn");
            try {
              const r = await apiCall("calc_pln", { tagihan, denda: fmt.parse(q("denda").value), admin: fmt.parse(q("admin").value), layanan: fmt.parse(q("layanan").value) });
              cart.push({
                kind: "pln", name: `Tagihan Listrik PLN — ${q("name").value || idpel}`, price: r.total, hpp: r.tagihan + r.denda + r.admin,
                qty: 1, unit_label: "tagihan", type: "jasa", subtotal: r.total, stock: null,
                meta: { idpel, name: q("name").value, tarif: chosen?.tarif || "", daya: chosen?.daya || "", tagihan,
                  denda: fmt.parse(q("denda").value), admin: r.admin, layanan: r.layanan, pemakaian: q("pemakaian").value,
                  blth: q("blth").value, total: r.total, selisih: r.selisih, revenue: r.revenue },
              });
              renderCart();
              close();
              toast("Tagihan listrik ditambahkan", "success");
            } catch (e) { toast(e.message, "error"); }
          };
        },
      });
    }

    function openPulsaForm() {
      const tarif = data.tarif || {};
      const operators = ["Telkomsel", "Indosat", "XL / Axis", "Tri", "Smartfren"];
      const nominals = [5000, 10000, 15000, 20000, 25000, 50000, 100000];
      window.modal({
        title: "Pulsa & Paket Data", icon: "smartphone", size: "md",
        body: `<div class="space-y-3">
          <div class="grid grid-cols-2 gap-2.5">
            <div>${ui.input({ label: "Nomor HP", name: "phone", attrs: "data-p-phone", placeholder: "08xxxxxxxxxx" })}</div>
            <div>${ui.input({ label: "Operator", name: "operator", type: "select", options: operators.map(o => ({ value: o, label: o })), attrs: "data-p-op" })}</div>
          </div>
          <fieldset>
            <legend class="label">Nominal</legend>
            <div class="grid grid-cols-4 gap-1.5" data-p-nominals role="group" aria-label="Pilih nominal pulsa">
              ${nominals.map(v => `<button type="button" class="btn btn-sm justify-center num" data-nom="${v}" aria-pressed="false">${fmt.num(v)}</button>`).join("")}
            </div>
          </fieldset>
          <div class="grid grid-cols-2 gap-2.5">
            <div>${ui.moneyInput({ label: "Harga Modal (saldo)", name: "hpp", value: 10000, attrs: "data-p-hpp" })}</div>
            <div>${ui.moneyInput({ label: "Margin / Keuntungan", name: "margin", value: tarif.margin_pulsa || 2000, attrs: "data-p-margin" })}</div>
          </div>
          <div class="rounded-xl border-2 border-orange-200 dark:border-orange-900 bg-orange-50/60 dark:bg-orange-950/20 px-3 py-2.5 space-y-1 text-[11.5px]">
            <div class="flex justify-between"><span class="text-ink-500">Harga jual</span><span class="num font-bold" data-p-price>Rp 0</span></div>
            <div class="flex justify-between"><span class="text-ink-500">Modal saldo (deposit)</span><span class="num" data-p-hpp-view>Rp 0</span></div>
            <div class="flex justify-between text-orange-700 dark:text-orange-300"><span class="font-semibold">Omzet BUMDes (margin)</span><span class="num font-bold" data-p-margin-view>Rp 0</span></div>
          </div>
        </div>`,
        footer: `<button class="btn" data-close>Batal</button><button class="btn btn-primary" data-add-pulsa><span data-icon="cart" class="w-4 h-4"></span> Tambah</button>`,
        onMount: ({ wrap, close }) => {
          ui.hydrateMoney(wrap);
          wrap.querySelectorAll("[data-close]").forEach(b => b.onclick = close);
          const hpp = wrap.querySelector("[data-p-hpp]"), margin = wrap.querySelector("[data-p-margin]");
          const phone = wrap.querySelector("[data-p-phone]");
          const op = wrap.querySelector("[data-p-op]");
          let nominal = 10000;
          const refresh = () => {
            const h = fmt.parse(hpp.value), m = fmt.parse(margin.value);
            wrap.querySelector("[data-p-price]").textContent = fmt.rp(h + m);
            wrap.querySelector("[data-p-hpp-view]").textContent = fmt.rp(h);
            wrap.querySelector("[data-p-margin-view]").textContent = fmt.rp(m);
            wrap.querySelectorAll("[data-nom]").forEach(b => b.className = "btn btn-sm justify-center num " + (Number(b.dataset.nom) === nominal ? "btn-dark" : ""));
          };
          wrap.querySelectorAll("[data-nom]").forEach(b => b.onclick = () => { nominal = Number(b.dataset.nom); hpp.value = fmt.num(nominal); refresh(); });
          hpp.addEventListener("input", refresh); margin.addEventListener("input", refresh);
          refresh();
          // auto detect operator
          phone.addEventListener("input", () => {
            const p = phone.value.replace(/\D/g, "");
            if (/^08(11|12|13|21|22|23|51|52|53)/.test(p)) op.value = "Telkomsel";
            else if (/^08(14|15|16|55|56|57|58)/.test(p)) op.value = "Indosat";
            else if (/^08(17|18|19|59|77|78)/.test(p)) op.value = "XL / Axis";
            else if (/^08(95|96|97|98|99)/.test(p)) op.value = "Tri";
          });
          wrap.querySelector("[data-add-pulsa]").onclick = () => {
            const p = phone.value.replace(/\D/g, "");
            if (p.length < 9) return toast("Nomor HP tidak valid", "warn");
            const h = fmt.parse(hpp.value), m = fmt.parse(margin.value);
            cart.push({
              kind: "pulsa", name: `Pulsa ${op.value} ${fmt.num(nominal)} — ${p}`, price: h + m, hpp: h, qty: 1,
              unit_label: "transaksi", type: "jasa", subtotal: h + m, stock: null,
              meta: { name: `Pulsa ${op.value} ${fmt.num(nominal)}`, provider: op.value, nominal, phone: p, hpp: h, margin: m },
            });
            renderCart();
            close();
            toast("Pulsa ditambahkan", "success");
          };
        },
      });
    }

    async function openBannerForm() {
      const tarif = data.tarif || {};
      window.modal({
        title: "Cetak Banner — Hitung Otomatis", icon: "image", size: "md",
        body: `<div class="space-y-3">
          <div class="grid grid-cols-3 gap-2.5">
            <div>${ui.input({ label: "Panjang", name: "length", type: "number", value: 200, attrs: 'data-b-length step="0.1" min="0"' })}</div>
            <div>${ui.input({ label: "Lebar", name: "width", type: "number", value: 100, attrs: 'data-b-width step="0.1" min="0"' })}</div>
            <div>${ui.input({ label: "Satuan", name: "unit", type: "select", options: [{ value: "cm", label: "cm" }, { value: "m", label: "m" }], attrs: "data-b-unit" })}</div>
          </div>
          <div class="grid grid-cols-3 gap-2.5">
            <div>${ui.moneyInput({ label: "Tarif / m²", name: "rate", value: tarif.tarif_banner_m2 || 35000, attrs: "data-b-rate" })}</div>
            <div>${ui.moneyInput({ label: "Jasa desain", name: "design_rate", value: tarif.tarif_banner_desain || 25000, attrs: "data-b-design-rate" })}</div>
            <div>${ui.moneyInput({ label: "Mata ayam / pcs", name: "ma_rate", value: tarif.tarif_banner_mataayam || 2000, attrs: "data-b-ma-rate" })}</div>
          </div>
          <div class="grid grid-cols-2 gap-2.5 items-end">
            <div>${ui.input({ label: "Jumlah mata ayam", name: "mata", type: "number", value: 0, attrs: 'data-b-ma min="0"' })}</div>
            <label class="flex items-center gap-2 rounded-xl border border-ink-200 dark:border-ink-700 px-3 py-2.5 cursor-pointer">
              <input type="checkbox" class="check w-4 h-4" data-b-design aria-label="Tambahkan desain" />
              <span class="text-[12px] font-medium">Termasuk jasa desain</span>
            </label>
          </div>
          <div class="rounded-xl border-2 border-sky-200 dark:border-sky-900 bg-sky-50/60 dark:bg-sky-950/20 px-3 py-2.5 text-[11.5px]" data-b-summary></div>
          <div class="text-[10px] text-ink-400">Rumus: (Panjang × Lebar dalam m² × tarif per m²) + jasa desain + (jumlah mata ayam × tarif).</div>
        </div>`,
        footer: `<button class="btn" data-close>Batal</button><button class="btn btn-primary" data-add-banner><span data-icon="cart" class="w-4 h-4"></span> Tambah ke Keranjang</button>`,
        onMount: ({ wrap, close }) => {
          ui.hydrateMoney(wrap);
          wrap.querySelectorAll("[data-close]").forEach(b => b.onclick = close);
          const q = n => wrap.querySelector(`[data-b-${n}]`);
          let calcResult = null;
          const calc = async () => {
            try {
              calcResult = await apiCall("calc_banner", {
                length: Number(q("length").value || 0), width: Number(q("width").value || 0), unit: q("unit").value,
                design: q("design").checked, mata_ayam: Number(q("ma").value || 0),
                rate_m2: fmt.parse(q("rate").value), rate_design: fmt.parse(q("design-rate").value), rate_mata_ayam: fmt.parse(q("ma-rate").value),
              });
              const c = calcResult;
              wrap.querySelector("[data-b-summary]").innerHTML = `
                <div class="space-y-1">
                  <div class="flex justify-between"><span class="text-ink-500">Luas</span><span class="num">${c.area.toFixed(2)} m²</span></div>
                  <div class="flex justify-between"><span class="text-ink-500">Cetak (${c.billing_area} m² × ${fmt.rp(c.rate_m2)})</span><span class="num">${fmt.rp(c.harga_cetak)}</span></div>
                  <div class="flex justify-between"><span class="text-ink-500">Jasa desain</span><span class="num">${fmt.rp(c.jasa_desain)}</span></div>
                  <div class="flex justify-between"><span class="text-ink-500">Mata ayam (${c.mata_ayam} × ${fmt.rp(c.rate_mata_ayam)})</span><span class="num">${fmt.rp(c.harga_mata_ayam)}</span></div>
                  <div class="flex justify-between items-baseline pt-1 border-t border-sky-200 dark:border-sky-900">
                    <span class="font-bold text-sky-700 dark:text-sky-300">TOTAL</span>
                    <span class="text-[18px] font-bold num text-sky-700 dark:text-sky-300">${fmt.rp(c.total)}</span></div>
                  <div class="text-[10px] text-ink-400">${fmt.escape(c.spec)}</div>
                </div>`;
            } catch (e) { toast(e.message, "error"); }
          };
          ["length", "width", "unit", "rate", "design-rate", "ma-rate", "ma"].forEach(n => {
            q(n).addEventListener("input", calc); q(n).addEventListener("change", calc);
          });
          q("design").addEventListener("change", calc);
          calc();
          wrap.querySelector("[data-add-banner]").onclick = () => {
            if (!calcResult || calcResult.total <= 0) return toast("Isi ukuran banner terlebih dahulu", "warn");
            cart.push({
              kind: "banner", name: `Banner ${calcResult.spec}`, price: calcResult.total, hpp: 0, qty: 1,
              unit_label: "m²", type: "jasa", subtotal: calcResult.total, stock: null,
              meta: { length: calcResult.length, width: calcResult.width, unit: calcResult.unit, design: q("design").checked,
                mata_ayam: calcResult.mata_ayam, rate_m2: calcResult.rate_m2, rate_design: calcResult.jasa_desain,
                rate_mata_ayam: calcResult.rate_mata_ayam, spec: calcResult.spec, hpp: 0 },
            });
            renderCart();
            close();
            toast("Banner ditambahkan", "success");
          };
        },
      });
    }

    function openFotoForm() {
      const foto = data.products.find(p => /fotocopy a4/i.test(p.name)) || data.products.find(p => p.unit_code === "FOTOCPY");
      window.modal({
        title: "Fotocopy Cepat", icon: "printer", size: "sm",
        body: `<div class="space-y-3">
          <div>${ui.input({ label: "Jenis Layanan", name: "product", type: "select", options: data.products.filter(p => p.unit_code === "FOTOCPY").map(p => ({ value: p.id, label: `${p.name} — ${fmt.rp(p.price)}` })), value: foto?.id })}</div>
          <div>${ui.input({ label: "Jumlah Lembar", name: "qty", type: "number", value: 10, attrs: 'min="1" data-foto-qty' })}</div>
          <div class="flex gap-1.5 flex-wrap">${[5, 10, 20, 50, 100].map(n => `<button class="btn btn-xs" data-foto-preset="${n}">${n} lembar</button>`).join("")}</div>
          <div class="rounded-xl bg-sky-50 dark:bg-sky-950/30 border border-sky-200 dark:border-sky-900 px-3 py-2 flex justify-between items-baseline">
            <span class="text-[11.5px] text-ink-500">Total</span><span class="text-[18px] font-bold num text-sky-700 dark:text-sky-300" data-foto-total>Rp 0</span>
          </div>
        </div>`,
        footer: `<button class="btn" data-close>Batal</button><button class="btn btn-primary" data-add-foto><span data-icon="cart" class="w-4 h-4"></span> Tambah</button>`,
        onMount: ({ wrap, close }) => {
          wrap.querySelectorAll("[data-close]").forEach(b => b.onclick = close);
          const sel = wrap.querySelector("select"), qty = wrap.querySelector("[data-foto-qty]");
          const refresh = () => {
            const p = data.products.find(x => x.id === Number(sel.value));
            if (p) wrap.querySelector("[data-foto-total]").textContent = fmt.rp(p.price * (Number(qty.value) || 0));
          };
          wrap.querySelectorAll("[data-foto-preset]").forEach(b => b.onclick = () => { qty.value = b.dataset.fotoPreset; refresh(); });
          sel.addEventListener("change", refresh); qty.addEventListener("input", refresh);
          refresh();
          wrap.querySelector("[data-add-foto]").onclick = () => {
            const p = data.products.find(x => x.id === Number(sel.value));
            const n = Number(qty.value) || 0;
            if (!p || n <= 0) return toast("Jumlah lembar tidak valid", "warn");
            const existing = cart.findIndex(i => i.product_id === p.id);
            if (existing >= 0) { cart[existing].qty += n; cart[existing].subtotal = Math.round(cart[existing].price * cart[existing].qty); }
            else cart.push({ kind: "catalog", product_id: p.id, name: p.name, price: p.price, hpp: p.hpp, qty: n, unit_label: p.unit_label, type: p.type, unit_id: p.unit_id, stock: null, subtotal: p.price * n });
            renderCart();
            close();
            toast(`${n} lembar ${p.name} ditambahkan`, "success");
          };
        },
      });
    }

    // ---------------- checkout ----------------
    root.querySelector("[data-checkout]").onclick = async () => {
      if (!cart.length) return;
      const t = cartTotals();
      if (payment === "tunai" && paidInput > 0 && paidInput < t.total) return toast("Uang tunai kurang dari total", "warn");
      const btn = root.querySelector("[data-checkout]");
      btn.disabled = true;
      btn.innerHTML = `<span class="w-4 h-4 border-2 border-white/40 border-t-white rounded-full animate-spin"></span> Memproses…`;
      try {
        const due = root.querySelector("[data-due]");
        const sale = {
          items: cart.map(i => ({
            kind: i.kind, product_id: i.product_id, name: i.name, price: i.price, hpp: i.hpp, qty: i.qty,
            unit_label: i.unit_label, type: i.type, unit_id: i.unit_id, meta: i.meta || {},
          })),
          payment, customer_id: customerId || null,
          paid: payment === "tunai" ? (paidInput || t.total) : t.total,
          discount: cartDiscount, rounding,
          due_date: due ? due.value : null,
        };
        // Token idempotensi: satu keranjang = satu token. Bila tombol terklik
        // dua kali (atau jaringan mengirim ulang), server mengabaikan yang kedua.
        const idem = window.crypto && crypto.randomUUID
          ? crypto.randomUUID()
          : String(Date.now()) + "-" + Math.random().toString(36).slice(2);
        const res = await apiCall("sale_create", { sale, idempotency_key: idem });
        resetCart();
        setPayment("tunai");
        await window.refreshHeaderData();
        showSuccess(res.sale);
      } catch (err) {
        toast(err.message || "Gagal memproses transaksi", "error");
      } finally {
        btn.disabled = !cart.length;
        btn.innerHTML = `<span data-icon="check-circle" class="w-4 h-4"></span> Proses Pembayaran`;
        window.icons.hydrate(btn);
      }
    };

    function showSuccess(sale) {
      const printAuto = Number(S().printer_auto) === 1;
      const m = window.modal({
        title: "Transaksi Berhasil", icon: "check-circle", size: "sm", footer: false,
        body: `<div class="text-center space-y-3">
          <span class="inline-flex w-14 h-14 rounded-full bg-brand-50 dark:bg-brand-950/60 text-brand-500 items-center justify-center"><span data-icon="check" class="w-7 h-7"></span></span>
          <div><div class="text-[13px] font-semibold text-ink-900 dark:text-white">${fmt.escape(sale.number)}</div>
          <div class="text-[11px] text-ink-400">${fmt.dateTime(sale.date)} · ${fmt.escape(sale.cashier || "")}</div></div>
          <div class="text-3xl font-bold num text-ink-900 dark:text-white">${fmt.rp(sale.total)}</div>
          ${sale.change ? `<div class="inline-flex items-center gap-1.5 rounded-lg bg-brand-50 dark:bg-brand-950/50 px-3 py-1.5 text-[12px] text-brand-700 dark:text-brand-300">Kembalian <b class="num">${fmt.rp(sale.change)}</b></div>` : ""}
          <div class="text-[11px] text-ink-400">${sale.status_label || ""}</div>
          <div class="grid grid-cols-2 gap-2 pt-1">
            <button class="btn" data-preview><span data-icon="eye" class="w-4 h-4"></span> Lihat Struk</button>
            <button class="btn btn-primary" data-print><span data-icon="printer" class="w-4 h-4"></span> Cetak</button>
          </div>
          <button class="btn btn-ghost w-full" data-close>Transaksi Baru</button>
        </div>`,
        onMount: ({ wrap, close }) => {
          wrap.querySelectorAll("[data-close]").forEach(b => b.onclick = close);
          wrap.querySelector("[data-preview]").onclick = () => { close(); showReceiptPreview(sale.id); };
          wrap.querySelector("[data-print]").onclick = async () => {
            try {
              await apiCall("sale_print", { id: sale.id });
              toast("Struk dikirim ke printer", "success");
            } catch (e) { toast(e.message, "error"); }
          };
          if (printAuto) { apiCall("sale_print", { id: sale.id }).catch(() => {}); }
        },
      });
    }

    // shift
    root.querySelector("[data-shift-info]").onclick = () => openShift();
    async function openShift() {
      try {
        const { shift, history } = await apiCall("shift_current", {});
        window.modal({
          title: "Shift Kasir", icon: "banknote", size: "md",
          footer: shift ? `<button class="btn" data-close>Tutup</button><button class="btn btn-danger" data-close-shift>Tutup Shift</button>`
            : `<button class="btn" data-close>Tutup</button><button class="btn btn-primary" data-open-shift>Buka Shift</button>`,
          body: shift ? `<div class="space-y-3">
              <div class="rounded-xl bg-brand-50 dark:bg-brand-950/40 border border-brand-200 dark:border-brand-900 p-3">
                <div class="flex items-center gap-2 text-[12px] font-semibold text-brand-800 dark:text-brand-300"><span class="dot bg-brand-500 animate-pulse"></span> Shift sedang terbuka</div>
                <div class="grid grid-cols-2 gap-2 mt-2 text-[11px]">
                  <div><span class="text-ink-400">Kasir:</span> ${fmt.escape(shift.user_name || "-")}</div>
                  <div><span class="text-ink-400">Dibuka:</span> ${fmt.dateTime(shift.opened_at)}</div>
                  <div><span class="text-ink-400">Kas awal:</span> <span class="num">${fmt.rp(shift.opening_cash)}</span></div>
                </div>
              </div>
              <div>${ui.moneyInput({ label: "Uang fisik dihitung ulang (kas akhir laci)", name: "counted", value: 0, attrs: "data-counted" })}</div>
              <div>${ui.input({ label: "Catatan", name: "note", type: "textarea", attrs: "data-shift-note" })}</div>
            </div>`
            : `<div class="space-y-3">
              <div class="text-[12px] text-ink-500">Belum ada shift terbuka. Buka shift untuk mencatat kas awal laci.</div>
              ${ui.moneyInput({ label: "Kas awal laci", name: "opening", value: window.app.cash.kas_tunai || 0, attrs: "data-opening" })}
            </div>
            ${history.length ? `<div class="mt-4"><div class="text-[11px] font-semibold uppercase text-ink-400 mb-1.5">Riwayat shift</div>
              <div class="space-y-1">${history.slice(0, 5).map(h => `<div class="flex items-center justify-between text-[10.5px] rounded-lg border border-ink-200/70 dark:border-ink-800 px-2.5 py-1.5">
                <span class="text-ink-500">${fmt.dateShort(h.opened_at)} · ${fmt.escape(h.user_name || "")}</span>
                <span class="num font-semibold">${fmt.rp(h.sale_total || 0)}</span></div>`).join("")}</div></div>` : ""}`,
          onMount: ({ wrap, close }) => {
            ui.hydrateMoney(wrap);
            wrap.querySelectorAll("[data-close]").forEach(b => b.onclick = close);
            const ob = wrap.querySelector("[data-open-shift]");
            if (ob) ob.onclick = async () => {
              const opening = fmt.parse(wrap.querySelector("[data-opening]").value);
              await apiCall("shift_open", { opening_cash: opening });
              close(); setShiftLabel(); toast("Shift dibuka", "success");
            };
            const cb = wrap.querySelector("[data-close-shift]");
            if (cb) cb.onclick = async () => {
              const counted = fmt.parse(wrap.querySelector("[data-counted]").value);
              if (!counted) return toast("Isi jumlah uang fisik", "warn");
              const res = await apiCall("shift_close", { counted_cash: counted, note: wrap.querySelector("[data-shift-note]").value });
              close(); setShiftLabel();
              toast(`Shift ditutup. Selisih: ${fmt.rp(res.report.difference)}`, res.report.difference ? "warn" : "success");
            };
          },
        });
      } catch (e) { toast(e.message, "error"); }
    }
    function setShiftLabel() {
      apiCall("shift_current", {}).then(r => {
        const label = root.querySelector("[data-shift-label]");
        if (label) label.textContent = r.shift ? "Shift Buka" : "Buka Shift";
      }).catch(() => {});
    }
    setShiftLabel();

    // keyboard
    const keyHandler = e => {
      if (!document.getElementById("page-root").contains(document.body) || document.querySelector("#modal-root .modal-backdrop")) return;
      if (e.key === "F9") { e.preventDefault(); root.querySelector("[data-checkout]").click(); }
      if (e.key === "F2") { e.preventDefault(); root.querySelector("[data-search]").focus(); }
    };
    document.addEventListener("keydown", keyHandler);
    window.app._kasirKeyHandler && document.removeEventListener("keydown", window.app._kasirKeyHandler);
    window.app._kasirKeyHandler = keyHandler;

    renderCatalog();
    renderCart();
    setPayment("tunai");
    const oh = root.querySelector("[data-offhours-hint]");
    const s = S();
    const now = new Date();
    const cur = now.getHours() * 60 + now.getMinutes();
    const [oh1, om1] = (s.jam_buka || "08:00").split(":").map(Number);
    const [ch1, cm1] = (s.jam_tutup || "15:00").split(":").map(Number);
    const open = cur >= oh1 * 60 + om1 && cur <= ch1 * 60 + cm1;
    oh.innerHTML = open
      ? `<span class="dot bg-brand-500"></span><span class="text-[10.5px]">Jam operasional ${s.jam_buka}–${s.jam_tutup}</span>`
      : `<span class="dot bg-sun-500"></span><span class="text-[10.5px] text-sun-700 dark:text-sun-400">Luar jam operasional</span>`;
    window.icons.hydrate(root);
  };

  // =====================================================================
  // Struk preview modal (dipakai halaman riwayat juga)
  // =====================================================================
  async function showReceiptPreview(saleId) {
    let res;
    try { res = await apiCall("sale_receipt", { id: saleId }); } catch (e) { return toast(e.message, "error"); }
    window.modal({
      title: "Pratinjau Struk Thermal 58mm", icon: "printer", size: "md", footer: false,
      body: `<div class="flex flex-col items-center gap-3">
        <div class="rounded-xl border border-ink-200 dark:border-ink-700 bg-ink-50 dark:bg-ink-800 p-3">
          <img src="${res.url}" class="w-[288px] rounded-md bg-white shadow-sm" alt="struk" />
        </div>
        <div class="text-[10.5px] text-ink-400 text-center">Lebar cetak 32 karakter / 58mm · RongTa · ESC/POS</div>
        <div class="grid grid-cols-2 gap-2 w-full">
          <button class="btn" data-copy><span data-icon="file-text" class="w-4 h-4"></span> Salin Teks</button>
          <button class="btn btn-primary" data-print><span data-icon="printer" class="w-4 h-4"></span> Cetak Struk</button>
        </div>
      </div>`,
      onMount: ({ wrap, close }) => {
        wrap.querySelector("[data-print]").onclick = async () => {
          try { await apiCall("sale_print", { id: saleId }); toast("Struk dikirim ke printer", "success"); }
          catch (e) { toast(e.message, "error"); }
        };
        wrap.querySelector("[data-copy]").onclick = async () => {
          try { await navigator.clipboard.writeText(res.text); toast("Teks struk disalin", "success"); }
          catch (e) { window.downloadBlob(res.text, "struk.txt", "text/plain"); }
        };
      },
    });
  }
  window.showReceiptPreview = showReceiptPreview;
})();
