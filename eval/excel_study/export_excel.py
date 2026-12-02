"""Export the Rowsetta snapshot to an Excel workbook for the timing study (R7).

Owner: Nilsu Kına (written with Muhammed Said Tosun on 29 November)
Usage: python eval/excel_study/export_excel.py   # writes data/excel_study.xlsx (~3-5 minutes)

Excel users get the same accepted rows and definitions as Rowsetta, so the study
compares tools, not data cleaning. The file stays in data/ and is not committed.
"""

from __future__ import annotations

import sqlite3
import sys
from contextlib import closing
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from rowsetta.settings import Settings

QUERY = """
SELECT s.invoice_no AS "Fatura No", s.invoice_at AS "Tarih", s.country AS "Ülke", s.stock_code AS "Stok Kodu",
       p.product_name AS "Ürün Adı", p.is_product AS "Gerçek Ürün (1/0)", s.net_qty AS "Net Adet",
       s.unit_price_u / 10000.0 AS "Birim Fiyat (GBP)", s.net_u / 10000.0 AS "Net Tutar (GBP)"
FROM sales AS s JOIN products AS p ON s.stock_code = p.stock_code
ORDER BY s.line_id
"""

DEFINITIONS = [
    ("Satır", "Bir fatura satırı. Geçersiz satırlar (sıfır adet, sıfır/negatif fiyat, 'A' ile başlayan faturalar) zaten çıkarıldı."),
    ("Net Adet", "Satışta pozitif, iptalde (fatura numarası 'C' ile başlar) negatif. Satılan adet = Net Adet toplamı (iptaller düşülür)."),
    ("Net Tutar (GBP)", "Net Adet × Birim Fiyat. Net satış = Net Tutar toplamı (iptaller düşülür)."),
    ("Gerçek Ürün (1/0)", "0: posta, ücret, indirim gibi ürün olmayan kodlar. Ürün sorularında sadece 1 olanlar sayılır."),
    ("Fatura sayısı", "Net Adet'i pozitif olan satırları içeren farklı fatura numaralarının sayısı (iptal faturaları sayılmaz)."),
    ("Tarih", "Fatura tarihi ve saati. Aylar takvim ayıdır; veri 1 Aralık 2010 – 9 Aralık 2011 arasındadır."),
]


def export(db_path: Path, output: Path) -> None:
    with closing(sqlite3.connect(f"{db_path.resolve().as_uri()}?mode=ro", uri=True)) as db:
        data = pd.read_sql_query(QUERY, db)
    data["Tarih"] = pd.to_datetime(data["Tarih"])
    output.parent.mkdir(parents=True, exist_ok=True)
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        data.to_excel(writer, sheet_name="Veri", index=False)
        pd.DataFrame(DEFINITIONS, columns=["Terim", "Tanım"]).to_excel(writer, sheet_name="Tanımlar", index=False)


if __name__ == "__main__":
    target = ROOT / "data" / "excel_study.xlsx"
    export(Settings.from_env().db_path, target)
    print(f"Wrote {target}")
