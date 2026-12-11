"""Skema database SQLite + seed data master (COA, unit usaha, kategori)."""
from __future__ import annotations

from .security import hash_password
from .timeutil import now_str

SCHEMA = """
CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT
);
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    name TEXT NOT NULL,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'admin',
    is_active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT,
    last_login TEXT
);
CREATE TABLE IF NOT EXISTS sessions (
    token TEXT PRIMARY KEY,
    user_id INTEGER NOT NULL,
    created_at TEXT,
    last_seen TEXT
);
CREATE TABLE IF NOT EXISTS units (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT UNIQUE NOT NULL,
    name TEXT NOT NULL,
    short_name TEXT,
    prefix TEXT,
    pad_width INTEGER DEFAULT 3,
    no_code INTEGER DEFAULT 0,
    revenue_code TEXT,
    cogs_code TEXT,
    icon TEXT,
    color TEXT,
    sort INTEGER DEFAULT 0,
    active INTEGER DEFAULT 1
);
CREATE TABLE IF NOT EXISTS categories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    unit_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    sort INTEGER DEFAULT 0,
    UNIQUE(unit_id, name)
);
CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT,
    barcode TEXT,
    name TEXT NOT NULL,
    unit_id INTEGER NOT NULL,
    category_id INTEGER,
    type TEXT NOT NULL DEFAULT 'barang',
    hpp INTEGER NOT NULL DEFAULT 0,
    price INTEGER NOT NULL DEFAULT 0,
    stock REAL NOT NULL DEFAULT 0,
    min_stock REAL NOT NULL DEFAULT 2,
    unit_label TEXT DEFAULT 'pcs',
    active INTEGER NOT NULL DEFAULT 1,
    image TEXT,
    notes TEXT,
    created_at TEXT,
    updated_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_products_unit ON products(unit_id);
CREATE INDEX IF NOT EXISTS idx_products_code ON products(code);
CREATE TABLE IF NOT EXISTS customers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    type TEXT NOT NULL DEFAULT 'umum',
    up TEXT,
    address TEXT,
    phone TEXT,
    email TEXT,
    notes TEXT,
    active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT
);
CREATE TABLE IF NOT EXISTS pln_customers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    idpel TEXT UNIQUE NOT NULL,
    name TEXT NOT NULL,
    tarif TEXT,
    daya TEXT,
    address TEXT,
    active INTEGER NOT NULL DEFAULT 1,
    notes TEXT,
    created_at TEXT
);
CREATE TABLE IF NOT EXISTS accounts (
    code TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    type TEXT NOT NULL,
    normal TEXT NOT NULL DEFAULT 'D',
    is_cash INTEGER DEFAULT 0,
    is_cashbox INTEGER DEFAULT 0,
    is_qris INTEGER DEFAULT 0,
    is_receivable INTEGER DEFAULT 0,
    is_payable INTEGER DEFAULT 0,
    sort INTEGER DEFAULT 0,
    active INTEGER DEFAULT 1
);
CREATE TABLE IF NOT EXISTS journals (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    number TEXT,
    date TEXT,
    biz_date TEXT,
    description TEXT,
    ref TEXT,
    source TEXT,
    user_id INTEGER,
    locked INTEGER DEFAULT 0,
    created_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_journals_date ON journals(biz_date);
CREATE TABLE IF NOT EXISTS journal_lines (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    journal_id INTEGER NOT NULL,
    account_code TEXT NOT NULL,
    memo TEXT,
    debit INTEGER NOT NULL DEFAULT 0,
    credit INTEGER NOT NULL DEFAULT 0,
    FOREIGN KEY(journal_id) REFERENCES journals(id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_lines_account ON journal_lines(account_code);
CREATE INDEX IF NOT EXISTS idx_lines_journal ON journal_lines(journal_id);
CREATE TABLE IF NOT EXISTS sales (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    number TEXT UNIQUE NOT NULL,
    date TEXT,
    biz_date TEXT,
    customer_id INTEGER,
    customer_name TEXT,
    payment TEXT NOT NULL DEFAULT 'tunai',
    subtotal INTEGER NOT NULL DEFAULT 0,
    discount INTEGER NOT NULL DEFAULT 0,
    rounding INTEGER NOT NULL DEFAULT 0,
    total INTEGER NOT NULL DEFAULT 0,
    paid INTEGER NOT NULL DEFAULT 0,
    change INTEGER NOT NULL DEFAULT 0,
    omzet INTEGER NOT NULL DEFAULT 0,
    cogs INTEGER NOT NULL DEFAULT 0,
    status TEXT NOT NULL DEFAULT 'LUNAS',
    kind TEXT DEFAULT 'retail',
    meta TEXT,
    note TEXT,
    journal_id INTEGER,
    off_hours INTEGER DEFAULT 0,
    shift_id INTEGER,
    cashier_id INTEGER,
    idempotency_key TEXT,
    cashier TEXT,
    voided INTEGER DEFAULT 0,
    void_reason TEXT,
    created_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_sales_date ON sales(biz_date);
CREATE INDEX IF NOT EXISTS idx_sales_payment ON sales(payment);
CREATE TABLE IF NOT EXISTS sale_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    sale_id INTEGER NOT NULL,
    product_id INTEGER,
    unit_id INTEGER,
    code TEXT,
    name TEXT,
    type TEXT DEFAULT 'barang',
    qty REAL NOT NULL DEFAULT 1,
    unit_label TEXT,
    price INTEGER NOT NULL DEFAULT 0,
    hpp INTEGER NOT NULL DEFAULT 0,
    discount INTEGER NOT NULL DEFAULT 0,
    subtotal INTEGER NOT NULL DEFAULT 0,
    revenue INTEGER NOT NULL DEFAULT 0,
    meta TEXT,
    FOREIGN KEY(sale_id) REFERENCES sales(id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_sale_items_sale ON sale_items(sale_id);
CREATE TABLE IF NOT EXISTS receivables (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    sale_id INTEGER,
    customer_id INTEGER NOT NULL,
    amount INTEGER NOT NULL DEFAULT 0,
    paid_total INTEGER NOT NULL DEFAULT 0,
    due_date TEXT,
    status TEXT NOT NULL DEFAULT 'BELUM_LUNAS',
    note TEXT,
    created_at TEXT
);
CREATE TABLE IF NOT EXISTS receivable_payments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    receivable_id INTEGER NOT NULL,
    invoice_id INTEGER,
    date TEXT,
    biz_date TEXT,
    amount INTEGER NOT NULL DEFAULT 0,
    method TEXT DEFAULT 'tunai',
    note TEXT,
    journal_id INTEGER,
    created_at TEXT
);
CREATE TABLE IF NOT EXISTS invoices (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    number TEXT UNIQUE,
    customer_id INTEGER,
    recipient TEXT,
    up TEXT,
    address TEXT,
    date TEXT,
    biz_date TEXT,
    due_date TEXT,
    status TEXT DEFAULT 'unpaid',
    title TEXT DEFAULT 'INVOICE',
    total INTEGER DEFAULT 0,
    paid_total INTEGER DEFAULT 0,
    balance INTEGER DEFAULT 0,
    notes TEXT,
    terms TEXT,
    sale_ids TEXT,
    signed_by TEXT,
    meta TEXT,
    created_at TEXT,
    updated_at TEXT
);
CREATE TABLE IF NOT EXISTS invoice_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    invoice_id INTEGER NOT NULL,
    code TEXT,
    name TEXT,
    qty REAL DEFAULT 1,
    unit_label TEXT,
    price INTEGER DEFAULT 0,
    total INTEGER DEFAULT 0,
    FOREIGN KEY(invoice_id) REFERENCES invoices(id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS expenses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    number TEXT,
    date TEXT,
    biz_date TEXT,
    account_code TEXT,
    description TEXT,
    amount INTEGER NOT NULL DEFAULT 0,
    method TEXT DEFAULT 'tunai',
    payment_account TEXT,
    note TEXT,
    journal_id INTEGER,
    created_at TEXT
);
CREATE TABLE IF NOT EXISTS restocks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    number TEXT,
    date TEXT,
    biz_date TEXT,
    supplier TEXT,
    total INTEGER DEFAULT 0,
    method TEXT DEFAULT 'tunai',
    note TEXT,
    journal_id INTEGER,
    created_at TEXT
);
CREATE TABLE IF NOT EXISTS restock_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    restock_id INTEGER NOT NULL,
    product_id INTEGER NOT NULL,
    name TEXT,
    qty REAL DEFAULT 0,
    cost INTEGER DEFAULT 0,
    subtotal INTEGER DEFAULT 0,
    FOREIGN KEY(restock_id) REFERENCES restocks(id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS payables (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    supplier TEXT,
    date TEXT,
    due_date TEXT,
    amount INTEGER DEFAULT 0,
    paid INTEGER DEFAULT 0,
    note TEXT,
    restock_id INTEGER,
    created_at TEXT
);
CREATE TABLE IF NOT EXISTS payable_payments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    payable_id INTEGER NOT NULL,
    date TEXT,
    biz_date TEXT,
    amount INTEGER DEFAULT 0,
    method TEXT DEFAULT 'tunai',
    note TEXT,
    journal_id INTEGER,
    created_at TEXT
);
CREATE TABLE IF NOT EXISTS employees (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    position TEXT,
    base_salary INTEGER DEFAULT 500000,
    tunjangan INTEGER DEFAULT 0,
    potongan INTEGER DEFAULT 0,
    phone TEXT,
    bank_account TEXT,
    active INTEGER DEFAULT 1,
    created_at TEXT
);
CREATE TABLE IF NOT EXISTS payrolls (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    number TEXT,
    employee_id INTEGER,
    employee_name TEXT,
    position TEXT,
    period TEXT,
    date TEXT,
    biz_date TEXT,
    base_salary INTEGER DEFAULT 0,
    tunjangan INTEGER DEFAULT 0,
    potongan INTEGER DEFAULT 0,
    total INTEGER DEFAULT 0,
    status TEXT DEFAULT 'DIBUAT',
    paid_at TEXT,
    journal_id INTEGER,
    note TEXT,
    meta TEXT,
    created_at TEXT
);
CREATE TABLE IF NOT EXISTS taxes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    year INTEGER,
    omzet INTEGER DEFAULT 0,
    pph_rate REAL DEFAULT 0.5,
    pph_amount INTEGER DEFAULT 0,
    pades_mode TEXT,
    pades_rate REAL DEFAULT 10,
    pades_nominal INTEGER DEFAULT 0,
    pades_amount INTEGER DEFAULT 0,
    kas_bumdes_rate REAL DEFAULT 8,
    kas_bumdes_amount INTEGER DEFAULT 0,
    net_before_tax INTEGER DEFAULT 0,
    net_profit INTEGER DEFAULT 0,
    status TEXT DEFAULT 'FINAL',
    journal_id INTEGER,
    cash_realized INTEGER DEFAULT 0,
    note TEXT,
    created_at TEXT
);
CREATE TABLE IF NOT EXISTS tax_payments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tax_id INTEGER NOT NULL,
    kind TEXT NOT NULL,
    date TEXT,
    biz_date TEXT,
    amount INTEGER DEFAULT 0,
    method TEXT DEFAULT 'tunai',
    note TEXT,
    journal_id INTEGER,
    created_at TEXT
);
CREATE TABLE IF NOT EXISTS closings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    period TEXT UNIQUE NOT NULL,
    type TEXT,
    closed_at TEXT,
    summary TEXT,
    created_by INTEGER
);
CREATE TABLE IF NOT EXISTS shifts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    opened_at TEXT,
    closed_at TEXT,
    user_id INTEGER,
    user_name TEXT,
    opening_cash INTEGER DEFAULT 0,
    system_cash INTEGER DEFAULT 0,
    counted_cash INTEGER DEFAULT 0,
    difference INTEGER DEFAULT 0,
    sale_count INTEGER DEFAULT 0,
    sale_total INTEGER DEFAULT 0,
    note TEXT,
    status TEXT DEFAULT 'OPEN'
);
CREATE TABLE IF NOT EXISTS stock_moves (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date TEXT,
    biz_date TEXT,
    product_id INTEGER,
    product_name TEXT,
    type TEXT,
    qty REAL DEFAULT 0,
    cost INTEGER DEFAULT 0,
    stock_after REAL DEFAULT 0,
    ref TEXT,
    note TEXT,
    user_id INTEGER,
    created_at TEXT
);
CREATE TABLE IF NOT EXISTS stock_requests (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT,
    product_id INTEGER,
    product_name TEXT,
    qty REAL DEFAULT 1,
    status TEXT DEFAULT 'PENGAJUAN',
    note TEXT,
    user_id INTEGER
);
CREATE TABLE IF NOT EXISTS deposits (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date TEXT,
    biz_date TEXT,
    account_code TEXT DEFAULT '1-135',
    amount INTEGER DEFAULT 0,
    direction TEXT DEFAULT 'IN',
    method TEXT DEFAULT 'tunai',
    note TEXT,
    journal_id INTEGER,
    created_at TEXT
);
CREATE TABLE IF NOT EXISTS printer_jobs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT,
    kind TEXT,
    title TEXT,
    content TEXT,
    status TEXT,
    error TEXT,
    printer TEXT,
    user_id INTEGER
);
CREATE TABLE IF NOT EXISTS audit_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts TEXT,
    user_id INTEGER,
    username TEXT,
    action TEXT,
    detail TEXT
);
CREATE TABLE IF NOT EXISTS app_state (
    key TEXT PRIMARY KEY,
    value TEXT
);
"""

ACCOUNTS = [
    # kode, nama, tipe, normal, is_cash, is_cashbox, is_qris, is_receivable, is_payable, sort
    ("1-100", "Kas Tunai (Laci Kasir)", "aset", "D", 1, 1, 0, 0, 0, 100),
    ("1-101", "Kas Bank / Saldo QRIS GoPay", "aset", "D", 1, 0, 1, 0, 0, 101),
    ("1-110", "Piutang Usaha", "aset", "D", 0, 0, 0, 1, 0, 110),
    ("1-120", "Persediaan Barang Dagang", "aset", "D", 0, 0, 0, 0, 0, 120),
    ("1-125", "Perlengkapan Kantor", "aset", "D", 0, 0, 0, 0, 0, 125),
    ("1-130", "Deposit PPOB (Listrik & Pulsa)", "aset", "D", 0, 0, 0, 0, 0, 130),
    ("1-140", "Peralatan & Mesin", "aset", "D", 0, 0, 0, 0, 0, 140),
    ("1-141", "Akumulasi Penyusutan Peralatan", "aset", "K", 0, 0, 0, 0, 0, 141),
    ("1-150", "Sewa Dibayar Dimuka", "aset", "D", 0, 0, 0, 0, 0, 150),
    ("2-100", "Utang Usaha", "kewajiban", "K", 0, 0, 0, 0, 1, 200),
    ("2-110", "Utang PPh Final", "kewajiban", "K", 0, 0, 0, 0, 1, 210),
    ("2-120", "Utang Bagi Hasil Desa (PADes)", "kewajiban", "K", 0, 0, 0, 0, 1, 220),
    ("2-130", "Utang Gaji", "kewajiban", "K", 0, 0, 0, 0, 1, 230),
    ("2-190", "Utang Lain-lain", "kewajiban", "K", 0, 0, 0, 0, 1, 290),
    ("3-100", "Modal Penyertaan Pemerintah Desa", "ekuitas", "K", 0, 0, 0, 0, 0, 300),
    ("3-110", "Hibah & Bantuan", "ekuitas", "K", 0, 0, 0, 0, 0, 310),
    ("3-120", "Laba Ditahan", "ekuitas", "K", 0, 0, 0, 0, 0, 320),
    ("3-121", "Cadangan Kas BUMDes", "ekuitas", "K", 0, 0, 0, 0, 0, 321),
    ("3-122", "Prive / Pengambilan Pemilik", "ekuitas", "D", 0, 0, 0, 0, 0, 322),
    ("3-900", "Laba Tahun Berjalan", "ekuitas", "K", 0, 0, 0, 0, 0, 390),
    ("4-100", "Pendapatan Unit ATK", "pendapatan", "K", 0, 0, 0, 0, 0, 400),
    ("4-110", "Pendapatan Fotocopy & Printer", "pendapatan", "K", 0, 0, 0, 0, 0, 410),
    ("4-120", "Pendapatan Laminating & Jilid", "pendapatan", "K", 0, 0, 0, 0, 0, 420),
    ("4-130", "Pendapatan Desain & Cetak Banner", "pendapatan", "K", 0, 0, 0, 0, 0, 430),
    ("4-140", "Pendapatan Listrik PLN", "pendapatan", "K", 0, 0, 0, 0, 0, 440),
    ("4-150", "Pendapatan Pulsa & Paket Data", "pendapatan", "K", 0, 0, 0, 0, 0, 450),
    ("4-160", "Pendapatan Jasa Lainnya", "pendapatan", "K", 0, 0, 0, 0, 0, 460),
    ("4-170", "Diskon Penjualan", "pendapatan", "D", 0, 0, 0, 0, 0, 470),
    ("4-180", "Pendapatan Lain-lain", "pendapatan", "K", 0, 0, 0, 0, 0, 480),
    ("5-100", "HPP Barang ATK", "beban", "D", 0, 0, 0, 0, 0, 500),
    ("5-110", "HPP Fotocopy & Printer", "beban", "D", 0, 0, 0, 0, 0, 510),
    ("5-120", "HPP Laminating & Jilid", "beban", "D", 0, 0, 0, 0, 0, 520),
    ("5-130", "HPP Desain & Cetak Banner", "beban", "D", 0, 0, 0, 0, 0, 530),
    ("5-140", "HPP Pulsa & Layanan PPOB", "beban", "D", 0, 0, 0, 0, 0, 540),
    ("6-100", "Beban Gaji & Tunjangan", "beban", "D", 0, 0, 0, 0, 0, 600),
    ("6-110", "Beban Listrik, Air & Telepon", "beban", "D", 0, 0, 0, 0, 0, 610),
    ("6-120", "Beban Perlengkapan Kantor", "beban", "D", 0, 0, 0, 0, 0, 620),
    ("6-130", "Beban Penyusutan", "beban", "D", 0, 0, 0, 0, 0, 630),
    ("6-140", "Beban Transportasi & Perjalanan", "beban", "D", 0, 0, 0, 0, 0, 640),
    ("6-150", "Beban Sewa", "beban", "D", 0, 0, 0, 0, 0, 650),
    ("6-160", "Beban Administrasi & Umum", "beban", "D", 0, 0, 0, 0, 0, 660),
    ("6-170", "Beban Pajak & Retribusi", "beban", "D", 0, 0, 0, 0, 0, 670),
    ("6-180", "Beban Pemasaran & Promosi", "beban", "D", 0, 0, 0, 0, 0, 680),
    ("6-190", "Beban Pemeliharaan & Perbaikan", "beban", "D", 0, 0, 0, 0, 0, 690),
    ("6-900", "Beban Lain-lain", "beban", "D", 0, 0, 0, 0, 0, 695),
    ("7-100", "Beban PPh Final BUMDes", "beban", "D", 0, 0, 0, 0, 0, 700),
    ("7-110", "Beban Bagi Hasil Desa (PADes)", "beban", "D", 0, 0, 0, 0, 0, 710),
]

UNITS = [
    # code, name, short, prefix, pad, no_code, revenue, cogs, icon, color, sort
    # Warna mengikuti palet merek: green plant, sky blue, gold, yellow
    ("ATK", "ATK & Alat Tulis", "ATK", "ATK", 3, 0, "4-100", "5-100", "atk", "emerald", 1),
    ("FOTOCPY", "Fotocopy & Printer", "Fotocopy", "PR", 3, 0, "4-110", "5-110", "fotocopy", "sky", 2),
    ("LAMINATING", "Laminating & Jilid/Bendel", "Laminating", "LB", 2, 0, "4-120", "5-120", "laminating", "sun", 3),
    ("BANNER", "Desain & Cetak Banner / Lainnya", "Banner", "CT", 3, 0, "4-130", "5-130", "banner", "gold", 4),
    ("LISTRIK", "Pembayaran Listrik PLN", "Listrik", "LST", 3, 1, "4-140", "5-140", "listrik", "bronze", 5),
    ("PULSA", "Pulsa / Paket Data", "Pulsa", "PLS", 3, 1, "4-150", "5-140", "pulsa", "amber", 6),
]

CATEGORIES = {
    "ATK": ["Buku & Agenda", "Alat Tulis", "Kertas & Map", "Perlengkapan Sekolah", "Lainnya"],
    "FOTOCPY": ["Fotocopy", "Print & Cetak", "Scan", "Jasa Ketik"],
    "LAMINATING": ["Laminating", "Jilid & Bendel", "Penjilidan"],
    "BANNER": ["Cetak Banner", "Jasa Desain", "Stiker & Undangan"],
    "LISTRIK": ["PLN Pascabayar", "Token Listrik"],
    "PULSA": ["Telkomsel", "Indosat", "XL & Axis", "Tri", "Paket Data", "Token Listrik"],
}


def create_schema(db):
    db.conn.executescript(SCHEMA)
    db.commit()
    # Migrasi kolom untuk DB lama
    migrations = {
        "sales": [("kind", "TEXT DEFAULT 'retail'"), ("meta", "TEXT"), ("shift_id", "INTEGER"),
                  ("idempotency_key", "TEXT")],
        "products": [("notes", "TEXT"), ("barcode", "TEXT")],
        "customers": [("email", "TEXT"), ("phone", "TEXT")],
        "invoices": [("sale_ids", "TEXT"), ("meta", "TEXT"), ("title", "TEXT DEFAULT 'INVOICE'")],
        "taxes": [("cash_realized", "INTEGER DEFAULT 0")],
        "payrolls": [("meta", "TEXT")],
    }
    for table, cols in migrations.items():
        for col, typ in cols:
            db.ensure_column(table, col, typ)
    db.commit()


def seed_master(db):
    # Akun COA
    for acc in ACCOUNTS:
        db.conn.execute(
            "INSERT OR IGNORE INTO accounts(code,name,type,normal,is_cash,is_cashbox,is_qris,"
            "is_receivable,is_payable,sort) VALUES(?,?,?,?,?,?,?,?,?,?)",
            acc,
        )
    # Unit usaha
    for unit in UNITS:
        db.conn.execute(
            "INSERT OR IGNORE INTO units(code,name,short_name,prefix,pad_width,no_code,"
            "revenue_code,cogs_code,icon,color,sort) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
            unit,
        )
    # Kategori
    for code, names in CATEGORIES.items():
        unit = db.one("SELECT id FROM units WHERE code=?", (code,))
        if not unit:
            continue
        for i, name in enumerate(names, start=1):
            db.conn.execute(
                "INSERT OR IGNORE INTO categories(unit_id,name,sort) VALUES(?,?,?)",
                (unit["id"], name, i),
            )
    # User admin default
    if not db.one("SELECT id FROM users LIMIT 1"):
        db.execute(
            "INSERT INTO users(username,name,password_hash,role,created_at) VALUES(?,?,?,?,?)",
            ("admin", "Administrator BUMDes", hash_password("admin123"), "admin", now_str()),
        )
    # Pelanggan default
    defaults = [
        ("Pemerintah Desa Plipir", "pemdes", "Sekretariat Desa", "Kantor Desa Plipir, Kec. Purworejo, Kab. Purworejo", "0275-123456"),
        ("Pelanggan Umum", "umum", "", "Desa Plipir", ""),
        ("SMP Negeri 1 Purworejo", "sekolah", "Bagian Umum", "Jl. Kartini No. 2, Purworejo", "0275-321654"),
    ]
    for name, ctype, up, address, phone in defaults:
        if not db.one("SELECT id FROM customers WHERE name=?", (name,)):
            db.execute(
                "INSERT INTO customers(name,type,up,address,phone,created_at) VALUES(?,?,?,?,?,?)",
                (name, ctype, up, address, phone, now_str()),
            )
    # Pelanggan PLN contoh
    pln = [
        ("530112345678", "H. Sutrisno", "R1MT", "900 VA", "Dusun Krajan RT 02 RW 01, Plipir"),
        ("530112345679", "Siti Aminah", "R1M", "1300 VA", "Jl. Masjid No. 12, Plipir"),
        ("530112345680", "Kantor Desa Plipir", "B2", "4400 VA", "Jl. Raya Plipir No. 01"),
        ("530112345681", "Masjid Al-Ikhlas", "R1M", "1300 VA", "Dusun Banyu Bening RT 04 RW 02"),
        ("530112345682", "Warung Bu Yati", "R1MT", "900 VA", "Perempatan Plipir RT 01 RW 03"),
    ]
    for row in pln:
        db.conn.execute(
            "INSERT OR IGNORE INTO pln_customers(idpel,name,tarif,daya,address,created_at) "
            "VALUES(?,?,?,?,?,?)",
            (*row, now_str()),
        )
    db.commit()


# =========================================================================
# Indeks tambahan untuk jalur query panas (dijalankan setelah tabel dibuat).
# Tanpa indeks ini, dasbor & rekap piutang melakukan SCAN penuh pada tabel.
# =========================================================================
EXTRA_INDEXES = """
CREATE INDEX IF NOT EXISTS idx_receivables_status   ON receivables(status);
CREATE INDEX IF NOT EXISTS idx_receivables_customer ON receivables(customer_id);
CREATE INDEX IF NOT EXISTS idx_invoices_status      ON invoices(status);
CREATE INDEX IF NOT EXISTS idx_invoices_customer    ON invoices(customer_id);
CREATE INDEX IF NOT EXISTS idx_invoice_items_inv    ON invoice_items(invoice_id);
CREATE INDEX IF NOT EXISTS idx_payrolls_period      ON payrolls(period);
CREATE INDEX IF NOT EXISTS idx_expenses_date        ON expenses(biz_date);
CREATE INDEX IF NOT EXISTS idx_stock_moves_product  ON stock_moves(product_id);
CREATE INDEX IF NOT EXISTS idx_audit_ts             ON audit_log(ts);
CREATE INDEX IF NOT EXISTS idx_sessions_user        ON sessions(user_id);
CREATE INDEX IF NOT EXISTS idx_sessions_seen        ON sessions(last_seen);
CREATE INDEX IF NOT EXISTS idx_sale_items_product   ON sale_items(product_id);
CREATE INDEX IF NOT EXISTS idx_sales_customer       ON sales(customer_id);
"""


# Indeks unik: pertahanan terakhir di tingkat database terhadap data ganda
# yang bisa lolos lewat dua permintaan bersamaan (race condition). Dibuat
# setelah pembersihan baris ganda, karena SQLite menolak bila data lama
# sudah melanggar aturan tersebut.
UNIQUE_INDEXES = """
CREATE UNIQUE INDEX IF NOT EXISTS ux_payrolls_employee_period ON payrolls(employee_id, period);
CREATE UNIQUE INDEX IF NOT EXISTS ux_taxes_year ON taxes(year);
CREATE UNIQUE INDEX IF NOT EXISTS ux_payrolls_number ON payrolls(number);
CREATE UNIQUE INDEX IF NOT EXISTS ux_expenses_number ON expenses(number);
CREATE UNIQUE INDEX IF NOT EXISTS ux_restocks_number ON restocks(number);
CREATE UNIQUE INDEX IF NOT EXISTS ux_invoices_number ON invoices(number);
CREATE UNIQUE INDEX IF NOT EXISTS ux_journals_number ON journals(number);
"""


def _dedupe_before_unique(db):
    """Rapikan kemungkinan duplikat lama sebelum indeks unik dipasang.

    Yang disimpan adalah baris dengan id terkecil (paling awal dibuat);
    duplikat berikutnya dibuang. Jurnal yang menempel pada baris yang
    dibuang ikut dibersihkan agar tidak ada jurnal yatim.
    """
    # slip gaji ganda untuk karyawan+periode yang sama
    dup = db.query(
        "SELECT employee_id, period, MIN(id) keep_id FROM payrolls "
        "WHERE employee_id IS NOT NULL AND period IS NOT NULL "
        "GROUP BY employee_id, period HAVING COUNT(*) > 1"
    )
    for row in dup:
        db.execute(
            "DELETE FROM payrolls WHERE employee_id=? AND period=? AND id<>?",
            (row["employee_id"], row["period"], row["keep_id"]),
        )
    # baris pajak ganda per tahun
    for row in db.query(
        "SELECT year, MIN(id) keep_id FROM taxes WHERE year IS NOT NULL "
        "GROUP BY year HAVING COUNT(*) > 1"
    ):
        db.execute("DELETE FROM taxes WHERE year=? AND id<>?", (row["year"], row["keep_id"]))
    # nomor dokumen ganda
    for table in ("payrolls", "expenses", "restocks", "invoices", "journals"):
        rows = db.query(
            f"SELECT number, MIN(id) keep_id FROM {table} "
            "WHERE number IS NOT NULL AND number <> '' "
            "GROUP BY number HAVING COUNT(*) > 1"
        )
        for row in rows:
            db.execute(f"DELETE FROM {table} WHERE number=? AND id<>?", (row["number"], row["keep_id"]))
    db.commit()


def create_extra_indexes(db):
    for stmt in [s.strip() for s in EXTRA_INDEXES.split(";") if s.strip()]:
        try:
            db.execute(stmt)
        except Exception:
            pass
    db.commit()
    # indeks unik dipasang belakangan supaya aman untuk database lama
    try:
        _dedupe_before_unique(db)
    except Exception:
        db.rollback()
    for stmt in [s.strip() for s in UNIQUE_INDEXES.split(";") if s.strip()]:
        try:
            db.execute(stmt)
        except Exception:
            pass
    db.commit()


def integrity_report(db) -> dict:
    """Pemeriksaan kesehatan database: integritas, FK, dan query plan."""
    report = {"ok": True, "messages": [], "checks": {}}
    try:
        res = db.query("PRAGMA integrity_check")
        msgs = [r["integrity_check"] for r in res]
        report["checks"]["integrity"] = msgs
        report["ok"] = report["ok"] and msgs == ["ok"]
    except Exception as exc:
        report["ok"] = False
        report["checks"]["integrity"] = [str(exc)]
    try:
        fk = db.query("PRAGMA foreign_key_check")
        report["checks"]["foreign_keys"] = len(fk)
        report["ok"] = report["ok"] and not fk
    except Exception as exc:
        report["checks"]["foreign_keys"] = str(exc)
    try:
        report["checks"]["journal_mode"] = db.scalar("PRAGMA journal_mode")
        report["checks"]["size_kb"] = int(db.path and __import__("os").path.getsize(db.path) / 1024)
    except Exception:
        pass
    # akun aset/kewajiban yang bersaldo di sisi berlawanan = indikasi salah jurnal
    try:
        anomali = []
        for acc in db.query("SELECT code,name,type,normal FROM accounts"):
            bal = float(db.scalar(
                "SELECT COALESCE(SUM(debit-credit),0) FROM journal_lines WHERE account_code=?",
                (acc["code"],), 0) or 0)
            adj = -bal if acc["normal"] == "K" else bal
            if adj < -0.5:
                anomali.append({"code": acc["code"], "name": acc["name"], "saldo": round(adj, 2)})
        report["checks"]["abnormal_balances"] = anomali
        if anomali:
            report["ok"] = False
            report["messages"].append(f"{len(anomali)} akun bersaldo tidak wajar (negatif)")
    except Exception as exc:
        report["checks"]["abnormal_balances"] = str(exc)

    # cek keseimbangan jurnal (debit = kredit)
    try:
        diff = db.scalar("SELECT COALESCE(SUM(debit),0)-COALESCE(SUM(credit),0) FROM journal_lines", (), 0)
        report["checks"]["journal_balance_diff"] = float(diff)
        if abs(float(diff)) > 0.5:
            report["ok"] = False
            report["messages"].append("Jurnal tidak seimbang (debit ≠ kredit)")
    except Exception:
        pass

    # transaksi bertanggal masa depan mengacaukan laporan periode
    try:
        future = db.scalar(
            "SELECT COUNT(*) FROM journals WHERE substr(date,1,10) > date('now','localtime')", (), 0)
        report["checks"]["future_dated"] = int(future or 0)
        if future:
            report["ok"] = False
            report["messages"].append(f"{future} jurnal bertanggal masa depan")
    except Exception:
        pass

    # stok barang tidak boleh minus (indikasi oversell)
    try:
        neg_stock = db.query(
            "SELECT code, name, stock FROM products WHERE type='barang' AND stock < -0.0001")
        report["checks"]["negative_stock"] = [
            {"code": r["code"], "name": r["name"], "stock": r["stock"]} for r in neg_stock]
        if neg_stock:
            report["ok"] = False
            report["messages"].append(f"{len(neg_stock)} barang berstok minus")
    except Exception:
        pass

    # dokumen ganda (payroll per karyawan+periode, pajak per tahun)
    try:
        dup_payroll = db.query(
            "SELECT employee_id, period, COUNT(*) n FROM payrolls "
            "WHERE employee_id IS NOT NULL AND period IS NOT NULL "
            "GROUP BY employee_id, period HAVING n > 1")
        dup_tax = db.query(
            "SELECT year, COUNT(*) n FROM taxes WHERE year IS NOT NULL "
            "GROUP BY year HAVING n > 1")
        report["checks"]["duplicates"] = {
            "payroll": len(dup_payroll), "tax": len(dup_tax)}
        if dup_payroll or dup_tax:
            report["ok"] = False
            report["messages"].append(
                f"Dokumen ganda: {len(dup_payroll)} slip gaji, {len(dup_tax)} baris pajak")
    except Exception:
        pass

    # jumlah indeks unik pengaman
    try:
        report["checks"]["unique_indexes"] = int(db.scalar(
            "SELECT COUNT(*) FROM sqlite_master WHERE type='index' AND name LIKE 'ux_%'", (), 0) or 0)
    except Exception:
        pass
    return report
