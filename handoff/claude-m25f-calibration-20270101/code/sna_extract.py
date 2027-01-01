#!/usr/bin/env python3
"""Extract the national-accounts values used for the M-25f calibration.  usage: sna_extract.py SNA_DIR OUT_CSV
SNA_DIR holds the ESRI 2024 annual-estimate workbooks as stored in the repository (see Calibration.md)."""
import csv
import hashlib
import sys
from pathlib import Path

import openpyxl

src, out = Path(sys.argv[1]), Path(sys.argv[2])
rows = []


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def add(f, sheet, row, label, period, value):
    rows.append(dict(file=f, sha256=sha(src / f), sheet=sheet, row=row, item=label.strip(), period=period,
                     value_billion_yen=round(float(value), 1)))


SECTOR = {"2024c1_jp.xlsx": "NFC", "2024c2_jp.xlsx": "FIN", "2024c3_jp.xlsx": "GG", "2024c4_jp.xlsx": "HH",
          "2024c5_jp.xlsx": "NPISH"}
for f, sector in SECTOR.items():
    wb = openpyxl.load_workbook(src / f, read_only=True, data_only=True)
    for sheet in ("暦年（１）資本", "年度（１）資本"):
        data = list(wb[sheet].iter_rows(values_only=True))
        for i, r in enumerate(data[:14]):
            label = next((c for c in r if isinstance(c, str)), "")
            if "総固定資本形成" in label or "固定資本減耗" in label:
                nums = [c for c in r if isinstance(c, (int, float))]
                basis = "CY" if sheet.startswith("暦年") else "FY"
                for back, year in ((2, 2023), (1, 2024)) if basis == "CY" else ((2, 2023), (1, 2024)):
                    add(f, sheet, i + 1, sector + " " + label, basis + str(year), nums[-back if back == 1 else -2])
wb = openpyxl.load_workbook(src / "Sector_Stocks.xlsx", read_only=True, data_only=True)
data = list(wb.worksheets[0].iter_rows(values_only=True))
years = next(r for r in data if any(isinstance(c, str) and "暦年末" in c for c in r))
for i, r in enumerate(data):
    label = next((c for c in r if isinstance(c, str)), "")
    if "固定資産" in label and "ａ" in label:
        nums = [c for c in r[1:] if isinstance(c, (int, float))]
        for year, v in zip((2022, 2023, 2024), nums[-3:]):
            add("Sector_Stocks.xlsx", wb.worksheets[0].title, i + 1, "GG " + label, "end-CY%d" % year, v)
        break
with out.open("w", newline="") as h:
    w = csv.DictWriter(h, fieldnames=list(rows[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
print(len(rows))
