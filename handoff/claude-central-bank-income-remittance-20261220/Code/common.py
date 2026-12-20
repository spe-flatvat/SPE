"""Fixed-input registry (inputs materialised with git archive <commit> <base>; see Reproduce.md)."""
import os, csv
FIXED = {
 "fa1": ("fa1bacd41704d41c20236cadc39c82ddbd4c8896", "handoff/chatgpt-insurance-pension-native-integration-20261220/"),
 "f67": ("f6739ac6f204c25161b09f187c4be6e3797da504", "handoff/chatgpt-financial-sector-central-bank-native-integration-20261220/"),
 "w6d68": ("6d68061c02e6774647d1feda4aee35e91d0ce673", "handoff/chatgpt-primary-statistics-acquisition-20261219/"),
 "c30a": ("30ad84939d49b1521db933be8e64b1caaa2ea5e5", "handoff/"),
}
USED = []
for f in ("Sector_Book", "Sector_Coupons", "Annual_Comparison", "Government_Market", "Fiscal_Scope"):
    USED.append(("fa1", f"Results/{f}.csv", f"Work {f}"))
for c in ("C1P2", "C2P2"):
    USED.append(("fa1", f"Results/{c}/Cash_Annual.csv", f"{c} Cash_Annual")); USED.append(("fa1", f"Results/{c}/Balance_Sheets.csv", f"{c} Balance_Sheets"))
USED += [("f67", "Data/Opening_Reclassification_K1.csv", "Work opening reclassification"), ("f67", "Data/Unresolved_Scope.csv", "Work unresolved scope ledger"),
         ("f67", "Results/C2K3/Credit_Annual.csv", "Work credit-engine reserve proxy"), ("f67", "Results/C1K3/Credit_Annual.csv", "Work credit-engine reserve proxy"),
         ("w6d68", "Data/Extracted/sjlong.csv", "BOJ flow of funds extract"),
         ("c30a", "claude-financial-sector-central-bank-20261220/Results/Opening_Reclassification_K1.csv", "Claude opening reclassification (30ad8493)"),
         ("c30a", "claude-financial-sector-central-bank-20261220/Data/Hand_Vectors.json", "Claude earlier hand vectors"),
         ("c30a", "claude-financial-sector-central-bank-20261220/Code/fin_sector.py", "reused Claude code (copy placed in Code/)")]
def path(inputs_dir, tag, rel):
    if rel.endswith("Code/fin_sector.py"): return os.path.join(os.path.dirname(os.path.abspath(__file__)), "fin_sector.py")
    return os.path.join(inputs_dir, tag, FIXED[tag][1], rel)
def rows(inputs_dir, tag, rel):
    with open(path(inputs_dir, tag, rel), newline="", encoding="utf-8") as f: return list(csv.DictReader(f))
def num(s): return float(s) if s not in ("", None) else 0.0
