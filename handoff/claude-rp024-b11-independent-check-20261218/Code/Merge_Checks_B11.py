"""Merge the part CSVs into one table. Usage: Merge_Checks.py RESULTS_DIR"""
import sys, glob, json
import pandas as pd
R = sys.argv[1]
parts = sorted(glob.glob(f"{R}/Checks_*.csv"))
parts = [p for p in parts if not p.endswith("Checks_B11_All.csv")]
d = pd.concat([pd.read_csv(p).assign(part=p.split("/")[-1][:-4]) for p in parts], ignore_index=True)
d.to_csv(f"{R}/Checks_B11_All.csv", index=False)
print(d.status.value_counts().to_dict())
json.dump(d.status.value_counts().to_dict(), open(f"{R}/Checks_B11_All_summary.json", "w"))
