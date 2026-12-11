"""Render pratinjau & cetak struk (retail & PLN)."""
from __future__ import annotations

import os
import tempfile

from PIL import Image

from . import thermal
from .config import ASSETS_DIR
from .money import as_dict
from .sales import get_sale_items


def sale_receipt_doc(db, settings, sale_id: int):
    sale = db.one("SELECT * FROM sales WHERE id=?", (sale_id,))
    if not sale:
        raise ValueError("Transaksi tidak ditemukan")
    items = get_sale_items(db, sale_id)
    logo = settings.get("logo_path") or None
    if not logo:
        lp = os.path.join(os.path.dirname(os.path.dirname(__file__)), "web", "assets", "logo.png")
        logo = lp if os.path.exists(lp) else None
    pln_item = next((i for i in items if as_dict(i.get("meta")).get("idpel")), None)
    if pln_item is None:
        for it in items:
            meta = as_dict(it.get("meta"))
            if meta.get("tagihan") is not None:
                meta.setdefault("idpel", it.get("code") or "")
                meta.setdefault("name", it.get("name") or "Pelanggan PLN")
                it["meta"] = meta
                pln_item = it
                break
    if sale.get("kind") == "pln" and pln_item:
        doc = thermal.build_pln_receipt(settings, sale, pln_item, logo_path=logo)
    else:
        doc = thermal.build_retail_receipt(settings, sale, items, logo_path=logo)
    return doc, sale, items


def preview_png(db, settings, sale_id: int, path: str) -> dict:
    doc, sale, items = sale_receipt_doc(db, settings, sale_id)
    img = thermal.render_receipt_image(doc, doc.logo)
    img.save(path)
    return {"path": path, "sale": sale, "kind": doc.kind,
            "text": thermal.text_receipt(doc)}


def print_sale(db, settings, sale_id: int, user=None, copies: int = 1) -> dict:
    doc, sale, items = sale_receipt_doc(db, settings, sale_id)
    img = thermal.render_receipt_image(doc, doc.logo)
    raw = thermal.image_to_escpos(img)
    printer = settings.get("printer_name") or ""
    results = []
    for _ in range(max(1, int(copies))):
        results.append(thermal.send_raw(printer, raw))
    thermal.queue_job(db, doc.kind, doc.title, thermal.text_receipt(doc), printer,
                      status="TERKIRIM", user_id=(user or {}).get("id"))
    db.commit()
    return {"ok": True, "printer": printer or "default", "bytes": len(raw), "results": results}


def test_print(settings: dict, printer: str = "") -> dict:
    doc = thermal.ReceiptDoc(kind="test", title="Uji Printer")
    doc.add("UJI PRINTER", style="big", center=True)
    doc.add(settings.get("nama_bumdes", "BUMDes Banyu Bening"), style="small", center=True)
    doc.sep()
    doc.add("Printer:", (printer or settings.get("printer_name") or "Default"))
    doc.add("Lebar cetak:", f"{settings.get('printer_width', 32)} karakter")
    doc.add("Waktu:", "")
    from .timeutil import now
    doc.add("", now().strftime("%d/%m/%Y %H:%M:%S"))
    doc.sep()
    doc.add("Jika struk ini tercetak rapi,", style="small", center=True)
    doc.add("printer siap digunakan.", style="small", center=True)
    doc.footer = "BUMDes Banyu Bening • Offline POS"
    img = thermal.render_receipt_image(doc, None)
    raw = thermal.image_to_escpos(img)
    res = thermal.send_raw(printer or settings.get("printer_name") or "", raw)
    thermal.queue_job(None, "test", "Uji Printer", thermal.text_receipt(doc),
                      res.get("printer", ""), status="TERKIRIM")
    return {"ok": True, **res}


def save_text_copy(db, settings, sale_id: int, folder: str | None = None) -> str:
    doc, sale, items = sale_receipt_doc(db, settings, sale_id)
    folder = folder or os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "struk")
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, f"{sale['number'].replace('/', '-')}.txt")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(thermal.text_receipt(doc))
    return path
