"""Fixed-input registry (inputs materialised with git archive <commit> <base>; see Reproduce.md)."""
import os, csv
FIXED = {
 "w57f": ("57fc912c82362f13df584d382d0ef286fc0af9f3", "handoff/chatgpt-financial-credit-allocation-native-integration-20261220/"),
 "w449": ("44944fdda2c593f408c739f139f967d61717508c", "handoff/chatgpt-financial-asset-liquidity-native-integration-20261220/"),
 "w6d68": ("6d68061c02e6774647d1feda4aee35e91d0ce673", "handoff/chatgpt-primary-statistics-acquisition-20261219/"),
}
USED = [("w57f", "Results/Capacity_and_Government.csv", "C1-C4 capacity and government residual purchase"),
        ("w57f", "Results/Annual_Comparison.csv", "C1-C4 annual comparison (fiscal shortfall, net issuance)"),
        ("w57f", "Results/Cumulative.csv", "C1-C4 cumulative")]
for c in ("C1", "C2"):
    for f in ("Balance_Sheets", "Bond_Sales", "Credit_Annual", "External_Annual", "Financial_Movements", "Cash_Annual"):
        USED.append(("w57f", f"Results/{c}/{f}.csv", f"{c} {f}"))
USED += [("w449", "Results/L3/Kernel_ON_Fiscal.csv", "L3 fiscal kernel by scope"), ("w449", "Results/L3/Bond_Sales.csv", "L3 bond sales"),
         ("w6d68", "Data/Extracted/sjlong.csv", "BOJ flow of funds extract")]
def path(inputs_dir, tag, rel): return os.path.join(inputs_dir, tag, FIXED[tag][1], rel)
def rows(inputs_dir, tag, rel):
    with open(path(inputs_dir, tag, rel), newline="", encoding="utf-8") as f: return list(csv.DictReader(f))
def num(s): return float(s) if s not in ("", None) else 0.0
