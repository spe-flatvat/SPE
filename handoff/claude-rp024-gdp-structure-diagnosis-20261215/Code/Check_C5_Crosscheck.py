"""Cross-check: my policy-difference decomposition total vs B3 raw C5 'total_vs_SQ' (C/NEG, BACKGROUND+COMPOUND not needed). Usage: python3 -I Check_C5_Crosscheck.py RESULTS_DIR C5_BASE_CSV"""
import csv, sys
D = list(csv.DictReader(open(sys.argv[1] + "/GDP_Policy_Difference_Annual.csv")))
C5 = [r for r in csv.DictReader(open(sys.argv[2])) if r["condition"] == "C" and r["path"] == "NEGATIVE_M05" and r["risk_case"] == "BACKGROUND"]
worst = 0
for r in C5:
    if r["policy"] == "SQ": continue
    m = [d for d in D if d["condition"] == "C" and d["path"] == "NEGATIVE_M05" and d["policy"] == r["policy"] and d["year"] == r["year"]][0]
    worst = max(worst, abs(float(m["dY_vs_SQ"]) - float(r["total_vs_SQ"])))
print("rows", len(C5), "max|dY - C5.total_vs_SQ| =", worst)
