/* Uji integrasi UI memakai jsdom: jalankan halaman & tangkap error runtime */
const fs = require('fs');
const path = require('path');
const { JSDOM, VirtualConsole } = require('jsdom');

const BASE = 'http://127.0.0.1:8765';
const webDir = path.join(__dirname, '..', 'web');

function read(p) { return fs.readFileSync(path.join(webDir, p), 'utf8'); }

async function main() {
  const html = read('index.html').replace(/<script[^>]*><\/script>/g, '');
  const vc = new VirtualConsole();
  const errors = [];
  vc.on('jsdomError', e => errors.push('jsdomError: ' + (e.message || e)));
  vc.on('error', (...a) => errors.push('console.error: ' + a.join(' ')));
  const dom = new JSDOM(html, {
    url: BASE + '/', runScripts: 'outside-only', pretendToBeVisual: true, virtualConsole: vc,
  });
  const { window } = dom;
  window.fetch = (url, opts) => fetch(BASE + url, opts);
  window.localStorage.setItem('bumdes.theme', 'light');
  window.matchMedia = window.matchMedia || (() => ({ matches: false, addListener() {}, removeListener() {}, addEventListener() {}, removeEventListener() {} }));
  window.scrollTo = () => {};
  window.HTMLElement.prototype.scrollIntoView = () => {};

  const files = ['js/theme-boot.js', 'js/vendor.js', 'js/icons.js', 'js/ui.js', 'js/pages.js', 'js/pages2.js', 'js/pages3.js', 'js/pages4.js', 'js/kasir.js', 'js/app.js'];
  for (const f of files) {
    try { window.eval(read(f)); } catch (e) { errors.push(`eval ${f}: ${e.message}`); }
  }
  // trigger DOMContentLoaded (scripts dieval setelah DOM siap)
  window.document.dispatchEvent(new window.Event('DOMContentLoaded'));

  // login via form
  await new Promise(r => setTimeout(r, 300));
  window.document.getElementById('login-username').value = 'admin';
  window.document.getElementById('login-password').value = 'admin123';
  const form = window.document.getElementById('login-form');
  const submitBtn = form.querySelector('button[type=submit]');
  if (submitBtn) submitBtn.click(); else form.dispatchEvent(new window.Event('submit'));
  await new Promise(r => setTimeout(r, 2500));
  console.log('login visible:', !window.document.getElementById('login-screen').classList.contains('hidden'),
    '| app visible:', !window.document.getElementById('app-shell').classList.contains('hidden'));

  const routes = [
    '#/dashboard', '#/kasir', '#/produk', '#/kategori', '#/pln', '#/pelanggan',
    '#/riwayat', '#/piutang', '#/kas',
    '#/jurnal', '#/neraca-saldo', '#/laba-rugi', '#/ekuitas', '#/pajak', '#/gaji',
    '#/pengaturan/profil', '#/pengaturan/template', '#/pengaturan/printer', '#/pengaturan/akun',
    '#/pengaturan/keamanan',
  ];
  for (const route of routes) {
    window.location.hash = route;
    await new Promise(r => setTimeout(r, 900));
    const root = window.document.getElementById('page-root');
    const txt = (root.textContent || '').replace(/\s+/g, ' ').trim();
    const bad = /Gagal memuat halaman|Halaman belum tersedia/.test(txt);
    console.log(bad ? '❌' : '✅', route, '| len:', txt.length, bad ? '| ' + txt.slice(0, 200) : '');
  }
  // klik beberapa tombol penting
  window.location.hash = '#/produk';
  await new Promise(r => setTimeout(r, 800));
  const root = window.document.getElementById('page-root');
  const addBtn = root.querySelector('[data-add], [data-empty-add]');
  if (addBtn) { addBtn.click(); await new Promise(r => setTimeout(r, 400)); }
  console.log('modal produk terbuka:', !!window.document.querySelector('#modal-root .modal'));
  const modalInput = window.document.querySelector('#modal-root #modal-form [name=name]');
  console.log('form nama ada:', !!modalInput);

  window.addEventListener('unhandledrejection', e => errors.push('unhandled: ' + (e.reason && (e.reason.message || e.reason))));
  console.log('\nERRORS:', errors.length);
  errors.slice(0, 15).forEach(e => console.log(' -', e.slice(0, 300)));
  process.exit(0);
}
main().catch(e => { console.error('FATAL', e); process.exit(1); });
