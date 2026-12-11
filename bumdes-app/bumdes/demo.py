"""Data contoh (demo) untuk pengujian & pelatihan. Hanya sekali saat DB baru."""
from __future__ import annotations

import random

from . import ledger
from .catalog import calc_banner, calc_pln, create_product
from .money import to_int
from .payroll import create_employee, create_payroll, pay_payroll
from .timeutil import TZ, add_months, now, now_str

PRODUCTS = [
    # (unit, category, nama, hpp, harga, stok, satuan)
    ("ATK", "Buku & Agenda", "Buku Tulis 38 Lembar", 3500, 5000, 120, "pcs"),
    ("ATK", "Buku & Agenda", "Buku Agenda Folio", 18000, 25000, 15, "pcs"),
    ("ATK", "Alat Tulis", "Pulpen Standard ATK-01", 1800, 3000, 200, "pcs"),
    ("ATK", "Alat Tulis", "Pensil 2B Faber Castell", 2500, 4000, 150, "pcs"),
    ("ATK", "Alat Tulis", "Spidol Whiteboard Snowman", 6000, 9000, 4, "pcs"),
    ("ATK", "Kertas & Map", "Kertas HVS A4 70gr (Rim)", 42000, 52000, 40, "rim"),
    ("ATK", "Kertas & Map", "Map Plastik Folio", 2500, 4000, 90, "pcs"),
    ("ATK", "Kertas & Map", "Stapler Kenko", 12000, 17500, 10, "pcs"),
    ("ATK", "Kertas & Map", "Isi Staples Kenko", 1500, 2500, 3, "pack"),
    ("ATK", "Perlengkapan Sekolah", "Penghapus Joyko", 1000, 2000, 100, "pcs"),
    ("ATK", "Perlengkapan Sekolah", "Lem Fox 55gr", 4000, 6500, 25, "pcs"),
    ("ATK", "Perlengkapan Sekolah", "Penggaris 30cm", 1500, 2500, 1, "pcs"),
    ("FOTOCPY", "Fotocopy", "Fotocopy A4 per Lembar", 100, 300, 0, "lembar"),
    ("FOTOCPY", "Fotocopy", "Fotocopy F4 per Lembar", 100, 350, 0, "lembar"),
    ("FOTOCPY", "Fotocopy", "Fotocopy Bolak-Balik", 150, 400, 0, "lembar"),
    ("FOTOCPY", "Print & Cetak", "Print Hitam Putih A4", 150, 500, 0, "lembar"),
    ("FOTOCPY", "Print & Cetak", "Print Warna A4", 800, 2500, 0, "lembar"),
    ("FOTOCPY", "Scan", "Scan Dokumen", 0, 2000, 0, "lembar"),
    ("FOTOCPY", "Jasa Ketik", "Jasa Ketik per Halaman", 0, 3000, 0, "halaman"),
    ("LAMINATING", "Laminating", "Laminating KTP/ID Card", 800, 3000, 0, "pcs"),
    ("LAMINATING", "Laminating", "Laminating F4", 1500, 5000, 0, "lembar"),
    ("LAMINATING", "Jilid & Bendel", "Jilid Soft Cover F4", 3000, 8000, 0, "buku"),
    ("LAMINATING", "Jilid & Bendel", "Jilid Hard Cover", 12000, 25000, 0, "buku"),
    ("LAMINATING", "Penjilidan", "Penjilidan Spiral F4", 3500, 7500, 0, "buku"),
    ("BANNER", "Cetak Banner", "Cetak Banner Flexi 280gr", 20000, 35000, 0, "m2"),
    ("BANNER", "Jasa Desain", "Jasa Desain Grafis", 0, 25000, 0, "desain"),
    ("BANNER", "Stiker & Undangan", "Stiker Vinyl A3+", 30000, 50000, 0, "pcs"),
    ("BANNER", "Stiker & Undangan", "Cetak Undangan (100 lembar)", 80000, 120000, 0, "set"),
]

BANNER_SPECS = [
    {"label": "Cetak Banner 200x100 cm tanpa desain", "length": 200, "width": 100, "design": False, "mata": 0},
    {"label": "Banner 300x100 + desain + mata ayam", "length": 300, "width": 100, "design": True, "mata": 8},
    {"label": "Banner HUT RI 400x80 + desain", "length": 400, "width": 80, "design": True, "mata": 10},
    {"label": "Banner 100x50 + mata ayam", "length": 100, "width": 50, "design": False, "mata": 4},
]

GENERIC_ITEMS = [
    ("FOTOCPY", "Fotocopy A4 per Lembar", 1, 300, 100),
    ("FOTOCPY", "Fotocopy F4 per Lembar", 1, 350, 100),
    ("FOTOCPY", "Print Hitam Putih A4", 1, 500, 150),
    ("FOTOCPY", "Print Warna A4", 1, 2500, 800),
    ("LAMINATING", "Laminating KTP/ID Card", 1, 3000, 800),
    ("LAMINATING", "Jilid Soft Cover F4", 1, 8000, 3000),
]


def seed_demo(db, settings: dict):
    if db.scalar("SELECT 1 FROM app_state WHERE key='demo_seeded'"):
        return False
    rng = random.Random(42)
    n = now()
    with db.tx():
        # ---- Modal awal & saldo awal ----
        # Nilai ini harus menutup seluruh transaksi demo selama ~6 bulan agar
        # tidak ada akun aset yang bersaldo negatif (mustahil secara akuntansi).
        #   · Persediaan : menutup HPP barang yang terjual + stok tersisa
        #   · QRIS       : menutup setoran deposit PPOB bulanan + refund/pengeluaran
        #   · Tunai      : menutup pengeluaran operasional & pembelian
        ledger.post_journal(db, f"{n.year}-01-01 08:00:00", "Setoran modal awal Pemerintah Desa", [
            (ledger.KAS_TUNAI, 8_000_000, 0),
            (ledger.KAS_QRIS, 18_000_000, 0),
            (ledger.DEPOSIT_PPOB, 5_000_000, 0),
            (ledger.PERSEDIAAN, 7_500_000, 0),
            (ledger.MODAL_DESA, 0, 38_500_000),
        ], source="opening", locked=True)

        # ---- Produk ----
        products = {}
        for unit_code, cat_name, name, hpp, price, stock, label in PRODUCTS:
            unit = db.one("SELECT * FROM units WHERE code=?", (unit_code,))
            cat = db.one("SELECT * FROM categories WHERE unit_id=? AND name=?", (unit["id"], cat_name))
            ptype = "barang" if unit_code == "ATK" else "jasa"
            p = create_product(db, {
                "name": name, "unit_id": unit["id"], "category_id": cat["id"] if cat else None,
                "type": ptype, "hpp": hpp, "price": price, "stock": stock,
                "min_stock": 2 if ptype == "barang" else 0, "unit_label": label,
            })
            products[name] = p

        atk_items = [(name, p) for name, p in products.items()
                     if db.one("SELECT code FROM products WHERE id=?", (p["id"],))["code"]]

        # ---- Transaksi historis 6 bulan ----
        total_days = 165
        for back in range(total_days, -1, -1):
            from datetime import timedelta
            day = n - timedelta(days=back)
            if day.weekday() == 6:
                continue
            date_str = day.strftime("%Y-%m-%d")
            visits = rng.randint(1, 4)
            for v in range(visits):
                hour = rng.choice([8, 9, 10, 11, 12, 13, 14])
                minute = rng.randint(0, 59)
                if rng.random() < 0.08:
                    hour = rng.choice([16, 17, 18])
                ts = f"{date_str} {hour:02d}:{minute:02d}:00"
                mode = rng.choices(
                    ["atk", "jasa", "banner", "pln", "pulsa"], weights=[28, 38, 8, 18, 8])[0]
                payment = rng.choices(["tunai", "qris", "bon"], weights=[58, 30, 12])[0]
                customer_id = None
                if payment == "bon":
                    pemdes = db.one("SELECT id FROM customers WHERE type='pemdes'")
                    school = db.one("SELECT id FROM customers WHERE type='sekolah'")
                    customer_id = (pemdes or school)["id"] if pemdes else None
                try:
                    if mode == "atk":
                        chosen = rng.sample([p for p in atk_items if p[1]["stock"] and p[1]["stock"] > 3], k=min(3, len(atk_items)))
                        items = [{"product_id": p["id"], "qty": rng.randint(1, 4)} for _, p in chosen]
                    elif mode == "jasa":
                        chosen = rng.sample(GENERIC_ITEMS, k=min(2, len(GENERIC_ITEMS)))
                        items = []
                        for unit_code, name, _, _, _ in chosen:
                            items.append({
                                "name": name, "kind": "catalog",
                                "unit_id": db.one("SELECT id FROM units WHERE code=?", (unit_code,))["id"],
                                "price": products[name]["price"], "hpp": products[name]["hpp"],
                                "type": "jasa", "qty": rng.randint(2, 20), "unit_label": "lembar",
                            })
                    elif mode == "banner":
                        spec = rng.choice(BANNER_SPECS)
                        calc = calc_banner(db, settings, spec["length"], spec["width"], "cm",
                                           spec["design"], spec["mata"])
                        items = [{
                            "kind": "banner",
                            "meta": {"length": spec["length"], "width": spec["width"], "unit": "cm",
                                     "design": spec["design"], "mata_ayam": spec["mata"],
                                     "hpp": rng.randint(3000, 9000)},
                        }]
                    elif mode == "pln":
                        cust = rng.choice(db.query("SELECT * FROM pln_customers"))
                        tagihan = rng.choice([18000, 22000, 27000, 30023, 30685, 45000, 52000, 88000, 120000, 250000])
                        items = [{
                            "kind": "pln",
                            "meta": {"idpel": cust["idpel"], "name": cust["name"],
                                     "tarif": cust["tarif"], "daya": cust["daya"],
                                     "tagihan": tagihan, "denda": 0, "admin": 1900,
                                     "layanan": 2500},
                        }]
                    else:
                        nominal = rng.choice([5000, 10000, 25000, 50000, 100000])
                        provider = rng.choice(["Telkomsel", "Indosat", "XL", "Tri"])
                        margin = rng.choice([1500, 2000, 2500])
                        items = [{
                            "kind": "pulsa",
                            "meta": {"name": f"Pulsa {provider} {nominal:,}".replace(",", "."),
                                     "provider": provider, "nominal": nominal,
                                     "hpp": nominal, "margin": margin},
                        }]
                    from .sales import create_sale
                    create_sale(db, settings, {
                        "items": items, "payment": payment, "paid": 0,
                        "customer_id": customer_id, "date": ts,
                    }, {"id": 1, "name": "Administrator BUMDes"})
                except Exception:
                    continue

        # ---- Setoran deposit PPOB tiap awal bulan ----
        for m in range(5, -1, -1):
            y, mm = add_months(n.year, n.month, -m)
            from .cash import create_deposit
            create_deposit(db, {"amount": 2_500_000, "method": "qris",
                                "date": f"{y}-{mm:02d}-02 09:00:00", "note": "Isi saldo deposit"})

        # ---- Pengeluaran operasional ----
        from .cash import create_expense
        expenses = [
            (150_000, "6-110", "Pembayaran listrik & air kantor", "tunai"),
            (85_000, "6-160", "Pembelian ATK perlengkapan kantor", "tunai"),
            (120_000, "6-120", "Kertas & tinta printer", "tunai"),
            (200_000, "6-190", "Servis mesin fotocopy", "tunai"),
            (75_000, "6-180", "Cetak brosur promosi", "qris"),
        ]
        for i, (amount, acc, desc, method) in enumerate(expenses):
            y, mm = add_months(n.year, n.month, -(i % 4))
            create_expense(db, {
                "amount": amount, "account_code": acc, "description": desc,
                "method": method, "date": f"{y}-{mm:02d}-{10 + i:02d} 10:00:00",
            })

        # ---- Karyawan & slip gaji ----
        employees = [
            ("Siti Aminah, S.E.", "Bendahara", 500000, 100000, 0),
            ("Rina Wulandari", "Sekretaris", 500000, 75000, 0),
            ("Budi Santoso", "Kasir", 500000, 50000, 25000),
        ]
        for name, pos, base, tunj, pot in employees:
            create_employee(db, {"name": name, "position": pos, "base_salary": base,
                                 "tunjangan": tunj, "potongan": pot})
        prev_y, prev_m = add_months(n.year, n.month, -1)
        for emp in db.query("SELECT * FROM employees"):
            try:
                slip = create_payroll(db, {"employee_id": emp["id"], "period": f"{prev_y}-{prev_m:02d}",
                                           "date": f"{prev_y}-{prev_m:02d}-28 14:00:00"})
                pay_payroll(db, slip["id"], "tunai", f"{prev_y}-{prev_m:02d}-28 15:00:00")
            except ValueError:
                pass

        # ---- Restok beberapa barang ----
        from .cash import create_restock
        spidol = db.one("SELECT * FROM products WHERE name LIKE 'Spidol%'")
        staples = db.one("SELECT * FROM products WHERE name LIKE 'Isi Staples%'")
        penggaris = db.one("SELECT * FROM products WHERE name LIKE 'Penggaris%'")
        if spidol and staples:
            create_restock(db, {
                "supplier": "Toko Grosir Sinar Jaya", "method": "tunai",
                "items": [{"product_id": spidol["id"], "qty": 24, "cost": 6000},
                          {"product_id": staples["id"], "qty": 20, "cost": 1500},
                          {"product_id": penggaris["id"], "qty": 30, "cost": 1500}],
                "date": f"{n.year}-{n.month:02d}-05 09:30:00",
            })

        # ---- Piutang Pemdes & invoice contoh ----
        from .invoice import build_invoice_from_receivables, save_invoice
        pemdes = db.one("SELECT * FROM customers WHERE type='pemdes'")
        if pemdes:
            start = f"{n.year:04d}-{n.month:02d}-01"
            draft = build_invoice_from_receivables(db, pemdes["id"], start, f"{n.year:04d}-{n.month:02d}-25")
            items = draft["items"] or []
            if not items:
                # fallback: buat item manual dari transaksi bon terakhir
                last = db.one("SELECT * FROM sales WHERE payment='bon' ORDER BY id DESC LIMIT 1")
                if last:
                    items = [{"code": last["number"], "name": "Belanja ATK Desa Plipir",
                              "qty": 1, "unit_label": "tagihan", "price": to_int(last["total"])}]
            if items:
                save_invoice(db, {
                    "customer_id": pemdes["id"], "recipient": "Pemerintah Desa Plipir",
                    "up": pemdes["up"] or "Sekretariat Desa", "address": pemdes["address"],
                    "date": start, "due_date": f"{n.year:04d}-{n.month:02d}-25",
                    "items": items, "title": "INVOICE",
                    "notes": settings.get("invoice_notes"),
                    "terms": settings.get("invoice_terms"),
                    "signed_by": settings.get("nama_bendahara"),
                }, {"id": 1})

        db.execute("INSERT INTO app_state(key,value) VALUES('demo_seeded','1')")
        db.execute("INSERT INTO app_state(key,value) VALUES('seeded_at',?)", (now_str(),))
    return True
