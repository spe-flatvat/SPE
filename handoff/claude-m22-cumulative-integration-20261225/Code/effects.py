"""Candidate / mechanism effects as differences of Run_Summary rows.  Usage: effects.py Run_Summary.csv Pairs.csv OUT.csv
Differences are mechanism sensitivities between two runs; they are not policy rulings."""
import csv, sys
import pandas as pd
s = pd.read_csv(sys.argv[1]).set_index("case"); pairs = list(csv.DictReader(open(sys.argv[2], encoding="utf-8")))
cols = [c for c in s.columns if c not in ("policy", "profile", "first_year_nfc_deposit_below_1", "all_years_converged_1e-8")]
rows = []
for p in pairs:
    a, b = p["candidate_case"], p["baseline_case"]
    if a not in s.index or b not in s.index: continue
    rows.append([a, b, p["candidate_profile"], p["status"], p["note"]] + [float(s.loc[a, c] - s.loc[b, c]) if pd.notna(s.loc[a, c]) and pd.notna(s.loc[b, c]) else "" for c in cols] + [s.loc[b, "first_year_nfc_deposit_below_1"], s.loc[a, "first_year_nfc_deposit_below_1"]])
with open(sys.argv[3], "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, lineterminator="\n"); w.writerow(["case", "baseline", "profile", "status", "note"] + ["delta_" + c for c in cols] + ["baseline_first_year_nfc_deposit_below_1", "case_first_year_nfc_deposit_below_1"]); w.writerows(rows)
print(len(rows), "pairs")
