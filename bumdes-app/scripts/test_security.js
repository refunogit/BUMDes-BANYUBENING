/* Uji keamanan & integritas data (end-to-end terhadap server yang berjalan).
   Jalankan: node scripts/test_security.js
   Membuktikan proteksi benar-benar aktif, bukan hanya teori di dokumen. */
const path = require('path');
const BASE = process.env.BUMDES_URL || 'http://127.0.0.1:8765';

let pass = 0, fail = 0;
function ok(name, cond, detail) {
  if (cond) { pass++; console.log('✅', name); }
  else { fail++; console.log('❌', name, detail ? '→ ' + detail : ''); }
}
async function call(method, params, token) {
  const res = await fetch(BASE + '/api', {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ method, params: params || {}, token }),
  });
  const body = await res.json().catch(() => ({}));
  return { status: res.status, body };
}

(async () => {
  console.log('=== Uji Keamanan & Integritas ===\n');

  // 1. Database tidak boleh dapat diunduh
  for (const p of ['/files/bumdes.db', '/files/bumdes.db-wal', '/files/bumdes.db-shm',
                   '/files/backups/bumdes-2026-01-01.db', '/files/uploads/../../bumdes.db']) {
    const r = await fetch(BASE + p);
    ok(`Database tidak dapat diunduh (${p})`, r.status === 403 || r.status === 404, 'HTTP ' + r.status);
  }

  // 2. Kode sumber tidak boleh disajikan
  for (const p of ['/files/../bumdes/app.py', '/files/../bumdes.spec']) {
    const r = await fetch(BASE + p);
    ok(`Kode sumber terlindungi (${p})`, r.status === 403 || r.status === 404, 'HTTP ' + r.status);
  }

  // 3. Data tanpa login harus ditolak
  for (const m of ['customers', 'products', 'sales', 'dashboard', 'invoices']) {
    const r = await fetch(BASE + '/api/' + m);
    ok(`GET /api/${m} tanpa login ditolak`, r.status === 401, 'HTTP ' + r.status);
  }
  const pos = await call('customers', {}, null);
  ok('POST tanpa token ditolak', pos.status === 401, 'HTTP ' + pos.status);

  // 4. CORS: origin asing ditolak, origin lokal diizinkan
  const evil = await fetch(BASE + '/api', { method: 'OPTIONS', headers: { Origin: 'https://evil.example' } });
  ok('CORS origin asing ditolak', evil.status === 403, 'HTTP ' + evil.status);
  const local = await fetch(BASE + '/api', { method: 'OPTIONS', headers: { Origin: 'http://localhost:8765' } });
  ok('CORS origin lokal diizinkan', local.status === 204, 'HTTP ' + local.status);

  // 5. Header keamanan
  const home = await fetch(BASE + '/');
  const h = home.headers;
  ok('CSP diterapkan', /script-src 'self'/.test(h.get('content-security-policy') || ''));
  ok('X-Content-Type-Options: nosniff', h.get('x-content-type-options') === 'nosniff');
  ok('Referrer-Policy', h.get('referrer-policy') === 'no-referrer');
  ok('X-Frame-Options', h.get('x-frame-options') === 'SAMEORIGIN');
  ok('CSP tidak dobel', !/,.*script-src/g.test((h.get('content-security-policy') || '').replace(/^.*?script-src/, 'script-src')));

  // 6. Login benar & salah
  const bad = await call('login', { username: 'admin', password: 'jangan-pernah-benar-xyz' });
  ok('Password salah ditolak (401)', bad.status === 401, 'HTTP ' + bad.status);
  const good = await call('login', { username: 'admin', password: 'admin123' });
  ok('Login benar berhasil', good.status === 200 && good.body.data && good.body.data.token);
  const token = good.body.data.token;

  // 7. Token sesi cukup panjang (entropi)
  ok('Token sesi ≥ 32 karakter', token.length >= 32, 'panjang ' + token.length);

  // 8. Endpoint diagnosa database bekerja
  const health = await call('db_health', {}, token);
  ok('db_health mengembalikan data', health.status === 200 && health.body.data.ok !== undefined);
  if (health.body.data) {
    const d = health.body.data;
    ok('Integritas SQLite "ok"', (d.checks.quick_check || d.health.quick_check) === 'ok');
    ok('Tidak ada pelanggaran foreign key', (d.checks.foreign_keys || 0) === 0);
    ok('Jurnal seimbang (debit = kredit)', Math.abs(d.checks.journal_balance_diff || 0) < 0.5,
       'selisih ' + d.checks.journal_balance_diff);
    ok('Tidak ada akun bersaldo negatif', (d.checks.abnormal_balances || []).length === 0,
       JSON.stringify(d.checks.abnormal_balances));
    ok('Query piutang memakai indeks', /USING INDEX/.test(d.query_plans.receivables_status || ''),
       d.query_plans.receivables_status);
    ok('Query invoice memakai indeks', /USING INDEX/.test(d.query_plans.invoices_status || ''),
       d.query_plans.invoices_status);
  }

  // 9. Logout membatalkan token
  await call('logout', { token }, token);
  const after = await call('customers', {}, token);
  ok('Token tidak berlaku setelah logout', after.status === 401, 'HTTP ' + after.status);

  // 10. Audit log mencatat kejadian penting
  const login2 = await call('login', { username: 'admin', password: 'admin123' });
  const t2 = login2.body.data.token;
  const logs = await call('audit_log', {}, t2);
  const actions = (logs.body.data.logs || []).map(l => l.action);
  ok('Audit mencatat login', actions.includes('login'));
  ok('Audit mencatat login gagal', actions.includes('login_gagal'));

  // 11. Path traversal tidak membocorkan berkas di luar folder
  for (const p of ['/files/..%2f..%2fetc%2fpasswd', '/assets/../bumdes/db.py']) {
    const r = await fetch(BASE + p);
    ok(`Path traversal ditolak (${p})`, r.status === 403 || r.status === 404, 'HTTP ' + r.status);
  }

  // 12. Unggahan: SVG berisi script & HTML palsu harus ditolak
  const svgPayload = 'data:image/svg+xml;base64,' + Buffer.from('<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>').toString('base64');
  const htmlPayload = 'data:image/png;base64,' + Buffer.from('<html><script>alert(1)</script></html>').toString('base64');
  for (const [label, payload] of [['SVG berisi script', svgPayload], ['HTML mengaku PNG', htmlPayload]]) {
    const r = await call('upload_asset', { kind: 'stempel', data: payload }, t2);
    ok(`Unggahan ditolak (${label})`, !r.body.ok, r.body.error || 'diterima');
  }

  // 13. Jembatan PyWebView tidak boleh melayani data tanpa sesi
  const { execFileSync } = require('child_process');
  const bridgeProbe = `
import json, sys
sys.path.insert(0, '.')
from bumdes.webview_bridge import Bridge
b = Bridge()
print("NOSES|" + ("ok" if not json.loads(b.call("products", "{}"))["ok"] else "lolos"))
print("HEALTH|" + ("ok" if json.loads(b.call("health"))["ok"] else "gagal"))
r = json.loads(b.call("login", json.dumps({"username": "admin", "password": "admin123"})))
tok = (r.get("data") or {}).get("token") or ""
b.set_token(tok)
print("WITH|" + ("ok" if json.loads(b.call("products", "{}"))["ok"] else "gagal"))
b.call("logout", "{}")
print("AFTER|" + ("ok" if not json.loads(b.call("products", "{}"))["ok"] else "lolos"))
`;
  try {
    const out = execFileSync(path.join(__dirname, '..', '.venv', 'bin', 'python'), ['-c', bridgeProbe],
      { cwd: path.join(__dirname, '..'), encoding: 'utf8', timeout: 60000 });
    const map = Object.fromEntries(out.trim().split('\n').map(l => l.split('|')));
    ok('Jembatan native: data tanpa sesi ditolak', map.NOSES === 'ok', map.NOSES);
    ok('Jembatan native: health tetap terbuka', map.HEALTH === 'ok', map.HEALTH);
    ok('Jembatan native: data dengan sesi dilayani', map.WITH === 'ok', map.WITH);
    ok('Jembatan native: sesi mati setelah logout', map.AFTER === 'ok', map.AFTER);
  } catch (e) {
    ok('Jembatan native dapat diuji', false, String(e.message).slice(0, 80));
  }

  console.log(`\nHASIL: ${pass} ✅ / ${fail} ❌`);
  process.exit(fail ? 1 : 0);
})().catch(e => { console.error('Uji gagal dijalankan:', e); process.exit(1); });
