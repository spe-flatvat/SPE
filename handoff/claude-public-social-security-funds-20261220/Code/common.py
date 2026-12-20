"""Fixed-input registry (inputs materialised with git archive <commit> <base>; see Reproduce.md)."""
import os, csv
FIXED = {
 "w625": ("625aa19ce0d7d1c92629265cf95b0d16b5293553", "handoff/chatgpt-central-bank-income-remittance-native-integration-20261220/"),
 "f8cd": ("f8cd50ca471b22b30725bcf087c605a692db680b", "handoff/claude-income-formation-redistribution-20261219/"),
 "w6d68": ("6d68061c02e6774647d1feda4aee35e91d0ce673", "handoff/chatgpt-primary-statistics-acquisition-20261219/"),
 "c30a": ("30ad84939d49b1521db933be8e64b1caaa2ea5e5", "handoff/"),
}
CASES = ("C1J2", "C1J2B", "C2J2", "C2J2B")
USED = [("w625", "Results/Annual_Comparison.csv", "Work annual comparison")]
for c in CASES:
    for f in ("ledger", "Cash_Annual", "Balance_Sheets"): USED.append(("w625", f"Results/{c}/{f}.csv", f"{c} {f}"))
USED += [("f8cd", "Data/Observed_Parameter_Trace.csv", "SNA FY2024 sector accounts trace"),
         ("w6d68", "Data/Extracted/sjlong.csv", "BOJ flow of funds extract"),
         ("c30a", "claude-fiscal-agent-funds-circulation-20261220/Data/SS_Scheme_Function_FY2024_trn.csv", "MHLW social-security schemes FY2024"),
         ("c30a", "claude-fiscal-agent-funds-circulation-20261220/Data/SS_Scheme_Allocation_Shares.csv", "MHLW scheme shares"),
         ("c30a", "claude-fiscal-agent-funds-circulation-20261220/Data/SS_Scheme_Evidence_Cells.csv", "MHLW evidence cells"),
         ("c30a", "claude-fiscal-agent-funds-circulation-20261220/Data/Settings.json", "pension reserve 260.0757 (MHLW 2-1) setting"), ("c30a", "claude-fiscal-agent-funds-circulation-20261220/Report.md", "Claude funds-circulation report (pension reserve and FY2024 return)"),
         ("c30a", "claude-financial-sector-central-bank-20261220/Code/fin_sector.py", "reused Claude code (copy placed in Code/)")]
def path(inputs_dir, tag, rel):
    if rel.endswith("Code/fin_sector.py"): return os.path.join(os.path.dirname(os.path.abspath(__file__)), "fin_sector.py")
    return os.path.join(inputs_dir, tag, FIXED[tag][1], rel)
def rows(inputs_dir, tag, rel):
    with open(path(inputs_dir, tag, rel), newline="", encoding="utf-8") as f: return list(csv.DictReader(f))
def num(s): return float(s) if s not in ("", None) else 0.0
