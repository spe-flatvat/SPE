"""Fixed-input registry (inputs are materialised with git archive <commit> <base>; see Reproduce.md)."""
import os, csv
FIXED = {
 "w449": ("44944fdda2c593f408c739f139f967d61717508c", "handoff/chatgpt-financial-asset-liquidity-native-integration-20261220/"),
 "w52": ("f52600d642bbc1aad02154f0ef78377413157431", "handoff/chatgpt-external-financial-native-integration-20261220/"),
 "w6d68": ("6d68061c02e6774647d1feda4aee35e91d0ce673", "handoff/chatgpt-primary-statistics-acquisition-20261219/"),
}
USED = []
for f in ("Credit_Annual", "External_Annual", "Bond_Sales", "Supply_Allocation", "Annual_State", "Cash_Annual", "Credit_Cohorts", "Financial_Movements", "External_Books", "unpaid_lines"):
    USED.append(("w449", f"Results/L3/{f}.csv", f"L3 {f}"))
USED += [("w449", "Results/Cumulative.csv", "L3 cumulative comparison"), ("w449", "Results/Comparison_2055.csv", "L3 2055 comparison")]
for f in ("Credit_Annual", "External_Annual", "Supply_Allocation", "Annual_State"):
    USED.append(("w52", f"Results/E2/{f}.csv", f"E2 {f}"))
for f in ("Credit_Annual", "Supply_Allocation", "Annual_State"):
    USED.append(("w52", f"Results/R2/{f}.csv", f"R2 {f}"))
USED += [("w6d68", "Data/Extracted/sjlong.csv", "BOJ flow of funds extract")]
def path(inputs_dir, tag, rel): return os.path.join(inputs_dir, tag, FIXED[tag][1], rel)
def rows(inputs_dir, tag, rel):
    with open(path(inputs_dir, tag, rel), newline="", encoding="utf-8") as f: return list(csv.DictReader(f))
def num(s): return float(s) if s not in ("", None) else 0.0
