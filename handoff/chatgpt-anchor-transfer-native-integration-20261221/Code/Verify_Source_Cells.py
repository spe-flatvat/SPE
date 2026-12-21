"""Independently compare fixed GFS/social-account evidence with workbook cells."""
import csv
import math
import sys
from pathlib import Path

from openpyxl import load_workbook

root=Path(sys.argv[1])
books={}
n=0
for row in csv.DictReader((root/"Primary_Source_Ledger.csv").open()):
    name=Path(row["file_in_fixed_commit"]).name.replace(".csv",".xlsx")
    if name not in ("SNA2024_GFS.xlsx","2024s6_jp.xlsx","R06-31.xlsx"):
        continue
    if name not in books:
        books[name]=load_workbook(root/name,data_only=True,read_only=True)
    actual=books[name][row["sheet"]][row["cell"]].value
    if not math.isclose(float(actual),float(row["value_raw"]),rel_tol=0.,abs_tol=1e-8):
        raise AssertionError((name,row["sheet"],row["cell"],actual,row["value_raw"]))
    n+=1
assert n>0
print("PASS original source cells",n)
