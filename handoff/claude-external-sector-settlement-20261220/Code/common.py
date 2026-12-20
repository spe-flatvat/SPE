"""Fixed-input registry (inputs materialised with git archive <commit> <base>; see Reproduce.md)."""
import os, csv
FIXED = {
 "w1d3": ("c1d318cafa5c217e1036609c303048f83a4ad8ab", "handoff/chatgpt-public-social-security-funds-native-integration-20261220/"),
 "w7432": ("74329442b3a378ee588aed990150a09d5b6d5441", "handoff/chatgpt-external-financing-settlement-20261220/"),
 "w1ea9": ("1ea9af04014035880e376cb9a547fa7916b0bb74", "handoff/chatgpt-primary-income-formation-20261220/"),
 "ssd": ("4324366e84742a2d22798db6d293682bdfc50804", "handoff/"),
}
CASES = ("C1", "C2")
USED = [("w1d3", "Results/Annual_Comparison.csv", "Plus Work annual comparison (nominal GDP)")]
for c in ("C1S1", "C1S2", "C2S1", "C2S2"):
    USED += [("w1d3", f"Results/{c}/accounting_journal.csv", f"{c} sector journal"), ("w1d3", f"Results/{c}/repayments.csv", f"{c} old-claim repayments")]
for f in ("ledger", "repayments", "Balance_Sheets", "External_Recognized_Bridge", "NIIP_Observed_Opening_Plus_Model_Changes", "trade_offset"):
    USED.append(("w7432", f"Results/{f}.csv", f"predecessor external settlement: {f}"))
for f in ("Opening_IIP", "Currency_Sector_Maturity", "BOJ_Residency_Cells"):
    USED.append(("w7432", f"Data/{f}.csv", f"observed external data: {f}"))
USED += [("w1ea9", "Data/BOP_Primary_FY.csv", "MOF balance of payments primary income FY2024-25"),
         ("ssd", "claude-public-social-security-funds-20261220/Code/fin_sector.py", "reused Claude code (copy placed in Code/)")]
def path(inputs_dir, tag, rel):
    if rel.endswith("Code/fin_sector.py"): return os.path.join(os.path.dirname(os.path.abspath(__file__)), "fin_sector.py")
    return os.path.join(inputs_dir, tag, FIXED[tag][1], rel)
def rows(inputs_dir, tag, rel):
    with open(path(inputs_dir, tag, rel), newline="", encoding="utf-8") as f: return list(csv.DictReader(f))
def num(s): return float(s) if s not in ("", None) else 0.0
