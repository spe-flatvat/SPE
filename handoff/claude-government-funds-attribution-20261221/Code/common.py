"""Fixed-input registry.  Inputs are materialised as <inputs>/<tag>/<base><rel> with git show <commit>:<base><rel>."""
import os, csv
FIXED = {"req": ("08bb6f6f2a5a1b7d821dd5310be21cc72c06a9b2", "handoff/claude-government-funds-attribution-request-20261221/"),
         "wk": ("8f13f9df15696fae5a1f90ae2dd3759dfcf1ea36", "handoff/chatgpt-common-investment-price-surplus-native-20261221/"),
         "sna": ("6d68061c02e6774647d1feda4aee35e91d0ce673", "handoff/chatgpt-primary-statistics-acquisition-20261219/"),
         "cl": ("54d1086552afe859d4c224bd845e13547892cfb9", "handoff/claude-common-investment-price-surplus-20261221/")}
USED = [("req", "Request.md", "fixed request"), ("wk", "Report.md", "latest Work report"), ("wk", "Sources/Register.csv", "Work source register"),
        ("wk", "Results/Fiscal_Scopes.csv", "fiscal ledger by scope, 4 series"), ("wk", "Results/Fiscal_Cash_GOV.csv", "GOV account cash and deposits"),
        ("wk", "Results/Surplus_Attribution.csv", "Work surplus vs GOV deposit attribution"), ("wk", "Results/Fiscal_Effect_By_Scope.csv", "Work fixed difference by scope"),
        ("sna", "Data/Extracted/2024ss3_jp.csv", "SNA 2024 general government breakdown, stocks at calendar year end (central/local/social security)"),
        ("sna", "Data/Extracted/sjlong.csv", "Bank of Japan flow of funds, general government"),
        ("cl", "Report.md", "previous Claude report"), ("cl", "Code/invest_surplus.py", "previous Claude pure functions (SurplusFund)")]
def path(inputs_dir, tag, rel): return os.path.join(inputs_dir, tag, FIXED[tag][1], rel)
def rows(inputs_dir, tag, rel):
    with open(path(inputs_dir, tag, rel), newline="", encoding="utf-8") as f: return list(csv.DictReader(f))
def num(s):
    try: return float(s) if s not in ("", None) else float("nan")
    except ValueError: return float("nan")
