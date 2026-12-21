"""Read fixed primary cells in their original units and retain the time boundary."""
import csv
import sys
from pathlib import Path

from openpyxl import load_workbook

source,out=map(Path,sys.argv[1:])
sna=load_workbook(source/"2024ss3_jp.xlsx",data_only=True)["資産・負債残高"]
boj=load_workbook(source/"sjlong.xlsx",data_only=True)
rows=[]
for scope,cell in zip(("CENTRAL","LOCAL","SOCIAL_SECURITY","GENERAL_GOVERNMENT"),("DR16","DS16","DT16","DU16")):
    rows.append(("SNA","2024ss3_jp.xlsx",sna.title,cell,"2024CY_END",scope,"STOCK",sna[cell].value,"JPY_BILLION",1000))
assert sum(r[7] for r in rows[:3]) == rows[3][7]
for sheet,kind,entries in [
    ("35","STOCK",[("G6","2024CY_END"),("H6","2025CY_END"),("I6","2024FY_END"),("J6","2025FY_END")]),
    ("14","FLOW",[("G10","2024CY"),("H10","2025CY"),("I10","2024FY"),("J10","2025FY"),("N10","2026Q1"),("O10","2026Q2")])]:
    for cell,period in entries:
        assert isinstance(boj[sheet][cell].value,(float,int))
        rows.append(("BOJ","sjlong.xlsx",sheet,cell,period,"GENERAL_GOVERNMENT",kind,boj[sheet][cell].value,
                     "JPY_100_MILLION",10000))
with out.open("w",newline="") as f:
    writer=csv.writer(f)
    writer.writerow(["source","file","sheet","cell","period","scope","kind","raw","raw_unit","value_trn","use"])
    writer.writerows((*r[:9],r[7]/r[9],"OBSERVATION_ONLY_NOT_POSTED") for r in rows)
