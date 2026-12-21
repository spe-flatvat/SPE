"""Fixed-input registry.  Inputs are materialised as <inputs>/<tag>/<base><rel> with git show <commit>:<base><rel>."""
import os, csv
FIXED = {"w989": ("989a56b7bee9ce656465adbc649eea965fa7bf22", "handoff/chatgpt-f-tax-base-refund-native-integration-20261221/"),
         "c759": ("759be74940a11faf7210f672d655cc7bd72d7f4f", "handoff/claude-common-tax-policy-integration-20261221/"),
         "p2d16": ("2d168a8bc17e6879d3fa1614e0159568514729c6", "policies/"),
         "req": ("e63c9218256f4b1800d252f24afdd8e2aa86a75d", "handoff/claude-f-broadening-input-tax-research-request-20261221/"),
         "s6d68": ("6d68061c02e6774647d1feda4aee35e91d0ce673", "handoff/chatgpt-primary-statistics-acquisition-20261219/Data/Extracted/")}
USED = [("req", "Request.md", "fixed request"),
        ("w989", "Report.md", "latest Work report"), ("w989", "Inputs.md", "latest Work input list"),
        ("w989", "Results/Medical_Tax.csv", "Work medical broadening diagnostic (base, tax, cash)"),
        ("w989", "Results/Annual.csv", "Work annual state"),
        ("w989", "Code/Fixed_Tax_Diagnostic.csv", "Work fixed F/SQ tax diagnostic (delta vs SQ)"),
        ("w989", "Code/FBroadening.py", "Work FBroadening code (reference)"),
        ("c759", "Code/tax_policy.py", "prior Claude tax-policy pure functions (reused byte-identical)"),
        ("c759", "Code/fulfilment.py", "prior Claude fulfilment functions (reused byte-identical)"),
        ("c759", "Interface.md", "prior Claude interface"), ("c759", "Report.md", "prior Claude report"),
        ("p2d16", "FreedomPolicies.md", "formal F text"),
        ("s6d68", "2024i4_jp.csv", "SNA FY2024 general government account")]
def path(inputs_dir, tag, rel): return os.path.join(inputs_dir, tag, FIXED[tag][1], rel)
def rows(inputs_dir, tag, rel):
    with open(path(inputs_dir, tag, rel), newline="", encoding="utf-8") as f: return list(csv.DictReader(f))
def num(s):
    try: return float(s) if s not in ("", None) else float("nan")
    except ValueError: return float("nan")
