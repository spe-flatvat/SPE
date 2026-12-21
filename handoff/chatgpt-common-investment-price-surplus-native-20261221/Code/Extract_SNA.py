"""Extract annual expenditure-side observations and record exact workbook cells."""
import csv
import sys
from pathlib import Path

from openpyxl import load_workbook

source = Path(sys.argv[1])
files = ("2024ffm1n_jp.xlsx", "2024ffm1rn_jp.xlsx", "2024ffm1dn_jp.xlsx")
sheets = [load_workbook(source/f, read_only=False, data_only=True)["実数"] for f in files]
labels = ("nominal", "chain_volume", "published_deflator")
with (source/"SNA_Investment.csv").open("w", newline="") as f:
    writer = csv.writer(f)
    writer.writerow(["fiscal_year","item","kind","value","unit","file","sheet","cell"])
    for col in range(2,33):
        for row in (23,24,25,26,27):
            for kind, name, sheet, unit in zip(labels, files, sheets,
                    ("JPY_BILLION","JPY_BILLION_2020_CHAIN","2020_CY_100"), strict=True):
                cell = sheet.cell(row,col)
                if not isinstance(cell.value, (float,int)):
                    continue
                writer.writerow([sheet.cell(7,col).value,sheet.cell(row,1).value.strip(),
                                 kind,cell.value,unit,name,sheet.title,cell.coordinate])
