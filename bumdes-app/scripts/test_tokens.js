/* Uji identitas visual: kelengkapan ikon, palet warna, dan kontras WCAG AA.
   Dijalankan dengan: node scripts/test_tokens.js
   Exit code 0 = semua lolos. */
const fs = require('fs');
const path = require('path');

const webDir = path.join(__dirname, '..', 'web');
let pass = 0, fail = 0;
const ok = (cond, label, detail) => {
  if (cond) { pass++; console.log('✅', label); }
  else { fail++; console.log('❌', label, detail ? '→ ' + detail : ''); }
};

// ── 1. Kumpulan ikon ────────────────────────────────────────────────────
const iconSrc = fs.readFileSync(path.join(webDir, 'js/icons.js'), 'utf8');
const body = iconSrc.slice(iconSrc.indexOf('const P ='), iconSrc.indexOf('const ALIASES'));
const defined = new Set();
for (const m of body.matchAll(/^\s{4}"?([a-zA-Z0-9-]+)"?:/gm)) defined.add(m[1]);
ok(defined.size >= 100, `ikon terdefinisi ≥ 100 (aktual ${defined.size})`);

// setiap pemakaian di HTML/JS harus punya ikon (memperhitungkan alias)
const aliasMap = {};
for (const m of iconSrc.matchAll(/"([a-z0-9-]+)":\s*"([a-z0-9-]+)"/g)) aliasMap[m[1]] = m[2];
const files = ['index.html', ...fs.readdirSync(path.join(webDir, 'js')).filter(f => f.endsWith('.js')).map(f => 'js/' + f)];
const used = new Map();
for (const f of files) {
  const t = fs.readFileSync(path.join(webDir, f), 'utf8');
  const put = n => { if (!used.has(n)) used.set(n, new Set()); used.get(n).add(f); };
  for (const m of t.matchAll(/data-icon=["']([a-z0-9-]+)["']/g)) put(m[1]);
  for (const m of t.matchAll(/icon:\s*["']([a-z0-9-]+)["']/g)) put(m[1]);
  for (const m of t.matchAll(/unitIcon\("([A-Z]+)"\)/g)) { /* dipetakan terpisah */ }
}
// ikon yang dipilih lewat peta unit tetap harus ada di set
for (const n of ['atk', 'fotocopy', 'laminating', 'banner', 'listrik', 'pulsa', 'box']) {
  ok(defined.has(n), `ikon unit "${n}" tersedia`);
}
const missing = [...used.keys()].filter(n => !defined.has(n) && !(aliasMap[n] && defined.has(aliasMap[n])));
ok(missing.length === 0, 'tidak ada ikon yang dipakai tapi tidak terdefinisi', missing.join(', '));

// ── 2. Palet warna ──────────────────────────────────────────────────────
const cfg = fs.readFileSync(path.join(__dirname, '..', 'tailwind.config.js'), 'utf8');
const expect = {
  'brand-500': '#10b981', 'brand-700': '#047857',
  'sky-500': '#0aabf0', 'gold-500': '#d69e27', 'sun-400': '#facc15',
};
for (const [name, hex] of Object.entries(expect)) {
  ok(cfg.includes(hex), `token ${name} = ${hex}`);
}
ok(/brand-ribbon/.test(cfg), 'gradien identitas brand-ribbon ada di konfigurasi');

// kelas identitas benar-benar ter-generate ke CSS hasil build
const css = fs.readFileSync(path.join(webDir, 'assets/tailwind.css'), 'utf8');
for (const cls of ['.bg-brand-ribbon', '.bg-gold-500', '.text-gold-700', '.badge-gold', '.badge-sun', '.kpi-money', '.nav-item.active']) {
  ok(css.includes(cls), `CSS ter-build memuat ${cls}`);
}

// ── 3. Kontras WCAG AA ─────────────────────────────────────────────────
const hex2rgb = h => h.replace('#', '').match(/../g).map(x => parseInt(x, 16));
const lum = h => {
  const [r, g, b] = hex2rgb(h).map(c => {
    c /= 255;
    return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
};
const ratio = (a, b) => {
  const la = lum(a), lb = lum(b);
  return (Math.max(la, lb) + 0.05) / (Math.min(la, lb) + 0.05);
};
const pairs = [
  ['tombol utama (putih di brand-700)', '#ffffff', '#047857'],
  ['nav aktif hijau (putih di #036b4a)', '#ffffff', '#036b4a'],
  ['nav aktif sky (putih di #086da5)', '#ffffff', '#086da5'],
  ['teks sky-700 di putih', '#086da5', '#ffffff'],
  ['teks gold-700 di putih', '#935c19', '#ffffff'],
  ['teks gold-800 di gold-50', '#794a1c', '#fdfaef'],
  ['teks sun-700 di sun-50', '#a16207', '#fefce8'],
  ['teks ink-500 di ink-50', '#64748b', '#f7f9fb'],
  ['mode gelap brand-300 di ink-900', '#6ee7b7', '#101c2b'],
  ['mode gelap sky-300 di ink-900', '#75daff', '#101c2b'],
  ['mode gelap gold-300 di ink-900', '#ecce6b', '#101c2b'],
  ['mode gelap sun-300 di ink-900', '#fde047', '#101c2b'],
];
for (const [label, fg, bg] of pairs) {
  const r = ratio(fg, bg);
  ok(r >= 4.5, `kontras AA ${label} (${r.toFixed(2)}:1)`);
}

// ── 4. Warna unit memakai token merek ──────────────────────────────────
const schemaSrc = fs.readFileSync(path.join(__dirname, '..', 'bumdes/schema.py'), 'utf8');
const unitColors = [...schemaSrc.matchAll(/"(emerald|sky|sun|gold|bronze|amber|rose|violet|orange|teal)"\s*,\s*\d\)/g)].map(m => m[1]);
ok(unitColors.length === 6, `enam unit punya warna (aktual ${unitColors.length})`);
const allowed = new Set(['emerald', 'sky', 'sun', 'gold', 'bronze', 'amber']);
const badColor = unitColors.filter(c => !allowed.has(c));
ok(badColor.length === 0, 'semua warna unit di dalam palet merek', badColor.join(', '));

// ── 5. Tidak ada sisa warna lama di UI ─────────────────────────────────
const leftovers = [];
for (const f of files.filter(f => !f.includes('vendor'))) {
  const t = fs.readFileSync(path.join(webDir, f), 'utf8');
  for (const m of t.matchAll(/\b(teal|violet)-(?:[1-9]00|50)\b/g)) leftovers.push(`${f}: ${m[0]}`);
}
// "to-teal-700" di app.js hanya dipakai untuk *menghapus* kelas lama pada
// placeholder logo (classList.remove), jadi bukan sisa warna aktif.
const realLeftovers = leftovers.filter(l => !(l.includes('app.js') && l.includes('teal-700')));
ok(realLeftovers.length === 0, 'tidak ada kelas violet/teal lama di UI', realLeftovers.slice(0, 5).join(', '));

console.log(`\nHASIL: ${pass} ✅ / ${fail} ❌`);
process.exit(fail ? 1 : 0);
