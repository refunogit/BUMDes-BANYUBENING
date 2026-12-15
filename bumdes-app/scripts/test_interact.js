/* Uji interaksi: kasir checkout, editor invoice, modal restok, preset periode */
const fs = require('fs'), path = require('path');
const { JSDOM, VirtualConsole } = require('/home/user/BUMDes-BANYUBENING/bumdes-app/node_modules/jsdom');
const webDir = path.join(__dirname, '..', 'web');
const read = p => fs.readFileSync(path.join(webDir, p), 'utf8');
const BASE = 'http://127.0.0.1:8765';
const errors = [];

(async () => {
  const vc = new VirtualConsole();
  vc.on('jsdomError', e => errors.push('jsdom: ' + e.message));
  vc.on('error', (...a) => errors.push('console: ' + a.join(' ')));
  const dom = new JSDOM(read('index.html').replace(/<script[^>]*><\/script>/g, ''), { url: BASE + '/', runScripts: 'outside-only', pretendToBeVisual: true, virtualConsole: vc });
  const { window } = dom;
  window.fetch = async (u, o) => { const r = await fetch(BASE + u, o); const t = await r.text(); return { ok: r.ok, status: r.status, json: async () => JSON.parse(t), text: async () => t }; };
  ['js/vendor.js', 'js/icons.js', 'js/ui.js', 'js/pages.js', 'js/pages2.js', 'js/pages3.js', 'js/pages4.js', 'js/kasir.js', 'js/app.js'].forEach(f => { try { window.eval(read(f)); } catch (e) { errors.push(`eval ${f}: ${e.message}`); } });
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  window.document.getElementById('login-username').value = 'admin';
  window.document.getElementById('login-password').value = 'admin123';
  window.document.getElementById('login-form').dispatchEvent(new window.Event('submit'));
  await sleep(1800);
  const doc = window.document;
  const root = () => doc.getElementById('page-root');
  const modalRoot = () => doc.getElementById('modal-root');
  const txt = el => (el.textContent || '').replace(/\s+/g, ' ').trim();

  // ---------- 1. KASIR: tambah produk → keranjang → checkout tunai
  window.location.hash = '#/kasir'; await sleep(1500);
  let tiles = root().querySelectorAll('[data-product], .pos-item, [data-add-product]');
  console.log('grid produk (tiles):', tiles.length);
  if (tiles.length) {
    tiles[0].click(); await sleep(200);
    console.log('item keranjang:', root().querySelector('[data-cart-body], [data-cart]') ? 'ada' : 'tidak');
    console.log('subtotal:', txt(root().querySelector('[data-subtotal]') || { textContent: '?' }));
  }
  // pilih tab pembayaran tunai & checkout
  const cashTab = root().querySelector('[data-pay="tunai"], [data-paytunai]');
  if (cashTab) cashTab.click();
  await sleep(200);
  const paidInput = root().querySelector('[data-paid], [name=paid]');
  if (paidInput) { paidInput.value = '100000'; paidInput.dispatchEvent(new window.Event('input')); }
  await sleep(150);
  const checkoutBtn = root().querySelector('[data-checkout], [data-pay-btn], [data-submit-sale]');
  console.log('tombol checkout:', !!checkoutBtn);
  if (checkoutBtn) {
    checkoutBtn.click();
    await sleep(2200);
    const m = modalRoot().textContent.replace(/\s+/g, ' ').trim();
    console.log('modal setelah checkout:', m.slice(0, 160) || '(tidak ada)');
  }

  // ---------- 2. RIWAYAT → detail transaksi
  window.location.hash = '#/riwayat'; await sleep(1500);
  const rows = root().querySelectorAll('tbody tr');
  console.log('baris riwayat:', rows.length);
  const viewBtn = root().querySelector('[data-detail], [data-view]');
  if (viewBtn) { viewBtn.click(); await sleep(900); console.log('detail modal:', modalRoot().textContent.replace(/\s+/g, ' ').trim().slice(0, 130) || '(kosong)'); }
  modalRoot().querySelectorAll('[data-close]').forEach(b => b.click());

  // ---------- 3. PIUTANG → tab invoice → buka editor invoice
  window.location.hash = '#/piutang'; await sleep(1800);
  const tabs = root().querySelectorAll('[data-tab]');
  console.log('tab piutang:', tabs.length);
  const invTab = Array.from(tabs).find(t => /invoice/i.test(t.textContent));
  if (invTab) { invTab.click(); await sleep(900); }
  const newInv = root().querySelector('[data-new-invoice], [data-invoice-new]');
  console.log('tombol invoice baru:', !!newInv);
  if (newInv) {
    newInv.click(); await sleep(1500);
    const preview = doc.querySelector('[data-inv-preview], .invoice-preview');
    console.log('editor invoice terbuka:', !!preview, '| preview F4:', preview ? txt(preview).slice(0, 80) : '-');
    window.history.back();
  }

  // ---------- 4. KAS → modal pengeluaran & restok
  window.location.hash = '#/kas'; await sleep(1800);
  for (const sel of ['[data-expense]', '[data-restock]']) {
    const btn = root().querySelector(sel);
    console.log(sel, ':', !!btn);
    if (btn) { btn.click(); await sleep(700); console.log('  modal:', !!modalRoot().querySelector('.modal'), '| judul:', txt(modalRoot()).slice(0, 70)); modalRoot().querySelectorAll('[data-close]').forEach(b => b.click()); await sleep(200); }
  }

  // ---------- 5. JURNAL → ganti tab buku besar → pilih akun
  window.location.hash = '#/jurnal'; await sleep(1500);
  const bukuTab = Array.from(root().querySelectorAll('[data-tab]')).find(t => /buku/i.test(t.textContent));
  if (bukuTab) { bukuTab.click(); await sleep(1200); const accs = root().querySelectorAll('[data-acc]'); console.log('akun buku besar:', accs.length); if (accs[2]) { accs[2].click(); await sleep(900); } console.log('buku besar:', txt(root()).slice(0, 120)); }

  // ---------- 6. LABA RUGI → tab neraca
  window.location.hash = '#/laba-rugi'; await sleep(1600);
  const neracaTab = Array.from(root().querySelectorAll('[data-tab]')).find(t => /neraca/i.test(t.textContent));
  if (neracaTab) { neracaTab.click(); await sleep(1200); console.log('neraca:', txt(root()).includes('SEIMBANG') ? 'SEIMBANG ✓' : txt(root()).slice(0, 100)); }

  // ---------- 7. PENGATURAN → edit nama & simpan
  window.location.hash = '#/pengaturan/profil'; await sleep(1300);
  const nameInp = root().querySelector('[data-f=nama_bumdes]');
  console.log('input nama:', !!nameInp, '| nilai:', nameInp && nameInp.value);
  if (nameInp) {
    const saveBtn = root().querySelector('[data-save]');
    const orig = nameInp.value;
    nameInp.value = orig;   // simpan nilai sama agar DB tidak berubah
    saveBtn.click(); await sleep(1200);
    console.log('toast simpan:', txt(doc.getElementById('toast-root') || { textContent: '' }).slice(0, 60));
  }

  console.log('\nERRORS:', errors.length);
  errors.slice(0, 12).forEach(e => console.log(' -', e.slice(0, 240)));
  process.exit(0);
})();
