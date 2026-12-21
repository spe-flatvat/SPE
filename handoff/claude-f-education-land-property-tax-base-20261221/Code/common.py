"""Fixed-input registry.  Inputs are materialised as <inputs>/<tag>/<base><rel> with git show <commit>:<base><rel>."""
import os, csv
FIXED = {"wabc": ("abc6e030ae7a0d40fea0dc307afb63f356dcf345", "handoff/chatgpt-f-broadening-credit-native-20261221/"),
         "c236": ("2366f6f3f3d54a86519cf61a9d8a9a9427cc0b90", "handoff/claude-f-broadening-input-tax-research-20261221/"),
         "p2d16": ("2d168a8bc17e6879d3fa1614e0159568514729c6", "policies/"),
         "req": ("f8d35ad98a39ac99d1ada2099dd296c4bca15947", "handoff/claude-f-education-land-property-tax-base-request-20261221/")}
USED = [("req", "Request.md", "fixed request"),
        ("wabc", "Sources/2024s12n_jp.xlsx", "SNA FY2024 table 12 household final consumption by purpose (original)"),
        ("wabc", "Sources/Acquired_SHA256.txt", "Work acquisition hash ledger"),
        ("wabc", "Sources/Observations.csv", "Work/Claude observation ledger"),
        ("wabc", "Sources/Input_Sources.csv", "Work input list"),
        ("wabc", "Results/MAIN_Annual.csv", "latest Work annual state (46% case)"),
        ("wabc", "Results/MAIN_Medical_Tax.csv", "latest Work medical tax (46% case)"),
        ("wabc", "Code/Fixed_Tax_Diagnostic.csv", "fixed F/SQ identified VAT and unidentified remainder"),
        ("wabc", "Report.md", "latest Work report"),
        ("c236", "Code/f_base.py", "prior Claude f_base (reused byte-identical)"), ("c236", "Code/tax_policy.py", "prior Claude tax_policy (reused)"),
        ("c236", "Code/fulfilment.py", "prior Claude fulfilment (reused)"), ("c236", "Data/Unidentified.csv", "prior unidentified list"),
        ("c236", "Results/Medical_Summary.csv", "medical diagnostic summary (46/59 % kept, not reused for other sectors)"),
        ("c236", "Report.md", "prior Claude report"),
        ("p2d16", "FreedomPolicies.md", "formal F text")]
def path(inputs_dir, tag, rel): return os.path.join(inputs_dir, tag, FIXED[tag][1], rel)
def rows(inputs_dir, tag, rel):
    with open(path(inputs_dir, tag, rel), newline="", encoding="utf-8") as f: return list(csv.DictReader(f))
def num(s):
    try: return float(s) if s not in ("", None) else float("nan")
    except ValueError: return float("nan")
