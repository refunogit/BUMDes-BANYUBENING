"""Master produk, kategori, pelanggan, dan logika kode otomatis."""
from __future__ import annotations

import re

from .money import to_float, to_int
from .timeutil import now_str

# Batas rollover per unit (prefix -> max seq)
CODE_LIMITS = {"ATK": 999, "PR": 999, "CT": 999, "LB": 99}


def unit_by_code(db, code: str):
    return db.one("SELECT * FROM units WHERE code=?", (code,))


def get_unit(db, unit_id_or_code):
    if isinstance(unit_id_or_code, str) and not str(unit_id_or_code).isdigit():
        return unit_by_code(db, unit_id_or_code)
    return db.one("SELECT * FROM units WHERE id=?", (to_int(unit_id_or_code),))


def unit_no_code(unit: dict | None) -> bool:
    return bool(unit and unit.get("no_code"))


def _seq_of(code: str, prefix: str) -> int | None:
    m = re.fullmatch(rf"{re.escape(prefix)}-(\d+)", code or "")
    return int(m.group(1)) if m else None


def next_product_code(db, unit) -> str | None:
    """Kode otomatis + rollover sesuai aturan blueprint.

    ATK-001..ATK-999 -> ATK-0001 dst.
    PR-001..PR-999  -> PR-0001 dst.
    LB-01..LB-99    -> LB-001 dst.
    CT-001..CT-999  -> CT-0001 dst.
    Unit tanpa kode (listrik/pulsa) -> None.
    """
    if not unit or unit_no_code(unit):
        return None
    prefix = unit.get("prefix") or unit["code"]
    pad = int(unit.get("pad_width") or 3)
    limit = CODE_LIMITS.get(prefix, 10 ** pad - 1)
    rows = db.query("SELECT code FROM products WHERE code LIKE ?", (f"{prefix}-%",))
    max_seq = 0
    existing = set()
    for r in rows:
        code = r["code"] or ""
        existing.add(code)
        seq = _seq_of(code, prefix)
        if seq is not None:
            max_seq = max(max_seq, seq)
    if max_seq >= limit:
        # rollover: mulai lagi dari 1 dengan lebar digit +1
        seq, width = 1, pad + 1
    else:
        seq, width = max_seq + 1, pad
    code = f"{prefix}-{seq:0{width}d}"
    guard = 0
    while code in existing and guard < 10000:
        seq += 1
        if seq > limit and width <= pad:
            seq, width = 1, pad + 1
        code = f"{prefix}-{seq:0{width}d}"
        guard += 1
    return code


def create_product(db, payload: dict, user_id: int | None = None) -> dict:
    unit = get_unit(db, payload.get("unit_id"))
    if not unit:
        raise ValueError("Unit usaha tidak ditemukan")
    code = (payload.get("code") or "").strip() or next_product_code(db, unit)
    name = (payload.get("name") or "").strip()
    if not name:
        raise ValueError("Nama produk wajib diisi")
    ptype = payload.get("type") or ("jasa" if unit["code"] in ("FOTOCPY", "LAMINATING") else "barang")
    if unit_no_code(unit):
        ptype = "jasa"
    cur = db.execute(
        "INSERT INTO products(code,barcode,name,unit_id,category_id,type,hpp,price,stock,min_stock,"
        "unit_label,active,image,notes,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (
            code, (payload.get("barcode") or "").strip() or None, name,
            unit["id"], to_int(payload.get("category_id")) or None, ptype,
            to_int(payload.get("hpp")), to_int(payload.get("price")),
            to_float(payload.get("stock")), to_float(payload.get("min_stock"), 2),
            (payload.get("unit_label") or "pcs").strip(),
            1 if payload.get("active", 1) else 0,
            payload.get("image") or None,
            payload.get("notes") or None,
            now_str(), now_str(),
        ),
    )
    pid = cur.lastrowid
    if db.scalar("SELECT 1 FROM sqlite_master WHERE name='stock_moves'") and to_float(payload.get("stock")) != 0:
        db.execute(
            "INSERT INTO stock_moves(date,biz_date,product_id,product_name,type,qty,cost,"
            "stock_after,ref,note,user_id,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
            (now_str(), now_str()[:10], pid, name, "awal", to_float(payload.get("stock")),
             to_int(payload.get("hpp")), to_float(payload.get("stock")), "SALDO-AWAL",
             "Stok awal produk", user_id, now_str()),
        )
    return db.one("SELECT * FROM products WHERE id=?", (pid,))


def update_product(db, product_id: int, payload: dict, user_id: int | None = None) -> dict:
    existing = db.one("SELECT * FROM products WHERE id=?", (product_id,))
    if not existing:
        raise ValueError("Produk tidak ditemukan")
    unit = get_unit(db, payload.get("unit_id") or existing["unit_id"])
    code = payload.get("code", existing["code"])
    if not unit or unit_no_code(unit):
        code = None if unit and unit_no_code(unit) else code
    old_stock = to_float(existing["stock"])
    new_stock = to_float(payload.get("stock", old_stock))
    db.execute(
        "UPDATE products SET code=?,barcode=?,name=?,unit_id=?,category_id=?,type=?,hpp=?,price=?,"
        "stock=?,min_stock=?,unit_label=?,active=?,image=?,notes=?,updated_at=? WHERE id=?",
        (
            (code or None) if not (unit and unit_no_code(unit)) else None,
            payload.get("barcode", existing.get("barcode")),
            (payload.get("name") or existing["name"]).strip(),
            unit["id"] if unit else existing["unit_id"],
            to_int(payload.get("category_id")) or None,
            payload.get("type") or existing["type"],
            to_int(payload.get("hpp", existing["hpp"])),
            to_int(payload.get("price", existing["price"])),
            new_stock,
            to_float(payload.get("min_stock", existing["min_stock"]), 2),
            payload.get("unit_label", existing["unit_label"]),
            1 if payload.get("active", existing["active"]) else 0,
            payload.get("image", existing.get("image")),
            payload.get("notes", existing.get("notes")),
            now_str(), product_id,
        ),
    )
    if new_stock != old_stock:
        db.execute(
            "INSERT INTO stock_moves(date,biz_date,product_id,product_name,type,qty,cost,"
            "stock_after,ref,note,user_id,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
            (now_str(), now_str()[:10], product_id, payload.get("name") or existing["name"],
             "koreksi", new_stock - old_stock, to_int(payload.get("hpp", existing["hpp"])),
             new_stock, "KOREKSI", "Koreksi stok manual", user_id, now_str()),
        )
    return db.one("SELECT * FROM products WHERE id=?", (product_id,))


def stock_move(db, product: dict, move_type: str, qty: float, cost: int = 0,
               ref: str = "", note: str = "", user_id: int | None = None) -> float:
    new_stock = to_float(product["stock"]) + to_float(qty)
    db.execute("UPDATE products SET stock=?, updated_at=? WHERE id=?",
               (new_stock, now_str(), product["id"]))
    db.execute(
        "INSERT INTO stock_moves(date,biz_date,product_id,product_name,type,qty,cost,"
        "stock_after,ref,note,user_id,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
        (now_str(), now_str()[:10], product["id"], product["name"], move_type,
         to_float(qty), to_int(cost), new_stock, ref, note, user_id, now_str()),
    )
    return new_stock


# --------------------------------------------------------------------------
# Kalkulator harga unit usaha
# --------------------------------------------------------------------------
def calc_banner(db, settings: dict, length: float, width_: float, unit: str = "cm",
                design: bool = False, mata_ayam: int = 0,
                rate_m2: int | None = None, rate_design: int | None = None,
                rate_mata_ayam: int | None = None) -> dict:
    """Hitung harga banner: (m² × tarif) + jasa desain + mata ayam."""
    rate_m2 = to_int(rate_m2 if rate_m2 is not None else settings.get("tarif_banner_m2", 35000))
    rate_design = to_int(rate_design if rate_design is not None else settings.get("tarif_banner_desain", 25000))
    rate_ma = to_int(rate_mata_ayam if rate_mata_ayam is not None else settings.get("tarif_banner_mataayam", 2000))
    p = to_float(length)
    w = to_float(width_)
    if unit == "cm":
        area = (p / 100.0) * (w / 100.0)
    else:
        area = p * w
    area = round(area, 4)
    billing_area = _ceil2(area)
    harga_cetak = int(round(billing_area * rate_m2))
    jasa = rate_design if design else 0
    mata = max(0, to_int(mata_ayam)) * rate_ma
    total = harga_cetak + jasa + mata
    label_parts = [f"{p:g}x{w:g}{unit}"]
    if design:
        label_parts.append("desain")
    if to_int(mata_ayam):
        label_parts.append(f"{to_int(mata_ayam)} mata ayam")
    return {
        "length": p, "width": w, "unit": unit, "area": area,
        "billing_area": billing_area, "rate_m2": rate_m2,
        "harga_cetak": harga_cetak, "jasa_desain": jasa,
        "mata_ayam": to_int(mata_ayam), "rate_mata_ayam": rate_ma,
        "harga_mata_ayam": mata, "total": total,
        "spec": " ".join(label_parts),
    }


def _ceil2(x: float) -> float:
    """Bulatkan luas ke 2 desimal ke atas agar tidak merugikan."""
    import math
    return math.ceil(x * 100) / 100


def calc_pln(db, settings: dict, tagihan: int, denda: int = 0, admin: int | None = None,
             layanan: int | None = None) -> dict:
    from .money import round_up_500
    admin = to_int(admin if admin is not None else settings.get("admin_bank_listrik", 1900))
    layanan = to_int(layanan if layanan is not None else settings.get("biaya_layanan_listrik", 2500))
    raw = to_int(tagihan) + to_int(denda) + admin + layanan
    total = round_up_500(raw)
    selisih = total - raw
    revenue = layanan + selisih
    return {
        "tagihan": to_int(tagihan), "denda": to_int(denda), "admin": admin,
        "layanan": layanan, "raw_total": raw, "total": total,
        "selisih": selisih, "revenue": revenue,
    }


def pln_lookup(db, idpel: str):
    return db.one("SELECT * FROM pln_customers WHERE idpel=?", ((idpel or "").strip(),))
