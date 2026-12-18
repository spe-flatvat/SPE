"""Merge part CSVs. Usage: Merge_Checks_F1.py RESULTS_DIR   (reproduction = part3 RP*/regen; independent = the rest)"""
import sys, glob, json
import pandas as pd
R = sys.argv[1]
parts = [p for p in sorted(glob.glob(f"{R}/Checks_F1_*.csv")) if not p.endswith("Checks_F1_All.csv")]
d = pd.concat([pd.read_csv(p).assign(part=p.split("/")[-1][:-4]) for p in parts], ignore_index=True)
d["class"] = d.apply(lambda r: "reproduction" if (r.part == "Checks_F1_regen" or (r.part == "Checks_F1_part3" and str(r.id).startswith("RP"))) else "independent", axis=1)
d.to_csv(f"{R}/Checks_F1_All.csv", index=False)
out = {"all": d.status.value_counts().to_dict(), **{c: d[d["class"] == c].status.value_counts().to_dict() for c in ("reproduction", "independent")}}
print(json.dumps(out, ensure_ascii=False)); json.dump(out, open(f"{R}/Checks_F1_All_summary.json", "w"), ensure_ascii=False, indent=1)
