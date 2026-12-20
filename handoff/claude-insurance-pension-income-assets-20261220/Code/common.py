"""Fixed-input registry (inputs materialised with git archive <commit> <base>; see Reproduce.md)."""
import os, csv
FIXED = {
 "f67": ("f6739ac6f204c25161b09f187c4be6e3797da504", "handoff/chatgpt-financial-sector-central-bank-native-integration-20261220/"),
 "w224": ("224d43583ea0a8601a41e9624b5acca0b27560de", "handoff/chatgpt-government-bond-market-native-integration-20261220/"),
 "w6d68": ("6d68061c02e6774647d1feda4aee35e91d0ce673", "handoff/chatgpt-primary-statistics-acquisition-20261219/"),
 "c30a": ("30ad84939d49b1521db933be8e64b1caaa2ea5e5", "handoff/"),
}
USED = []
for f in ("Sector_Book", "Sector_Coupon", "Government_Market_Annual", "Annual_Comparison", "Cumulative"):
    USED.append(("f67", f"Results/{f}.csv", f"Work {f}"))
for c in ("C1K1", "C1K3", "C2K1", "C2K3"):
    USED.append(("f67", f"Results/{c}/Balance_Sheets.csv", f"{c} Balance_Sheets")); USED.append(("f67", f"Results/{c}/Cash_Annual.csv", f"{c} Cash_Annual"))
USED += [("f67", "Data/Opening_Reclassification_K1.csv", "Work opening reclassification"),
         ("w224", "Results/C2G1/Cash_Annual.csv", "K0 reference (C2G1) cash"), ("w224", "Results/C1G1/Cash_Annual.csv", "K0 reference (C1G1) cash"),
         ("w224", "Results/C2G1/Balance_Sheets.csv", "K0 reference balance sheets"), ("w224", "Results/C1G1/Balance_Sheets.csv", "K0 reference balance sheets"),
         ("w6d68", "Data/Extracted/sjlong.csv", "BOJ flow of funds extract"),
         ("c30a", "claude-income-formation-redistribution-20261219/Data/Observed_Parameter_Trace.csv", "SNA FY2024 sector accounts trace"),
         ("c30a", "claude-fiscal-agent-funds-circulation-20261220/Data/SS_Scheme_Function_FY2024_trn.csv", "MHLW social-security schemes FY2024"),
         ("c30a", "claude-fiscal-agent-funds-circulation-20261220/Data/SS_Scheme_Allocation_Shares.csv", "MHLW scheme shares"),
         ("c30a", "claude-financial-sector-central-bank-20261220/Results/Opening_Reclassification_K1.csv", "Claude opening reclassification (30ad8493)"),
         ("c30a", "claude-financial-sector-central-bank-20261220/Code/fin_sector.py", "reused Claude code (copy placed in Code/)")]
def path(inputs_dir, tag, rel):
    if rel.endswith("Code/fin_sector.py"): return os.path.join(os.path.dirname(os.path.abspath(__file__)), "fin_sector.py")   # delivered copy is compared
    return os.path.join(inputs_dir, tag, FIXED[tag][1], rel)
def rows(inputs_dir, tag, rel):
    with open(path(inputs_dir, tag, rel), newline="", encoding="utf-8") as f: return list(csv.DictReader(f))
def num(s): return float(s) if s not in ("", None) else 0.0
