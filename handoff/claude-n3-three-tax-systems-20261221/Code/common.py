"""Fixed-input registry.  Inputs are materialised as <inputs>/<tag>/<base><rel> with git show <commit>:<base><rel>."""
import os, csv
FIXED = {"req": ("0d837a511451179b199fa2b80ca986e5cbdb8289", "handoff/claude-n3-three-tax-systems-request-20261221/"),
         "wk": ("4960804e9e0aeae5214c5362e6540e3b0b181e25", "handoff/chatgpt-common-corporate-tax-f-measures-20261221/"),
         "pol": ("ed36668086af97f1b7cb43f86f694adab86c3b32", "policies/"),
         "sna": ("6d68061c02e6774647d1feda4aee35e91d0ce673", "handoff/chatgpt-primary-statistics-acquisition-20261219/"),
         "inc": ("f8cd50ca471b22b30725bcf087c605a692db680b", "handoff/claude-income-formation-redistribution-20261219/"),
         "ctp": ("759be74940a11faf7210f672d655cc7bd72d7f4f", "handoff/claude-common-tax-policy-integration-20261221/")}
USED = [("req", "Request.md", "fixed request"),
        ("wk", "Results/Annual.csv", "latest Work annual state (SQ/F/N3 and others, 2026-2055)"), ("wk", "Report.md", "latest Work report"),
        ("pol", "New3linesPolicies.md", "formal N3 text"), ("pol", "StatusQuo.md", "formal SQ text"),
        ("sna", "Data/Extracted/2024i5_jp.csv", "SNA FY2024 household institutional-sector accounts (cell-level)"),
        ("inc", "Data/Observed_Baseline_Accounts_FY2024.csv", "Claude income-formation observed baseline"), ("inc", "Interface.md", "income-formation interface"),
        ("ctp", "Interface.md", "common tax-source interface"), ("ctp", "Code/tax_policy.py", "common tax pure functions (reference)")]
def path(inputs_dir, tag, rel): return os.path.join(inputs_dir, tag, FIXED[tag][1], rel)
def rows(inputs_dir, tag, rel):
    with open(path(inputs_dir, tag, rel), newline="", encoding="utf-8") as f: return list(csv.DictReader(f))
def num(s):
    try: return float(s) if s not in ("", None) else float("nan")
    except ValueError: return float("nan")
