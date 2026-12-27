"""Regression with every new switch off: GM_PZ_M_{SQ,F,N3} against the fixed M24ap raw hashes (byte comparison).
usage: python -I -B Code/regress_ar.py <store dir> ../claude-m24ap-social-insurance-comparison-20261227"""
import csv, json, sys
from pathlib import Path
import pandas as pd

store, prev = Path(sys.argv[1]), Path(sys.argv[2])
H = pd.read_csv(prev / "Results/Raw_Run_Hashes.csv")
rows = []
for p in ("SQ", "F", "N3"):
    tag = f"GM_PZ_M_{p}"
    v = json.loads((store / f"{tag}.check.json").read_text())
    new = {f: (s, h) for _, f, s, h in v["hashes"]}
    old = {r.file: (r.bytes, r.sha256) for r in H[H.tag == tag].itertuples()}
    for f in sorted(set(old) | set(new)):
        if f not in new:
            result = "MISSING_NEW"
        elif f not in old:
            result = "ADDED"
        elif old[f][1] == new[f][1]:
            result = "IDENTICAL"
        elif f == "Policy_Tax.csv" and old[f][1] == v["policy_tax_stripped"]:
            result = "IDENTICAL_WITHOUT_ZERO_COLUMNS"
        else:
            result = "DIFFERENT"
        rows.append(dict(tag=tag, file=f, result=result, old_bytes=old.get(f, ("", ""))[0], new_bytes=new.get(f, ("", ""))[0]))
R = pd.DataFrame(rows)
R.to_csv("Results/OFF_Regression.csv", index=False)
print(R.groupby(["tag", "result"]).size().to_string())
