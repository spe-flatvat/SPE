"""Compare each extracted Excel record back to its source workbook cell."""
import csv
from decimal import Decimal
import hashlib
from pathlib import Path

from openpyxl import load_workbook

R = Path(__file__).resolve().parents[1]


def records(p):
    with p.open(encoding="utf-8",newline="") as f:
        return list(csv.DictReader(f))


def main():
    total = 0
    for src in records(R/"Source_Ledger.csv"):
        p=R/"Data/Raw"/src["raw_file"]
        b=p.read_bytes()
        assert len(b)==int(src["bytes"]) and hashlib.sha256(b).hexdigest()==src["sha256"]
        data=records(R/"Data/Extracted"/src["extracted_file"])
        if p.name.startswith("MHLW"):
            balances={r["sector"]:int(r["value"]) for r in data
                      if r["period"]=="2024" and r["period_basis"]=="FY_END"}
            assert balances=={"合計":2600757,"厚生年金":2477618,"国民年金":123138}
            assert len(data)==9
            print(f"{p.name}: 3 FY2024 pension reserve PDF typed spot checks")
            continue
        if p.suffix==".pdf":
            expected={"売上高":16924018,"営業利益":848029,"経常利益":1147288,"利益剰余金":6375316,
                      "人件費":2293515,"設備投資":555159,"短期借入金":2191739,"長期借入金":4111401,
                      "現金・預金":3010439,"内部留保":544686}
            assert {r["item"]:int(r["value"]) for r in data if r["period"]=="2024"}==expected
            print(f"{p.name}: 10 FY2024 PDF typed spot checks")
            continue
        w=load_workbook(p,data_only=True)
        seen=set()
        observed=0
        for r in data:
            key=(r["sheet"],r["cell"])
            assert key not in seen,(p,key)
            seen.add(key)
            v=w[key[0]][key[1]].value
            if r["status"]=="OBSERVED":
                assert type(v) in (int,float) and Decimal(r["value"])==Decimal(str(v)),(p,key)
                observed+=1
            else:
                assert r["value"]=="" and r["source_marker"]==("" if v is None else str(v)),(p,key)
        assert observed==int(src["observed"])
        total+=len(data)
        w.close()
    hh=load_workbook(R/"Data/Raw/2024i5_jp.xlsx",data_only=True)
    for sh,cell,value in (("年度（１）","AF29",314173.2),("年度（２）","AF22",332512.4),("年度（４）a","AF8",329004.1)):
        assert hh[sh][cell].value==value
    bo=load_workbook(R/"Data/Raw/sjlong.xlsx",data_only=True)
    assert bo["33"]["N7"].value==3679669 and bo["33"]["N25"].value==5921435
    print(f"Excel raw cell comparisons: {total}, mismatches: 0")


if __name__=="__main__":
    main()
