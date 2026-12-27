"""Bring formal C13Y, old C13, provenance and fixed history into the case ledger."""
import csv
import json
import sys
from pathlib import Path

fixed, prior, out = map(Path, sys.argv[1:])
ui = json.loads((fixed/"Data/UI_Status.json").read_text())["runs"]
ledger=out/"Case_Ledger.csv"
rows=list(csv.DictReader(ledger.open()))
cols=list(rows[0])
extra=["last_year","C13Y","C13Y_result","old_C13","old_C13_result","prior_credit",
       "accounting_failures","fixed_history","fixed_raw_match","fixed_raw_different","fixed_raw_missing"]
credit={r["case"]:r for r in csv.DictReader((out/"Credit_Reference_Checks.csv").open())}
for row in rows:
    tag=row["case"]
    row["fixed_history"]="|".join(ui.get(tag,{}).get("fails",[]))
    if tag=="GM_PZ_PS4_N3":
        row["fixed_history"] = (row["fixed_history"] + "|M24ar_2049_STOP").lstrip("|")
    if row["status"]!="READY": continue
    path=(out/"Checks"/(tag+".json") if row["basis"]=="M24at independent"
          else prior/"Cases"/tag/"Verification.json")
    check=json.loads(path.read_text())
    values=check["checks"]
    row.update(last_year=check["last_year"],C13Y=values["C13Y"]["maximum"],
               C13Y_result=values["C13Y"]["status"],old_C13=values["C13"]["maximum"],
               old_C13_result=values["C13"]["status"],
               accounting_failures="|".join(k for k,v in values.items()
                                             if k not in {"C13","C13Y"} and v["status"]=="FAIL"))
    if tag in credit:
        row["prior_credit"]=credit[tag]["PASS"]
        hashes=[v["status"] for v in check["hashes"]]
        row["fixed_raw_match"]=hashes.count("MATCH")
        row["fixed_raw_different"]=hashes.count("DIFFERENT")
        row["fixed_raw_missing"]=hashes.count("MISSING")
    else:
        row["prior_credit"]="accepted path nonbinding; prior diagnostic columns remain M24ar"
with ledger.open("w",newline="") as f:
    w=csv.DictWriter(f,fieldnames=cols+extra)
    w.writeheader();w.writerows(rows)
