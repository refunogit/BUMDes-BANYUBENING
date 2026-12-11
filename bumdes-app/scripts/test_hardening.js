/* Uji ketahanan & validasi data (regresi bug hasil audit menyeluruh).
   Berjalan tanpa server: membuat database sementara sendiri.
   Jalankan: node scripts/test_hardening.js  */
const { execFileSync } = require('child_process');
const path = require('path');
const fs = require('fs');
const os = require('os');

const PY = path.join(__dirname, '..', '.venv', 'bin', 'python');
const APP = path.join(__dirname, '..');

const script = String.raw`
import sys, os, tempfile, threading, base64
sys.path.insert(0, os.getcwd())
from bumdes import schema, sales, cash, ledger
from bumdes.db import Database
from bumdes.api import API, ApiError

ok = fail = 0
def check(cond, label, detail=""):
    global ok, fail
    if cond:
        ok += 1; print("OK|" + label)
    else:
        fail += 1; print("GAGAL|" + label + "|" + str(detail)[:90])

def fresh():
    p = os.path.join(tempfile.mkdtemp(), "t.db")
    db = Database(p); schema.create_schema(db); schema.seed_master(db)
    u = db.one("SELECT id FROM units WHERE code='ATK'")
    db.execute("INSERT INTO products(code,name,unit_id,type,price,hpp,stock,unit_label,active) "
               "VALUES('ATK-001','Barang Uji',?,'barang',10000,6000,100,'pcs',1)", (u["id"],))
    db.execute("INSERT INTO customers(name,type,active) VALUES('Pemdes Uji','pemdes',1)")
    db.commit()
    return db, db.scalar("SELECT id FROM products WHERE code='ATK-001'")

def harus_gagal(db, payload, label):
    try:
        sales.create_sale(db, {}, payload, {"id": 1})
        check(False, label, "transaksi malah diterima")
    except Exception:
        check(True, label)

# ── 1. Validasi keranjang ────────────────────────────────────────────────
db, pid = fresh()
harus_gagal(db, {"items": [{"product_id": pid, "qty": -5}], "payment": "tunai"}, "qty negatif ditolak")
harus_gagal(db, {"items": [{"product_id": pid, "qty": 0}], "payment": "tunai"}, "qty nol ditolak")
harus_gagal(db, {"items": [{"product_id": pid, "qty": "abc"}], "payment": "tunai"}, "qty bukan angka ditolak")
harus_gagal(db, {"items": [{"product_id": pid, "qty": 1e9}], "payment": "tunai"}, "qty di luar batas ditolak")
harus_gagal(db, {"items": [{"product_id": pid, "qty": 1, "price": 999999}], "payment": "tunai"}, "harga di atas katalog ditolak")
harus_gagal(db, {"items": [{"product_id": pid, "qty": 1, "discount": -500}], "payment": "tunai"}, "diskon negatif ditolak")
harus_gagal(db, {"items": [{"product_id": pid, "qty": 1}], "payment": "tunai", "date": "2099-01-01"}, "tanggal masa depan ditolak")
harus_gagal(db, {"items": [{"product_id": pid, "qty": 1}], "payment": "tunai", "date": "2019-05-05"}, "tanggal terlalu lampau ditolak")
harus_gagal(db, {"items": [{"product_id": pid, "qty": 1}], "payment": "tunai", "date": "11-12-2026"}, "format tanggal salah ditolak")
db.close()

# ── 2. HPP tidak dapat dimanipulasi ─────────────────────────────────────
db, pid = fresh()
sales.create_sale(db, {}, {"items": [{"product_id": pid, "qty": 1, "hpp": 0}], "payment": "tunai"}, {"id": 1})
row = db.one("SELECT hpp FROM sale_items ORDER BY id DESC LIMIT 1")
check(row["hpp"] == 6000, "HPP diambil dari katalog, bukan dari klien", row["hpp"])
db.close()

# ── 3. Alur normal tidak rusak ──────────────────────────────────────────
db, pid = fresh()
r = sales.create_sale(db, {}, {"items": [{"product_id": pid, "qty": 2}], "payment": "tunai", "paid": 50000}, {"id": 1})
check(r["total"] == 20000 and r["change"] == 30000, "penjualan tunai + kembalian benar", r)
r = sales.create_sale(db, {}, {"items": [{"product_id": pid, "qty": 1, "price": 8000}], "payment": "tunai"}, {"id": 1})
check(r["total"] == 8000, "harga turun (negosiasi) tetap diizinkan", r["total"])
cust = db.one("SELECT id FROM customers LIMIT 1")
r = sales.create_sale(db, {}, {"items": [{"product_id": pid, "qty": 1}], "payment": "bon", "customer_id": cust["id"]}, {"id": 1})
check(r["status"] == "BON", "penjualan BON tetap berjalan", r["status"])
stok = db.scalar("SELECT stock FROM products WHERE id=?", (pid,))
check(stok == 96, "stok berkurang tepat (100-4)", stok)
db.close()

# ── 4. Kas tidak boleh minus ────────────────────────────────────────────
db, pid = fresh()
db.execute("INSERT INTO journals(id,date,number,description,source,locked,created_at) VALUES(1,'2026-01-01','JU/2026/0001','modal','manual',1,'2026-01-01')")
db.execute("INSERT INTO journal_lines(journal_id,account_code,debit,credit) VALUES(1,'1-100',50000,0),(1,'3-100',0,50000)")
db.commit()
try:
    cash.create_expense(db, {"amount": 9000000, "account_code": "6-110", "method": "tunai"}, {"id": 1})
    check(False, "pengeluaran melebihi kas ditolak")
except Exception:
    check(True, "pengeluaran melebihi kas ditolak")
try:
    cash.create_expense(db, {"amount": 10000, "account_code": "6-110", "method": "tunai"}, {"id": 1})
    check(True, "pengeluaran wajar diterima")
except Exception as e:
    check(False, "pengeluaran wajar diterima", e)
try:
    cash.create_deposit(db, {"amount": 500000, "direction": "OUT", "method": "tunai"}, {"id": 1})
    check(False, "tarik deposit melebihi saldo ditolak")
except Exception:
    check(True, "tarik deposit melebihi saldo ditolak")
db.close()

# ── 5. Transaksi atomik ─────────────────────────────────────────────────
db, pid = fresh()
before = db.scalar("SELECT stock FROM products WHERE id=?", (pid,))
try:
    with db.tx():
        db.execute("UPDATE products SET stock=0 WHERE id=?", (pid,))
        raise RuntimeError("gagal di tengah transaksi")
except RuntimeError:
    pass
after = db.scalar("SELECT stock FROM products WHERE id=?", (pid,))
check(before == after, "rollback transaksi mengembalikan data", f"{before}->{after}")
# transaksi bertingkat (savepoint)
try:
    with db.tx():
        db.execute("UPDATE products SET stock=50 WHERE id=?", (pid,))
        with db.tx():
            db.execute("UPDATE products SET stock=10 WHERE id=?", (pid,))
        raise RuntimeError("batal")
except RuntimeError:
    pass
after2 = db.scalar("SELECT stock FROM products WHERE id=?", (pid,))
check(after2 == before, "savepoint bertingkat ikut rollback", f"{before}->{after2}")
db.close()

# ── 6. Indeks unik melindungi data ganda ────────────────────────────────
db, pid = fresh()
schema.create_extra_indexes(db)
nama_idx = [r["name"] for r in db.query("SELECT name FROM sqlite_master WHERE type='index' AND name LIKE 'ux_%'")]
check(len(nama_idx) >= 6, "indeks unik terpasang", len(nama_idx))
db.execute("INSERT INTO employees(name,position,base_salary,active) VALUES('U','K',1000,1)")
db.execute("INSERT INTO payrolls(number,employee_id,employee_name,period,total) VALUES('GJI/2026/9001',1,'U','2026-12',1000)")
try:
    db.execute("INSERT INTO payrolls(number,employee_id,employee_name,period,total) VALUES('GJI/2026/9002',1,'U','2026-12',1000)")
    check(False, "slip gaji ganda ditolak database")
except Exception:
    check(True, "slip gaji ganda ditolak database")
try:
    db.execute("INSERT INTO taxes(year,pph_amount) VALUES(2026,1)")
    db.execute("INSERT INTO taxes(year,pph_amount) VALUES(2026,2)")
    check(False, "baris pajak ganda ditolak database")
except Exception:
    check(True, "baris pajak ganda ditolak database")
db.close()

# ── 7. Penomoran atomik saat konkuren ───────────────────────────────────
p = os.path.join(tempfile.mkdtemp(), "n.db")
s0 = Database(p); schema.create_schema(s0); schema.seed_master(s0); s0.commit(); s0.close()
nomor, lock = [], threading.Lock()
def ambil(i):
    d = Database(p)
    try:
        n = ledger.next_number(d, "TRX", "2026-12-11")
        with lock: nomor.append(n)
    finally:
        d.close()
ts = [threading.Thread(target=ambil, args=(i,)) for i in range(10)]
for t in ts: t.start()
for t in ts: t.join()
check(len(set(nomor)) == 10, "10 nomor transaksi unik (tanpa tabrakan)", f"{len(set(nomor))}/10")

# ── 8. Tidak ada oversell saat 8 penjualan bersamaan ────────────────────
p2 = os.path.join(tempfile.mkdtemp(), "r.db")
s1 = Database(p2); schema.create_schema(s1); schema.seed_master(s1)
u = s1.one("SELECT id FROM units WHERE code='ATK'")
s1.execute("INSERT INTO products(code,name,unit_id,type,price,hpp,stock,unit_label,active) "
           "VALUES('ATK-001','Terbatas',?,'barang',5000,3000,3,'pcs',1)", (u["id"],))
pid2 = s1.scalar("SELECT id FROM products WHERE id=1")
s1.commit(); s1.close()
hasil, lock2, barrier = [], threading.Lock(), threading.Barrier(8)
def jual(tag):
    d = Database(p2)
    try:
        barrier.wait(timeout=10)
        sales.create_sale(d, {}, {"items": [{"product_id": pid2, "qty": 1}], "payment": "tunai"}, {"id": 1})
        with lock2: hasil.append("ok")
    except Exception:
        with lock2: hasil.append("tolak")
    finally:
        d.close()
ts = [threading.Thread(target=jual, args=(i,)) for i in range(8)]
for t in ts: t.start()
for t in ts: t.join()
d = Database(p2)
stok = d.scalar("SELECT stock FROM products WHERE id=?", (pid2,))
terjual = d.scalar("SELECT COALESCE(SUM(qty),0) FROM sale_items WHERE product_id=?", (pid2,))
sukses = hasil.count("ok")
check(stok == 0 and terjual == 3 and sukses == 3,
      "8 pembeli bersamaan, stok 3: tidak oversell", f"sukses={sukses} terjual={terjual} stok={stok}")
nama = [r["number"] for r in d.query("SELECT number FROM sales")]
check(len(set(nama)) == len(nama), "semua nomor transaksi unik", nama)

# ── 9. Keamanan unggahan berkas ─────────────────────────────────────────
api = API()
def tolak(label, data_url):
    try:
        api.upload_asset({"kind": "stempel", "data": data_url}, {"id": 1})
        check(False, label, "berkas berbahaya diterima")
    except (ApiError, Exception):
        check(True, label)

svg = b'<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>'
html = b'<html><script>alert(1)</script></html>'
tolak("SVG berisi script ditolak", "data:image/svg+xml;base64," + base64.b64encode(svg).decode())
tolak("HTML mengaku PNG ditolak", "data:image/png;base64," + base64.b64encode(html).decode())
tolak("berkas bukan gambar ditolak", "data:text/plain;base64," + base64.b64encode(b"halo").decode())

print("TOTAL|%d|%d" % (ok, fail))
sys.exit(0 if fail == 0 else 1)
`;

const file = path.join(os.tmpdir(), 'bumdes_hardening.py');
fs.writeFileSync(file, script);
try {
  const out = execFileSync(PY, [file], { cwd: APP, encoding: 'utf8', timeout: 180000 });
  for (const line of out.split('\n')) {
    if (line.startsWith('OK|')) console.log('✅', line.slice(3));
    else if (line.startsWith('GAGAL|')) console.log('❌', line.split('|')[1], '→', line.split('|')[2] || '');
    else if (line.startsWith('TOTAL|')) {
      const [, o, f] = line.split('|');
      console.log(`\nHASIL: ${o} ✅ / ${f} ❌`);
      process.exit(f === '0' ? 0 : 1);
    }
  }
} catch (e) {
  const out = (e.stdout || '') + (e.stderr || '');
  for (const line of out.split('\n')) {
    if (line.startsWith('OK|')) console.log('✅', line.slice(3));
    else if (line.startsWith('GAGAL|')) console.log('❌', line.split('|')[1], '→', line.split('|')[2] || '');
  }
  console.error('\nUji gagal dijalankan:\n' + out.slice(-800));
  process.exit(1);
} finally {
  try { fs.unlinkSync(file); } catch (_) {}
}
