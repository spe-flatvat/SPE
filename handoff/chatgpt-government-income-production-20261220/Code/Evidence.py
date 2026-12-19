"""Extract the actual fixed source cells used in the bridge."""
import csv
import hashlib
from pathlib import Path
import sys

import pandas as pd
from openpyxl import load_workbook

gfs, stats, out = map(Path, sys.argv[1:])
sources = {
    "2024i5_jp": ("年度（１）", ("AF18","AF22","AF23","AF26")),
    "2024a1_jp": ("年度", ("AF15","AF18")),
    "2024ffm1n_jp": ("実数", ("AF15",)),
    "2024s6_jp": ("経常・資本取引", ("DV47","DV51","DV76")),
}
rows=[]
for table,(sheet,cells) in sources.items():
    p=stats/(table+".csv")
    raw=p.read_bytes()
    d=pd.read_csv(p)
    for cell in cells:
        x=d[d.sheet.eq(sheet)&d.cell.eq(cell)&d.period_basis.eq("FY")]
        assert len(x)==1
        r=x.iloc[0]
        rows.append((p.name,sheet,cell,r["period"],r["period_basis"],r["unit"],r["item"],r["value"],len(raw),hashlib.sha256(raw).hexdigest()))
raw=gfs.read_bytes()
wb=load_workbook(gfs,read_only=True,data_only=True)
s=wb.worksheets[0]
for row in (47,53,64,66,67,68,69,70,72,73,74,75,76,77,78,81,86,87,88,89,90,91,92,93,94,95,114,117,146,147):
    cell=f"EZ{row}"
    rows.append(("SNA2024_GFS.xlsx",s.title,cell,2024,"FY","JPY_BILLION",
                 s[f"A{row}"].value,s[cell].value,len(raw),hashlib.sha256(raw).hexdigest()))
wb.close()
with out.open("w",encoding="utf-8",newline="") as f:
    w=csv.writer(f,lineterminator="\n")
    w.writerow(("file","sheet","cell","period","basis","unit","item","value","bytes","sha256"))
    w.writerows(rows)
