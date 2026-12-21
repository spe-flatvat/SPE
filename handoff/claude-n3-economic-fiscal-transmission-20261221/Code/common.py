"""Fixed-input registry.  Inputs are materialised as <inputs>/<tag>/<base><rel> with git show <commit>:<base><rel>."""
import os, csv
W = "handoff/chatgpt-common-personal-tax-n3-integration-20261221/"
FIXED = {"req": ("9fcef1895bb5e0ab53bda25636fdd1d5ad9e7eea", "handoff/claude-n3-economic-fiscal-transmission-diagnostic-request-20261221/"),
         "wk": ("86202aa525d10a58f7897aa39e213b4dd762fae4", W),
         "c3": ("204fd07f7fef144dd237e46ff573306aa9b0d80e", "handoff/claude-n3-three-tax-systems-20261221/")}
USED = [("req", "Request.md", "fixed request"),
        ("wk", "Report.md", "latest Work report"), ("wk", "Results/Annual.csv", "annual state, 22 series x 30 years"), ("wk", "Results/Effects_Annual.csv", "Work-reported differences vs comparator"),
        ("wk", "Results/Convergence.csv", "solver branch (CAPACITY/DEMAND) and residuals"), ("wk", "Results/Cash_Reconciliation.csv", "sector cash/accrual reconciliation"),
        ("wk", "Results/Personal_Tax.csv", "personal tax accrual/cash/arrears and N3 bases"), ("wk", "Results/Personal_Income.csv", "identified personal income items"),
        ("wk", "Results/Policy_Decisions.csv", "price factor and VAT decisions"), ("wk", "Results/Unidentified.csv", "Work unidentified ledger"),
        ("c3", "Report.md", "Claude three-tax report"), ("c3", "Results/N3_Summary.csv", "Claude static diagnostic summary"), ("c3", "Interface.md", "Claude three-tax interface")]
def path(inputs_dir, tag, rel): return os.path.join(inputs_dir, tag, FIXED[tag][1], rel)
def rows(inputs_dir, tag, rel):
    with open(path(inputs_dir, tag, rel), newline="", encoding="utf-8") as f: return list(csv.DictReader(f))
def num(s):
    try: return float(s) if s not in ("", None) else float("nan")
    except ValueError: return float("nan")
