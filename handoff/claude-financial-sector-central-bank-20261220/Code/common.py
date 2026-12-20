"""Fixed-input registry (inputs materialised with git archive <commit> <base>; see Reproduce.md)."""
import os, csv
FIXED = {
 "w224": ("224d43583ea0a8601a41e9624b5acca0b27560de", "handoff/chatgpt-government-bond-market-native-integration-20261220/"),
 "w6d68": ("6d68061c02e6774647d1feda4aee35e91d0ce673", "handoff/chatgpt-primary-statistics-acquisition-20261219/"),
 "c0e3": ("0e3a1b1d491077f3f85e93c7fd10254aa9501a48", "handoff/claude-government-bond-market-allocation-20261220/"),
}
USED = []
for f in ("Government_Market_Annual", "Annual_Comparison", "Fiscal_Scope", "Government_Cash_Attribution", "Shared_Capacity", "Cumulative"):
    USED.append(("w224", f"Results/{f}.csv", f"Work {f}"))
for c in ("C1G1", "C1G2", "C2G1", "C2G2"):
    for f in ("Balance_Sheets", "Government_Bond_Entries", "Credit_Annual"): USED.append(("w224", f"Results/{c}/{f}.csv", f"{c} {f}"))
USED += [("w6d68", "Data/Extracted/sjlong.csv", "BOJ flow of funds extract"),
         ("c0e3", "Code/credit_choice.py", "reused Claude code (copy placed in Code/)"), ("c0e3", "Code/gov_bond_market.py", "reused Claude code (copy placed in Code/)")]
def path(inputs_dir, tag, rel):
    if tag == "c0e3": return os.path.join(os.path.dirname(os.path.abspath(__file__)), os.path.basename(rel))   # the delivered copy is what is compared
    return os.path.join(inputs_dir, tag, FIXED[tag][1], rel)
def rows(inputs_dir, tag, rel):
    with open(path(inputs_dir, tag, rel), newline="", encoding="utf-8") as f: return list(csv.DictReader(f))
def num(s): return float(s) if s not in ("", None) else 0.0
