"""Fixed-input registry (inputs materialised with git archive <commit> <base>; see Reproduce.md)."""
import os, csv
FIXED = {
 "w2665": ("26659ef171cc4ba986e493c5bbc569fa2d5f2ace", "handoff/chatgpt-external-sector-native-integration-20261220/"),
 "w1d3": ("c1d318cafa5c217e1036609c303048f83a4ad8ab", "handoff/chatgpt-public-social-security-funds-native-integration-20261220/"),
 "c2de": ("2dedf55931406667993abe18b1b6af20fb385885", "handoff/claude-external-sector-settlement-20261220/"),
 "f8cd": ("f8cd50ca471b22b30725bcf087c605a692db680b", "handoff/claude-income-formation-redistribution-20261219/"),
}
USED = [("w2665", "Results/Annual_Comparison.csv", "Plus Work annual comparison, 8 cases"), ("w2665", "Results/Cumulative.csv", "Plus Work cumulative comparison"), ("w2665", "Results/Checks.csv", "Plus Work checks")]
for c in ("C1E1", "C1E2", "C2E1", "C2E2"):
    for f in ("Assigned_Claims_Annual", "Domestic_Assigned_Claim_Owners", "ROW_BOP_IIP"): USED.append(("w2665", f"Results/{c}/{f}.csv", f"{c} {f}"))
for c in ("C1S2", "C2S2"):
    for f in ("accounting_journal", "Government_Market"): USED.append(("w1d3", f"Results/{c}/{f}.csv", f"fixed E0 base {c} {f}"))
USED += [("w1d3", "Results/Annual_Comparison.csv", "fixed E0 base annual comparison"), ("c2de", "Results/E2_Settlement_Capacity.csv", "Claude external-sector settlement capacity (unpaid stock)"),
         ("f8cd", "Data/Observed_Parameter_Trace.csv", "SNA FY2024 observed parameters")]
def path(inputs_dir, tag, rel): return os.path.join(inputs_dir, tag, FIXED[tag][1], rel)
def rows(inputs_dir, tag, rel):
    with open(path(inputs_dir, tag, rel), newline="", encoding="utf-8") as f: return list(csv.DictReader(f))
def num(s):
    try: return float(s) if s not in ("", None) else float("nan")
    except ValueError: return float("nan")
