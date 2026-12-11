/* pages4.js — pengaturan: profil, template struk/invoice, printer & QRIS, akun */
(function () {
  "use strict";
  window.PAGES = window.PAGES || {};
  const P = window.PAGES;
  const ui = window.ui;
  const S = () => window.app.settings || {};

  function settingsLayout(root, title, sub, activeTab, bodyHTML) {
    const tabs = [
      { id: "profil", label: "Profil & Logo BUMDes", icon: "store", route: "#/pengaturan/profil" },
      { id: "template", label: "Template Struk 58mm & Invoice", icon: "file-text", route: "#/pengaturan/template" },
      { id: "printer", label: "Printer Thermal & QRIS", icon: "printer", route: "#/pengaturan/printer" },
      { id: "akun", label: "Akun & Password", icon: "lock", route: "#/pengaturan/akun" },
      { id: "keamanan", label: "Database & Keamanan", icon: "shield", route: "#/pengaturan/keamanan" },
    ];
    return `<div class="animate-slide-up space-y-4">
      ${ui.pageHeader({ title: title || "Pengaturan", icon: "settings", breadcrumb: "Pengaturan", sub: sub })}
      <div class="grid grid-cols-1 lg:grid-cols-[248px_1fr] gap-3 items-start">
        <div class="card p-2 lg:sticky lg:top-3">
          ${tabs.map(t => `<button class="nav-subitem w-full !px-3 !py-2.5 ${activeTab === t.id ? "active" : ""}" data-ptab="${t.route}">
            <span data-icon="${t.icon}" class="w-4 h-4"></span><span>${t.label}</span></button>`).join("")}
          <div class="mt-2 pt-2 border-t border-ink-200 dark:border-ink-800 px-2 pb-1">
            <div class="text-[9.5px] uppercase font-semibold text-ink-400 mb-1.5">Aplikasi</div>
            <div class="text-[10.5px] text-ink-500 space-y-0.5">
              <div>Versi 1.0.0 · Offline</div>
              <div>Database lokal SQLite</div>
            </div>
          </div>
        </div>
        <div class="space-y-3">${bodyHTML}</div>
      </div>
    </div>`;
  }

  /** Kartu unggah logo: pratinjau + tombol unggah / hapus. */
  function logoUploader(kind, title, hint, url, icon) {
    return `<div class="rounded-xl border border-ink-200 dark:border-ink-700 p-3" data-logo-box="${kind}">
      <div class="flex items-center gap-2 mb-2">
        <span data-icon="${icon}" class="w-3.5 h-3.5 text-brand-600"></span>
        <div class="text-[12px] font-semibold text-ink-800 dark:text-ink-100">${title}</div>
      </div>
      <div class="flex items-start gap-3">
        <div class="w-[92px] h-[92px] shrink-0 rounded-xl border border-dashed border-ink-300 dark:border-ink-600 bg-ink-50 dark:bg-ink-800/60 flex items-center justify-center overflow-hidden" data-preview="${kind}">
          ${url
            ? `<img src="${url}?t=${Date.now()}" alt="${title}" class="max-w-full max-h-full object-contain" />`
            : `<div class="text-center px-1.5"><span data-icon="${icon}" class="w-6 h-6 mx-auto text-ink-300 dark:text-ink-600"></span>
                <div class="text-[9px] text-ink-400 mt-1 leading-tight">Belum diunggah</div></div>`}
        </div>
        <div class="flex-1 min-w-0 space-y-1.5">
          <label class="btn btn-xs w-full cursor-pointer justify-center">
            <span data-icon="upload" class="w-3 h-3"></span> ${url ? "Ganti" : "Unggah"} ${title}
            <input type="file" accept="image/png,image/jpeg,image/webp" class="hidden" data-upload="${kind}" />
          </label>
          ${url ? `<button class="btn btn-xs w-full justify-center text-rose-600 dark:text-rose-400 hover:!bg-rose-50 dark:hover:!bg-rose-950/40" data-remove-logo="${kind}">
            <span data-icon="trash" class="w-3 h-3"></span> Hapus</button>` : ""}
          <div class="text-[9.5px] text-ink-400 leading-snug">${hint}</div>
        </div>
      </div>
    </div>`;
  }

  /** Baca berkas gambar sebagai data URL + validasi ukuran/tipe. */
  function readImageFile(file) {
    return new Promise((resolve, reject) => {
      if (!file) return reject(new Error("Tidak ada berkas dipilih"));
      if (!/^image\/(png|jpeg|webp|svg\+xml)$/.test(file.type)) {
        return reject(new Error("Format harus PNG, JPG, atau WEBP"));
      }
      if (file.size > 4 * 1024 * 1024) return reject(new Error("Ukuran maksimal 4 MB"));
      const reader = new FileReader();
      reader.onload = () => resolve(reader.result);
      reader.onerror = () => reject(new Error("Gagal membaca berkas"));
      reader.readAsDataURL(file);
    });
  }

  async function uploadLogo(kind, file, root) {
    const data = await readImageFile(file);
    const res = await apiCall("upload_asset", { kind, data });
    window.app.settings = res.settings;
    window.app.media = res.media;
    if (window.applyLogoSlots) window.applyLogoSlots();
    if (window.reRender) window.reRender(route);   // route = fungsi global (force reload)
    toast(`${kind === "logo_pln" ? "Logo PLN" : "Logo BUMDes"} berhasil diunggah`, "success");
    return res;
  }

  function bindPTabs(root) {
    root.querySelectorAll("[data-ptab]").forEach(b => b.onclick = () => go(b.dataset.ptab));
  }

  async function saveSettings(patch, opts) {
    opts = opts || {};
    const res = await apiCall("settings_update", { settings: patch });
    window.app.settings = res.settings;
    window.app.media = res.media || window.app.media;
    if (window.applyBrandingSafe) window.applyBrandingSafe();
    if (!opts.silent) toast("Pengaturan disimpan", "success");
    return res;
  }

  // =====================================================================
  // PROFIL & LOGO
  // =====================================================================
  P["/pengaturan/profil"] = async function (params, ctx) {
    const root = ctx.root;
    const s = S();
    const media = window.app.media || {};
    root.innerHTML = settingsLayout(root, "Profil & Logo BUMDes", "Identitas yang dipakai pada kop laporan, struk, invoice, dan slip gaji.", "profil", `
      ${ui.card({
        title: "Logo Dokumen & Struk", icon: "image",
        sub: "Unggah sendiri logo BUMDes dan logo PLN — aplikasi tidak menyertakan logo bawaan.",
        body: `<div class="grid grid-cols-1 sm:grid-cols-2 gap-4" data-logo-grid>
          ${logoUploader("logo", "Logo BUMDes", "Kop laporan F4, invoice, slip gaji & struk retail", media.logo, "store")}
          ${logoUploader("logo_pln", "Logo PLN", "Kanan atas struk pembayaran listrik PLN", media.logo_pln, "zap")}
        </div>
        <div class="mt-3 rounded-xl bg-sky-50 dark:bg-sky-950/30 border border-sky-200 dark:border-sky-900 px-3 py-2 text-[11px] text-sky-800 dark:text-sky-300 flex items-start gap-2">
          <span data-icon="info" class="w-3.5 h-3.5 shrink-0 mt-px"></span>
          <div>Format didukung: <b>PNG, JPG, WEBP</b> (maks. 4 MB). PNG dengan latar transparan paling rapi.
          Bila logo belum diunggah, dokumen tetap tercetak rapi tanpa gambar.</div>
        </div>
        <div class="mt-3 flex flex-wrap items-center gap-4">
          <label class="flex items-center gap-2 cursor-pointer select-none text-[12px] text-ink-700 dark:text-ink-200">
            <input type="checkbox" class="check w-4 h-4 rounded" ${s.show_logo_struk ? "checked" : ""} data-f=show_logo_struk /> Cetak logo pada struk retail
          </label>
          <label class="flex items-center gap-2 cursor-pointer select-none text-[12px] text-ink-700 dark:text-ink-200">
            <input type="checkbox" class="check w-4 h-4 rounded" ${s.show_logo_pln_struk ? "checked" : ""} data-f=show_logo_pln_struk /> Cetak logo PLN pada struk listrik
          </label>
        </div>` })}
      ${ui.card({
        title: "Identitas BUMDes", icon: "store", body: `<div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
            ${ui.input({ label: "Nama BUMDes", value: s.nama_bumdes, attrs: "data-f=nama_bumdes" })}
            ${ui.input({ label: "Subjudul / Unit Usaha", value: s.subjudul_bumdes, attrs: "data-f=subjudul_bumdes" })}
            ${ui.input({ label: "Badan Hukum", value: s.badan_hukum, attrs: "data-f=badan_hukum" })}
            ${ui.input({ label: "Nomor Telepon", value: s.telp_bumdes, attrs: "data-f=telp_bumdes" })}
            ${ui.input({ label: "Email", value: s.email_bumdes, attrs: "data-f=email_bumdes" })}
            ${ui.input({ label: "Website", value: s.website_bumdes, attrs: "data-f=website_bumdes" })}
        </div>` })}
      ${ui.card({
        title: "Alamat Kantor", icon: "store", body: `<div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <div class="sm:col-span-2">${ui.input({ label: "Alamat Jalan", value: s.alamat_bumdes, attrs: "data-f=alamat_bumdes" })}</div>
          ${ui.input({ label: "Desa", value: s.desa, attrs: "data-f=desa" })}
          ${ui.input({ label: "Kecamatan", value: s.kecamatan, attrs: "data-f=kecamatan" })}
          ${ui.input({ label: "Kabupaten", value: s.kabupaten, attrs: "data-f=kabupaten" })}
          ${ui.input({ label: "Provinsi / Kode Pos", value: s.provinsi + " / " + s.kode_pos, attrs: "data-provinsi-kodepos", readonly: true, hint: "Diatur otomatis (Prov. " + fmt.escape(s.provinsi) + " · " + fmt.escape(s.kode_pos) + ")" })}
        </div>` })}
      ${ui.card({
        title: "Pejabat Penandatangan", icon: "users", sub: "Dipakai pada tanda tangan laporan F4 & slip gaji",
        body: `<div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
          ${ui.input({ label: "Nama Ketua", value: s.nama_ketua, attrs: "data-f=nama_ketua" })}
          ${ui.input({ label: "Jabatan", value: s.jabatan_ketua, attrs: "data-f=jabatan_ketua" })}
          ${ui.input({ label: "Nama Bendahara", value: s.nama_bendahara, attrs: "data-f=nama_bendahara" })}
          ${ui.input({ label: "Jabatan", value: s.jabatan_bendahara, attrs: "data-f=jabatan_bendahara" })}
        </div>` })}
      ${ui.card({
        title: "Jam Operasional & Tutup Buku", icon: "clock",
        body: `<div class="grid grid-cols-2 sm:grid-cols-4 gap-3 items-end">
          ${ui.input({ label: "Jam Buka", type: "time", value: s.jam_buka, attrs: "data-f=jam_buka" })}
          ${ui.input({ label: "Jam Tutup", type: "time", value: s.jam_tutup, attrs: "data-f=jam_tutup" })}
          <div>${ui.input({ label: "Zona Waktu", type: "select", value: s.zona_waktu, options: [{ value: "WIB", label: "WIB" }], attrs: "data-f=zona_waktu" })}</div>
          <div class="pb-1">${ui.input({ label: "Tutup Buku Otomatis", type: "checkbox", value: !!s.auto_close, attrs: "data-f=auto_close" })}</div>
        </div>
        <div class="mt-3 rounded-xl bg-sky-50 dark:bg-sky-950/30 border border-sky-200 dark:border-sky-900 px-3 py-2 text-[11px] text-sky-800 dark:text-sky-300">
          Tutup buku bulanan otomatis dijalankan setiap akhir bulan 23:59; tutup buku tahunan (pajak & bagi hasil) setiap akhir Desember pada 00:00 setelah tahunan.
        </div>` })}
      <div class="flex justify-end gap-2">
        <button class="btn btn-primary" data-save><span data-icon="save" class="w-4 h-4"></span> Simpan Profil</button>
      </div>
    `);
    window.icons.hydrate(root);
    bindPTabs(root);
    root.querySelector("[data-save]").onclick = (ev) => ui.busy(ev.currentTarget, async () => {
      const patch = {};
      root.querySelectorAll("[data-f]").forEach(inp => {
        const key = inp.dataset.f;
        let val = inp.type === "checkbox" ? inp.checked : inp.value;
        if (key === "auto_close") val = val ? 1 : 0;
        patch[key] = val;
      });
      try { await saveSettings(patch); window.refreshHeaderData(); }
      catch (e) { toast(e.message, "error"); }
    });
    // unggah logo (BUMDes / PLN)
    root.querySelectorAll("[data-upload]").forEach(inp => inp.onchange = async () => {
      const kind = inp.dataset.upload;
      inp.disabled = true;
      try { await uploadLogo(kind, inp.files[0], root); }
      catch (e) { toast(e.message, "error"); inp.disabled = false; inp.value = ""; }
    });
    // hapus logo (kembali ke placeholder)
    root.querySelectorAll("[data-remove-logo]").forEach(btn => btn.onclick = async () => {
      const kind = btn.dataset.removeLogo;
      const label = kind === "logo_pln" ? "Logo PLN" : "Logo BUMDes";
      const ok = await confirmDialog({
        title: `Hapus ${label}?`, danger: true, okText: "Ya, hapus",
        message: `${label} akan dilepas dari dokumen & struk. Anda dapat mengunggahnya kembali kapan saja.`,
      });
      if (!ok) return;
      try {
        await apiCall("settings_update", { settings: { [kind === "logo_pln" ? "logo_pln_path" : "logo_path"]: "" } });
        const res = await apiCall("bootstrap", {});
        window.app.settings = res.settings; window.app.media = res.media;
        toast(`${label} dihapus`, "success");
        // `route` adalah fungsi global window.route(force) untuk memuat ulang halaman
        if (window.reRender) window.reRender(route); else window.route(true);
      } catch (e) { toast(e.message, "error"); }
    });
  };

  // =====================================================================
  // TEMPLATE STRUK & INVOICE
  // =====================================================================
  P["/pengaturan/template"] = async function (params, ctx) {
    const root = ctx.root;
    const s = S();
    root.innerHTML = settingsLayout(root, "Template Struk 58mm & Invoice", "Atur teks footer struk, kebijakan retur, syarat invoice, tarif unit, dan pajak & bagi hasil.", "template", `
      <div class="grid grid-cols-1 xl:grid-cols-2 gap-3">
        ${ui.card({
          title: "Struk Thermal 58mm", icon: "printer", sub: "Lebar 32 karakter · RongTa / WOYA",
          body: `<div class="space-y-3">
            ${ui.input({ label: "Kebijakan Retur (kolom kiri struk)", type: "textarea", value: s.kebijakan_retur, attrs: "data-f=kebijakan_retur" })}
            ${ui.input({ label: "Footer Struk Retail", type: "textarea", value: s.footer_struk, attrs: "data-f=footer_struk" })}
            ${ui.input({ label: "Footer Struk Listrik PLN", type: "textarea", value: s.footer_struk_pln, attrs: "data-f=footer_struk_pln" })}
            <div class="flex items-center justify-between">
              ${ui.input({ label: "Cetak logo pada struk", type: "checkbox", value: !!s.show_logo_struk, attrs: "data-f=show_logo_struk" })}
              ${ui.input({ label: "Cetak otomatis setelah transaksi", type: "checkbox", value: !!s.printer_auto, attrs: "data-f=printer_auto" })}
            </div>
          </div>` })}
        ${ui.card({
          title: "Pratinjau Struk", icon: "eye", body: `<div class="flex justify-center">
            <div class="w-[260px] rounded-xl border border-ink-200 dark:border-ink-700 bg-white p-4 font-mono text-[9.5px] leading-[1.7] text-black shadow-inner">
              ${(window.app.media && window.app.media.logo)
                ? `<div class="flex justify-center mb-1"><img src="${window.app.media.logo}" class="h-10 object-contain" alt="logo" /></div>`
                : `<div class="text-center text-[8px] text-ink-400 italic mb-1">(logo BUMDes belum diunggah)</div>`}
              <div class="text-center font-bold text-[11px]">${fmt.escape(s.nama_bumdes)}</div>
              <div class="text-center text-[8px]">${fmt.escape(s.alamat_bumdes)}</div>
              <div class="text-center text-[8px]">Telp. ${fmt.escape(s.telp_bumdes)}</div>
              <div class="border-t border-dashed border-black my-1.5"></div>
              <div class="flex justify-between"><span>No. Nota</span><span>TRX-00124</span></div>
              <div class="flex justify-between"><span>Kasir</span><span>Admin</span></div>
              <div class="flex justify-between"><span>Pelanggan</span><span>Umum</span></div>
              <div class="border-t border-dashed border-black my-1.5"></div>
              <div>Buku Tulis 38 Lbr</div>
              <div class="flex justify-between"><span>Rp 5.000 x 2 pcs</span><span>Rp 10.000</span></div>
              <div>Fotocopy A4</div>
              <div class="flex justify-between"><span>Rp 300 x 10 lbr</span><span>Rp 3.000</span></div>
              <div class="border-t border-dashed border-black my-1.5"></div>
              <div class="flex justify-between font-bold text-[11px]"><span>TOTAL</span><span>Rp 13.000</span></div>
              <div class="flex justify-between"><span>TUNAI</span><span>Rp 20.000</span></div>
              <div class="flex justify-between"><span>KEMBALI</span><span>Rp 7.000</span></div>
              <div class="border-t border-dashed border-black my-1.5"></div>
              <div class="text-[8px] whitespace-pre-line">${fmt.escape(s.kebijakan_retur || "")}</div>
              <div class="border-t border-dashed border-black my-1.5"></div>
              <div class="text-center text-[8px] whitespace-pre-line">${fmt.escape(s.footer_struk || "")}</div>
            </div></div>` })}
        ${ui.card({
          title: "Invoice Pemdes (F4)", icon: "file-text", sub: "215 × 330 mm — syarat, rekening, catatan default",
          body: `<div class="space-y-3">
            ${ui.input({ label: "Rekening Pembayaran", type: "textarea", value: s.invoice_rekening, attrs: "data-f=invoice_rekening" })}
            ${ui.input({ label: "Syarat & Ketentuan", type: "textarea", value: s.invoice_terms, attrs: "data-f=invoice_terms" })}
            ${ui.input({ label: "Catatan Default", type: "textarea", value: s.invoice_notes, attrs: "data-f=invoice_notes" })}
          </div>` })}
        ${ui.card({
          title: "Tarif Unit Usaha & Layanan", icon: "tag", sub: "Dipakai otomatis oleh kalkulator kasir",
          body: `<div class="grid grid-cols-2 gap-3">
            ${ui.moneyInput({ label: "Tarif banner per m²", value: s.tarif_banner_m2, attrs: "data-f=tarif_banner_m2" })}
            ${ui.moneyInput({ label: "Jasa desain banner", value: s.tarif_banner_desain, attrs: "data-f=tarif_banner_desain" })}
            ${ui.moneyInput({ label: "Mata ayam per pcs", value: s.tarif_banner_mataayam, attrs: "data-f=tarif_banner_mataayam" })}
            ${ui.moneyInput({ label: "Fotocopy per lembar", value: s.tarif_fotocopy, attrs: "data-f=tarif_fotocopy" })}
            ${ui.moneyInput({ label: "Admin bank PLN", value: s.admin_bank_listrik, attrs: "data-f=admin_bank_listrik" })}
            ${ui.moneyInput({ label: "Biaya layanan PLN", value: s.biaya_layanan_listrik, attrs: "data-f=biaya_layanan_listrik" })}
            ${ui.moneyInput({ label: "Margin pulsa", value: s.margin_pulsa, attrs: "data-f=margin_pulsa" })}
            ${ui.moneyInput({ label: "Gaji pokok default", value: s.slip_gaji_pokok, attrs: "data-f=slip_gaji_pokok" })}
          </div>` })}
        ${ui.card({
          title: "Pajak & Bagi Hasil Desa", icon: "shield", sub: "Parameter tutup buku akhir tahun (Desember 00:00)",
          body: `<div class="grid grid-cols-2 gap-3">
            ${ui.input({ label: "PPh Final UMKM (%)", type: "number", value: s.pph_rate, attrs: 'data-f=pph_rate step="0.01" min="0"' })}
            ${ui.input({ label: "Mode Bagi Hasil (PADes)", type: "select", value: s.pades_mode, options: [{ value: "persen", label: "Persentase omzet" }, { value: "nominal", label: "Nominal tetap" }, { value: "kas", label: "Kas terealisasi" }], attrs: "data-f=pades_mode" })}
            ${ui.input({ label: "PADes (%)", type: "number", value: s.pades_rate, attrs: 'data-f=pades_rate step="0.1" min="0"' })}
            ${ui.moneyInput({ label: "PADes nominal tetap", value: s.pades_nominal, attrs: "data-f=pades_nominal" })}
            ${ui.input({ label: "Cadangan Kas BUMDes (%)", type: "number", value: s.kas_bumdes_rate, attrs: 'data-f=kas_bumdes_rate step="0.1" min="0"' })}
            <div class="flex items-end text-[10.5px] text-ink-400 leading-snug">Cadangan kas adalah alokasi laba (bukan beban), masuk ke akun 3-121.</div>
          </div>` })}
      </div>
      <div class="flex justify-end gap-2">
        <button class="btn btn-primary" data-save><span data-icon="save" class="w-4 h-4"></span> Simpan Template & Tarif</button>
      </div>
    `);
    window.icons.hydrate(root);
    bindPTabs(root);
    root.querySelector("[data-save]").onclick = (ev) => ui.busy(ev.currentTarget, async () => {
      const patch = {};
      root.querySelectorAll("[data-f]").forEach(inp => {
        const key = inp.dataset.f;
        if (inp.type === "checkbox") patch[key] = inp.checked ? 1 : 0;
        else if (inp.dataset.money !== undefined) patch[key] = fmt.parse(inp.value);
        else if (["pph_rate", "pades_rate", "kas_bumdes_rate"].includes(key)) patch[key] = parseFloat(String(inp.value).replace(",", ".")) || 0;
        else patch[key] = inp.value;
      });
      try { await saveSettings(patch); refreshHeaderSafe(); }
      catch (e) { toast(e.message, "error"); }
    });
    ui.hydrateMoney(root);
  };

  // =====================================================================
  // PRINTER & QRIS
  // =====================================================================
  P["/pengaturan/printer"] = async function (params, ctx) {
    const root = ctx.root;
    const s = S();
    const media = window.app.media || {};
    let printers = [];
    try { printers = (await apiCall("printers", {})).printers || []; } catch (e) {}

    root.innerHTML = settingsLayout(root, "Printer Thermal & QRIS GoPay", "Konfigurasi printer struk 58mm (RongTa / WOYA) dan QRIS GoPay Merchant.", "printer", `
      ${ui.card({
        title: "Printer Thermal 58mm", icon: "printer", sub: "Windows Print Spooler + perintah raw ESC/POS",
        body: `<div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <div>
            <label class="label" for="printer-select">Printer Terdeteksi</label>
            <select class="input select" id="printer-select" data-printer-select aria-label="Pilih printer thermal">
              <option value="">— Gunakan printer default Windows —</option>
              ${printers.map(p => `<option value="${fmt.escape(p.name)}" ${p.name === s.printer_name ? "selected" : ""}>${fmt.escape(p.name)}${p.default ? " (default)" : ""}</option>`).join("")}
              ${printers.some(p => p.name === s.printer_name) || !s.printer_name ? "" : `<option value="${fmt.escape(s.printer_name)}" selected>${fmt.escape(s.printer_name)} (tersimpan)</option>`}
            </select>
            <div class="hint">${printers.length ? printers.map(p => `${fmt.escape(p.name)}${p.driver ? " · " + fmt.escape(p.driver) : ""}`).slice(0, 2).join("<br/>") : "Tidak ada printer terdeteksi (mode simulasi)"}</div>
          </div>
          <div class="space-y-2.5">
            ${ui.input({ label: "Lebar cetak (karakter)", type: "number", value: s.printer_width || 32, attrs: 'data-f=printer_width min="24" max="48"' })}
            ${ui.input({ label: "Cetak struk otomatis setiap transaksi", type: "checkbox", value: !!s.printer_auto, attrs: "data-f=printer_auto" })}
          </div>
        </div>
        <div class="flex flex-wrap gap-2 mt-4">
          <button class="btn btn-sm" data-test-print><span data-icon="printer" class="w-3.5 h-3.5"></span> Uji Cetak</button>
          <button class="btn btn-sm" data-refresh-printers><span data-icon="refresh" class="w-3.5 h-3.5"></span> Deteksi Ulang</button>
          <button class="btn btn-sm" data-jobs><span data-icon="list" class="w-3.5 h-3.5"></span> Riwayat Cetak</button>
        </div>
        <div class="mt-3 rounded-xl bg-ink-50 dark:bg-ink-800/60 border border-ink-200 dark:border-ink-700 p-3 text-[11px] text-ink-500 dark:text-ink-400 space-y-1">
          <div class="font-semibold text-ink-700 dark:text-ink-200 flex items-center gap-1.5"><span data-icon="info" class="w-3.5 h-3.5"></span> Catatan driver</div>
          <div>• Pasang <b>RongTaDriverInstall V2.64</b> lalu pilih port USB001 / sesuai perangkat.</div>
          <div>• Struk dirender sebagai bitmap 384 dot (48mm) agar kolom kiri/kanan dan logo rapi, lalu dikirim sebagai perintah ESC/POS <span class="font-mono">GS v 0</span>.</div>
          <div>• Tersedia mode simulasi (file .bin) bila aplikasi dijalankan di luar Windows.</div>
        </div>` })}
      ${ui.card({
        title: "QRIS GoPay Merchant", icon: "qr", sub: "Pembayaran non-tunai masuk ke akun 1-101 Kas Bank / Saldo QRIS",
        body: `<div class="flex flex-wrap gap-5">
          <div class="text-center">
            <div class="w-[168px] h-[168px] rounded-xl border border-dashed border-ink-300 dark:border-ink-600 bg-white dark:bg-ink-800 p-2 flex items-center justify-center">
              ${media.qris
                ? `<img src="${media.qris}" alt="Gambar QRIS merchant" class="w-full h-full object-contain" data-qris-preview />`
                : `<div class="text-center text-ink-400"><span data-icon="qr" class="w-8 h-8 mx-auto"></span>
                    <div class="text-[9.5px] mt-1 leading-tight">QRIS belum<br/>diunggah</div></div>`}
            </div>
            <label class="btn btn-xs mt-2 cursor-pointer"><span data-icon="upload" class="w-3 h-3"></span> Unggah Gambar QRIS
              <input type="file" accept="image/*" class="hidden" data-upload="qris" /></label>
          </div>
          <div class="flex-1 min-w-[240px] space-y-3">
            ${ui.input({ label: "Nama Merchant", value: s.qris_merchant, attrs: "data-f=qris_merchant" })}
            ${ui.input({ label: "NMID / ID Merchant", value: s.qris_nmid, attrs: "data-f=qris_nmid" })}
            ${ui.input({ label: "QRIS aktif (tampil di pop-up kasir)", type: "checkbox", value: !!s.qris_enabled, attrs: "data-f=qris_enabled" })}
            <button class="btn btn-sm" data-test-qris><span data-icon="eye" class="w-3.5 h-3.5"></span> Pratinjau Pop-up QRIS</button>
          </div>
        </div>` })}
      <div class="flex justify-end gap-2">
        <button class="btn btn-primary" data-save><span data-icon="save" class="w-4 h-4"></span> Simpan Pengaturan</button>
      </div>
    `);
    window.icons.hydrate(root);
    bindPTabs(root);
    root.querySelector("[data-save]").onclick = (ev) => ui.busy(ev.currentTarget, async () => {
      const patch = {};
      const sel = root.querySelector("[data-printer-select]");
      patch.printer_name = sel.value;
      root.querySelectorAll("[data-f]").forEach(inp => {
        const key = inp.dataset.f;
        if (inp.type === "checkbox") patch[key] = inp.checked ? 1 : 0;
        else if (inp.type === "number") patch[key] = Number(inp.value) || 0;
        else patch[key] = inp.value;
      });
      try { await saveSettings(patch); refreshHeaderSafe(); }
      catch (e) { toast(e.message, "error"); }
    });
    root.querySelector("[data-test-print]").onclick = async (e) => {
      const btn = e.currentTarget;
      btn.disabled = true;
      try {
        const res = await apiCall("receipt_test", { printer: root.querySelector("[data-printer-select]").value });
        toast(res.mode === "file" ? `Simulasi cetak OK (${res.bytes} byte) — file .bin dibuat` : `Struk uji terkirim ke ${res.printer}`, "success");
      } catch (err) { toast(err.message, "error"); }
      finally { btn.disabled = false; }
    };
    root.querySelector("[data-refresh-printers]").onclick = () => reRender(route);
    root.querySelector("[data-jobs]").onclick = async () => {
      const { jobs } = await apiCall("print_jobs", {});
      window.modal({
        title: "Riwayat Cetak", icon: "printer", size: "lg", footer: false,
        body: ui.table({
          compact: true,
          columns: [
            { label: "Waktu", render: j => `<span class="text-[11px]">${fmt.dateTime(j.created_at)}</span>` },
            { label: "Judul", render: j => `<div class="text-[11.5px] font-medium">${fmt.escape(j.title)}</div><div class="text-[10px] text-ink-400">${fmt.escape(j.printer || "-")}</div>` },
            { label: "Jenis", render: j => ui.badge(j.kind, "gray") },
            { label: "Status", render: j => ui.badge(j.status, j.status === "TERKIRIM" ? "green" : "amber") },
            { label: "", cls: "w-12", render: j => `<button class="icon-btn !w-7 !h-7" data-job="${j.id}" aria-label="Lihat detail pekerjaan cetak" title="Lihat detail"><span data-icon="eye" class="w-3.5 h-3.5"></span></button>` },
          ],
          rows: jobs,
          emptyOpts: { icon: "printer", title: "Belum ada riwayat cetak" },
        }),
        onMount: ({ wrap }) => {
          wrap.querySelectorAll("[data-job]").forEach(b => b.onclick = () => {
            const job = jobs.find(x => x.id === Number(b.dataset.job));
            if (job) window.modal({ title: job.title, icon: "receipt", size: "sm", footer: false, body: `<pre class="text-[10px] font-mono whitespace-pre-wrap bg-ink-50 dark:bg-ink-800 p-3 rounded-xl text-ink-700 dark:text-ink-200">${fmt.escape(job.content)}</pre>` });
          });
        },
      });
    };
    root.querySelector("[data-test-qris]").onclick = () => {
      const qr = (window.app.media && window.app.media.qris) || "";
      window.modal({
        title: "Pembayaran QRIS GoPay", icon: "qr", size: "sm", footer: false,
        body: `<div class="text-center space-y-3">
          <div class="inline-flex flex-col items-center rounded-2xl border-2 border-sky-200 bg-white p-3">
            ${qr ? `<img src="${qr}" alt="Kode QR untuk pembayaran" class="w-[240px] h-[240px] object-contain" />`
                  : `<div class="w-[240px] h-[240px] flex flex-col items-center justify-center text-ink-400">
                       <span data-icon="qr" class="w-12 h-12"></span>
                       <div class="text-[10px] mt-2 text-center px-4 leading-snug">Gambar QRIS belum diunggah.<br/>Unggah dahulu di kolom sebelah.</div></div>`}
            <div class="mt-2 text-[10px] font-bold text-ink-700">QRIS · ${fmt.escape(s.qris_merchant || "")}</div>
            <div class="text-[9px] text-ink-400 font-mono">${fmt.escape(s.qris_nmid || "")}</div>
          </div>
          <div class="text-3xl font-bold num text-ink-900 dark:text-white">${fmt.rp(17500)}</div>
          <button class="btn btn-primary w-full" data-close>Pembayaran Diterima</button></div>`,
        onMount: ({ wrap, close }) => { wrap.querySelectorAll("[data-close]").forEach(b => b.onclick = close); },
      });
    };
    root.querySelectorAll("[data-upload]").forEach(inp => inp.onchange = async () => {
      const file = inp.files[0];
      if (!file) return;
      const reader = new FileReader();
      reader.onload = async () => {
        try {
          const res = await apiCall("upload_asset", { kind: inp.dataset.upload, data: reader.result });
          window.app.media = res.media;
          root.querySelector("[data-qris-preview]").src = res.media.qris + "?t=" + Date.now();
          toast("Gambar QRIS diperbarui", "success");
        } catch (e) { toast(e.message, "error"); }
      };
      reader.readAsDataURL(file);
    });
  };

  // =====================================================================
  // DATABASE & KEAMANAN
  // =====================================================================
  P["/pengaturan/keamanan"] = async function (params, ctx) {
    const root = ctx.root;
    const [rep, backups] = await Promise.all([apiCall("db_health", {}), apiCall("backups_list", {})]);

    const checks = rep.health || {};
    const okAll = rep.ok && checks.ok;
    const plan = rep.query_plans || {};
    const planRows = Object.entries(plan).map(([name, detail]) => {
      const scan = /SCAN/i.test(detail) && !/USING (COVERING )?INDEX/i.test(detail);
      return `<div class="flex items-center justify-between gap-3 py-1.5 border-b border-ink-100 dark:border-ink-800 last:border-0">
        <span class="text-[11.5px] font-mono text-ink-600 dark:text-ink-300">${fmt.escape(name)}</span>
        ${ui.badge(scan ? "SCAN" : "INDEX", scan ? "amber" : "green")}
      </div>`;
    }).join("");

    root.innerHTML = settingsLayout(root, "Database & Keamanan",
      "Kesehatan basis data, backup terverifikasi, dan status proteksi aplikasi — dipantau langsung, bukan asumsi.",
      "keamanan", `
      ${ui.card({
        title: "Kesehatan Database", icon: okAll ? "check-circle" : "alert-triangle",
        sub: "Pemeriksaan integritas SQLite, foreign key, dan keseimbangan jurnal",
        actions: `<button class="btn btn-sm" data-refresh><span data-icon="refresh" class="w-3.5 h-3.5"></span> Periksa Ulang</button>`,
        body: `<div class="grid grid-cols-2 lg:grid-cols-4 gap-2.5 mb-3">
          ${[
            { label: "Integritas", value: (checks.quick_check || "?").toUpperCase(), ok: (checks.quick_check === "ok") },
            { label: "Foreign Key", value: (checks.fk_violations || 0) + " pelanggaran", ok: !checks.fk_violations },
            { label: "Ukuran DB", value: (checks.size_kb || 0) + " KB", ok: true },
            { label: "Mode Jurnal", value: String(checks.journal_mode || "?").toUpperCase(), ok: true },
          ].map(x => `<div class="rounded-xl border border-ink-200 dark:border-ink-800 px-3 py-2.5">
            <div class="text-[10px] uppercase tracking-wide font-medium text-ink-500">${x.label}</div>
            <div class="text-[13px] font-bold num mt-0.5 ${x.ok ? "text-brand-600 dark:text-brand-400" : "text-rose-600 dark:text-rose-400"}">${fmt.escape(x.value)}</div>
          </div>`).join("")}
        </div>
        <div class="grid grid-cols-2 sm:grid-cols-4 gap-2.5 mb-3">
          ${ui.statRow([
            { label: "Tabel", value: rep.tables || 0 },
            { label: "Indeks", value: rep.indexes || 0 },
            { label: "Selisih Jurnal", value: fmt.rp(checks.journal_balance_diff || 0), cls: Math.abs(checks.journal_balance_diff || 0) < 0.5 ? "text-brand-600 dark:text-brand-400" : "text-rose-600" },
            { label: "Status", value: okAll ? "SEHAT" : "PERIKSA", cls: okAll ? "text-brand-600 dark:text-brand-400" : "text-sun-600" },
          ])}
        </div>
        <div class="grid grid-cols-2 sm:grid-cols-4 gap-2.5 mb-3">
          ${ui.statRow([
            { label: "Stok Minus", value: (checks.negative_stock || []).length, cls: (checks.negative_stock || []).length ? "text-rose-600" : "text-brand-600 dark:text-brand-400" },
            { label: "Tgl Masa Depan", value: checks.future_dated || 0, cls: (checks.future_dated || 0) ? "text-rose-600" : "text-brand-600 dark:text-brand-400" },
            { label: "Dokumen Ganda", value: ((checks.duplicates || {}).payroll || 0) + ((checks.duplicates || {}).tax || 0), cls: (((checks.duplicates || {}).payroll || 0) + ((checks.duplicates || {}).tax || 0)) ? "text-rose-600" : "text-brand-600 dark:text-brand-400" },
            { label: "Indeks Unik", value: checks.unique_indexes || 0, cls: "text-ink-600 dark:text-ink-300" },
          ])}
        </div>
        ${(rep.checks.abnormal_balances || []).length ? `
        <div class="rounded-xl bg-sun-50 dark:bg-sun-950/30 border border-sun-200 dark:border-sun-900 p-3 mb-3">
          <div class="flex items-start gap-2">
            <span data-icon="alert-triangle" class="w-4 h-4 text-sun-600 dark:text-sun-400 shrink-0 mt-0.5"></span>
            <div class="min-w-0">
              <div class="text-[11.5px] font-semibold text-sun-900 dark:text-sun-200">Akun bersaldo tidak wajar (negatif)</div>
              <div class="text-[11px] text-sun-800 dark:text-sun-300 mt-0.5 leading-snug">
                ${rep.checks.abnormal_balances.map(a => `${fmt.escape(a.code)} ${fmt.escape(a.name)} = ${fmt.rp(a.saldo)}`).join(" · ")}
              </div>
              <div class="text-[10.5px] text-sun-700/80 dark:text-sun-400/80 mt-1">
                Akun aset seharusnya tidak negatif. Periksa modal awal atau jurnal terkait.
              </div>
            </div>
          </div>
        </div>` : ""}
        <div class="rounded-xl bg-ink-50 dark:bg-ink-800/50 border border-ink-200 dark:border-ink-700 p-3">
          <div class="text-[10.5px] font-semibold uppercase tracking-wide text-ink-500 mb-1.5">Rencana Query Jalur Panas</div>
          ${planRows || '<div class="text-[11px] text-ink-400">Tidak ada data.</div>'}
          <div class="text-[10.5px] text-ink-400 mt-2">Status <b>INDEX</b> berarti query memakai indeks (cepat). <b>SCAN</b> berarti tabel dibaca penuh.</div>
        </div>` })}

      ${ui.card({
        title: "Proteksi Aplikasi", icon: "shield", sub: "Lapisan keamanan yang aktif pada server lokal",
        body: `<div class="space-y-1.5">
          ${[
            ["Kata sandi", "PBKDF2-SHA256 200.000 iterasi + salt acak", true],
            ["Percobaan login", "Dibatasi 5 kali, terkunci 60 detik per username", true],
            ["Sesi", "Token acak 256-bit, kedaluwarsa otomatis setelah 12 jam idle", true],
            ["Berkas database", "Tidak dapat diunduh lewat HTTP (/files/ hanya folder uploads)", true],
            ["Akses API", "Semua data wajib sesi login; GET tanpa sesi ditolak", true],
            ["CORS", "Hanya origin lokal aplikasi; origin asing ditolak 403", true],
            ["Audit", "Login, login gagal, logout, backup, VACUUM tercatat", true],
            ["Cadangan harian", "Otomatis + verifikasi quick_check sebelum dianggap sah", true],
          ].map(([t, d, on]) => `<div class="flex items-start gap-2.5 rounded-lg px-2 py-1.5 hover:bg-ink-50 dark:hover:bg-ink-800/40">
            <span data-icon="${on ? "check-circle" : "x-circle"}" class="w-3.5 h-3.5 shrink-0 mt-0.5 ${on ? "text-brand-500" : "text-rose-500"}"></span>
            <div class="min-w-0"><span class="text-[12px] font-semibold text-ink-800 dark:text-ink-100">${t}</span>
            <span class="text-[11.5px] text-ink-500 dark:text-ink-400"> — ${d}</span></div>
          </div>`).join("")}
        </div>` })}

      ${ui.card({
        title: "Cadangan & Perawatan", icon: "database", sub: "Salinan terverifikasi — aman untuk pemulihan bencana",
        actions: `<button class="btn btn-sm btn-primary" data-backup><span data-icon="download" class="w-3.5 h-3.5"></span> Backup Sekarang</button>`,
        body: `<div class="space-y-1.5 max-h-[240px] overflow-y-auto">
          ${(backups.backups || []).length ? (backups.backups || []).map(b => `
            <div class="flex items-center justify-between gap-2 rounded-lg border border-ink-200 dark:border-ink-800 px-2.5 py-1.5">
              <div class="min-w-0"><div class="text-[11.5px] font-medium text-ink-700 dark:text-ink-200 truncate font-mono">${fmt.escape(b.name)}</div>
              <div class="text-[10px] text-ink-400">${fmt.dateTime(b.mtime)} · ${b.size_kb} KB</div></div>
              ${ui.badge(b.verified ? "TERVERIFIKASI" : "BELUM DICEK", b.verified ? "green" : "amber")}
            </div>`).join("") : ui.empty({ icon: "archive", title: "Belum ada cadangan", sub: "Cadangan harian dibuat otomatis saat aplikasi dibuka." })}
        </div>
        <div class="mt-3 flex flex-wrap gap-2">
          <button class="btn btn-sm" data-vacuum><span data-icon="sparkles" class="w-3.5 h-3.5"></span> Rapikan Database (VACUUM)</button>
        </div>
        <div class="mt-2 text-[10.5px] text-ink-400 leading-snug">Backup disalin ke <span class="font-mono">data/backup/</span>. Untuk pemulihan, tutup aplikasi lalu ganti <span class="font-mono">data/bumdes.db</span> dengan berkas cadangan pilihan.</div>` })}
    `);
    window.icons.hydrate(root);
    bindPTabs(root);

    root.querySelector("[data-refresh]").onclick = () => reRender(route);
    root.querySelector("[data-backup]").onclick = (e) => ui.busy(e.currentTarget, async () => {
      try {
        const res = await apiCall("backup_now", {});
        toast(`Backup tersimpan & terverifikasi: ${res.file}`, "success");
        reRender(route);
      } catch (err) { toast(err.message, "error"); }
    });
    root.querySelector("[data-vacuum]").onclick = async (e) => {
      const ok = await confirmDialog({
        title: "Rapikan database?", message: "VACUUM memadatkan berkas database. Proses ini aman, tetapi sebaiknya tidak dilakukan saat sedang ada transaksi.",
        okText: "Ya, rapikan",
      });
      if (!ok) return;
      ui.busy(e.currentTarget, async () => {
        try {
          const res = await apiCall("db_vacuum", {});
          toast(`Database dirapikan · ${res.health.size_kb} KB`, "success");
          reRender(route);
        } catch (err) { toast(err.message, "error"); }
      });
    };
  };

  // =====================================================================
  // AKUN & PASSWORD
  // =====================================================================
  P["/pengaturan/akun"] = async function (params, ctx) {
    const root = ctx.root;
    const [{ users }, logs] = await Promise.all([apiCall("users", {}), apiCall("audit_log", {})]);
    root.innerHTML = settingsLayout(root, "Akun & Password", "Role tunggal (Admin + Kasir) dengan akses penuh untuk operasional harian, CRUD, pengaturan, dan pelaporan.", "akun", `
      <div class="grid grid-cols-1 xl:grid-cols-2 gap-3">
        ${ui.card({
          title: "Daftar Akun", icon: "users", pad: false,
          actions: `<button class="btn btn-xs btn-primary" data-add-user><span data-icon="plus" class="w-3 h-3"></span> Akun</button>`,
          body: `<div class="mt-1">${ui.table({
            compact: true,
            columns: [
              { label: "Pengguna", render: u => `<div class="flex items-center gap-2">${ui.avatar(u.name, "w-7 h-7 text-[9px]")}<div><div class="text-[11.5px] font-semibold">${fmt.escape(u.name)}</div><div class="text-[10px] text-ink-400 font-mono">${fmt.escape(u.username)}</div></div></div>` },
              { label: "Role", render: u => ui.badge((u.role || "admin").toUpperCase(), "green") },
              { label: "Login Terakhir", render: u => `<span class="text-[10.5px] text-ink-500">${u.last_login ? fmt.dateTime(u.last_login) : "—"}</span>`, cls: "hidden sm:table-cell" },
              { label: "", cls: "w-20 text-right", render: u => `<div class="flex justify-end gap-1">
                <button class="icon-btn !w-7 !h-7" data-edit-user="${u.id}" aria-label="Ubah pengguna" title="Ubah pengguna"><span data-icon="edit" class="w-3.5 h-3.5"></span></button>
                ${u.id !== window.app.user.id ? `<button class="icon-btn !w-7 !h-7 hover:!bg-rose-50 hover:!text-rose-600" data-del-user="${u.id}" aria-label="Hapus" title="Hapus"><span data-icon="trash" class="w-3.5 h-3.5"></span></button>` : ""}</div>` },
            ],
            rows: users,
          })}</div>` })}
        <div class="space-y-3">
          ${ui.card({
            title: "Ubah Password Saya", icon: "lock",
            body: `<div class="space-y-3">
              ${ui.input({ label: "Password Lama", type: "password", attrs: "data-old-pass" })}
              ${ui.input({ label: "Password Baru", type: "password", attrs: "data-new-pass", hint: "minimal 6 karakter" })}
              ${ui.input({ label: "Ulangi Password Baru", type: "password", attrs: "data-new-pass2" })}
              <button class="btn btn-primary w-full" data-change-pass><span data-icon="save" class="w-4 h-4"></span> Simpan Password</button>
            </div>` })}
          ${ui.card({
            title: "Backup Database", icon: "save", sub: "Salinan otomatis dibuat sekali sehari",
            body: `<div class="flex flex-wrap gap-2">
              <button class="btn btn-sm" data-backup-now><span data-icon="download" class="w-3.5 h-3.5"></span> Backup Sekarang</button>
              <button class="btn btn-sm" data-reset-demo><span data-icon="rotate-ccw" class="w-3.5 h-3.5"></span> Reset Data Demo</button>
            </div>
            <div class="text-[10.5px] text-ink-400 mt-2 leading-relaxed">Reset demo akan menghapus SELURUH data dan membuat ulang contoh. Berguna sebelum serah terima produksi.</div>` })}
        </div>
      </div>
      ${ui.card({
        title: "Audit Log", icon: "history", pad: false, sub: `${logs.logs.length} aktivitas terakhir`,
        body: `<div class="mt-1 max-h-[320px] overflow-y-auto">${ui.table({
          compact: true,
          columns: [
            { label: "Waktu", render: l => `<span class="text-[10.5px] text-ink-500">${fmt.dateTime(l.ts)}</span>` },
            { label: "Pengguna", render: l => `<span class="text-[11px] font-medium">${fmt.escape(l.username || "-")}</span>` },
            { label: "Aksi", render: l => ui.badge(l.action, "gray") },
            { label: "Detail", render: l => `<span class="text-[10.5px] text-ink-500 truncate block max-w-[420px]">${fmt.escape(l.detail || "")}</span>` },
          ],
          rows: logs.logs,
        })}</div>` })}
    `);
    window.icons.hydrate(root);
    bindPTabs(root);

    root.querySelector("[data-change-pass]").onclick = async () => {
      const oldPass = root.querySelector("[data-old-pass]").value;
      const newPass = root.querySelector("[data-new-pass]").value;
      const repeat = root.querySelector("[data-new-pass2]").value;
      if (newPass !== repeat) return toast("Password baru tidak sama", "warn");
      try {
        await apiCall("change_password", { old_password: oldPass, new_password: newPass });
        toast("Password berhasil diubah", "success");
        root.querySelectorAll("[data-old-pass],[data-new-pass],[data-new-pass2]").forEach(i => i.value = "");
      } catch (e) { toast(e.message, "error"); }
    };

    const userForm = (u) => {
      u = u || {};
      ui.formModal({
        title: u.id ? "Ubah Akun" : "Tambah Akun", icon: "users",
        body: `${ui.input({ label: "Nama Lengkap", name: "name", value: u.name, required: true })}
          <div class="mt-3">${ui.input({ label: "Username", name: "username", value: u.username, required: true })}</div>
          <div class="mt-3">${ui.input({ label: "Password " + (u.id ? "(kosongkan jika tetap)" : ""), name: "password", type: "password" })}</div>
          <div class="mt-3">${ui.input({ label: "Role", name: "role", type: "select", options: [{ value: "admin", label: "Admin & Kasir (akses penuh)" }], value: u.role || "admin" })}</div>`,
        okText: "Simpan",
        onSubmit: async (d) => { d.id = u.id; await apiCall("user_save", { user: d }); toast("Akun tersimpan", "success"); reRender(route); },
      });
    };
    root.querySelector("[data-add-user]").onclick = () => userForm();
    root.querySelectorAll("[data-edit-user]").forEach(b => b.onclick = () => userForm(users.find(u => u.id === Number(b.dataset.editUser))));
    root.querySelectorAll("[data-del-user]").forEach(b => b.onclick = async () => {
      const ok = await confirmDialog({ title: "Hapus akun?", danger: true });
      if (!ok) return;
      try { await apiCall("user_delete", { id: Number(b.dataset.delUser) }); toast("Akun dihapus", "success"); reRender(route); }
      catch (e) { toast(e.message, "error"); }
    });
    root.querySelector("[data-backup-now]").onclick = async () => {
      try { const r = await apiCall("backup_now", {}); toast(`Backup dibuat: ${r.file}`, "success"); }
      catch (e) { toast(e.message, "error"); }
    };
    root.querySelector("[data-reset-demo]").onclick = async () => {
      const ok = await confirmDialog({
        title: "Reset seluruh data?", danger: true, okText: "Lanjutkan",
        message: "Semua transaksi, produk, dan pengaturan akan dihapus lalu dibuat ulang data contoh.",
      });
      if (!ok) return;
      const ok2 = await confirmDialog({
        title: "Konfirmasi terakhir", danger: true, okText: "Hapus & Reset",
        message: "Ketik tombol di bawah untuk menghapus permanen. Aplikasi akan keluar dari sesi.",
      });
      if (!ok2) return;
      try { await apiCall("demo_reset", { confirm: "RESET" }); toast("Database demo dibuat ulang. Silakan login ulang.", "success"); setTimeout(() => location.reload(), 1200); }
      catch (e) { toast(e.message, "error"); }
    };
  };

  function refreshHeaderSafe() { if (window.refreshHeaderData) window.refreshHeaderData(); }
  window.refreshHeaderSafe = refreshHeaderSafe;
})();
