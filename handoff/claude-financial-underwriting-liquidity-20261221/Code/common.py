"""Fixed-input registry.  Inputs are materialised as <inputs>/<tag>/<base><rel> with git show <commit>:<base><rel>."""
import os, csv
W = "1bd855f51788c634fe7dff34aca7c4594e5dbb24"
FIXED = {"req": ("9623ea29f9fb7a8dc045fc1a685ccc326fa64da5", "handoff/claude-financial-underwriting-liquidity-request-20261221/"),
         "wk": (W, "handoff/chatgpt-government-capital-native-integration-20261221/"),
         "wbm": (W, "handoff/chatgpt-government-bond-market-native-integration-20261220/"),
         "wip": (W, "handoff/chatgpt-insurance-pension-native-integration-20261220/"),
         "wbl": (W, "handoff/chatgpt-bank-central-bank-liquidity-native-integration-20261220/"),
         "pc": ("c9076f28a6e20555a2c06a35473629e86409e324", "handoff/claude-social-benefits-nonmarket-government-capital-20261221/"),
         "b16": ("548623a1661add542f991f569b8e2e7f4aa84a49", "handoff/claude-rp024-b12-16-fiscal-cap-discontinuity-20261219/"),
         "obs": ("0e3a1b1d491077f3f85e93c7fd10254aa9501a48", "handoff/claude-government-bond-market-allocation-20261220/")}
USED = [("req", "Request.md", "fixed request"),
        ("wk", "Report.md", "latest Work report"), ("wk", "Results/Fiscal_Cap_Annual.csv", "annual central issuance/underwriting ledger (10 series, 2026-2055)"),
        ("wk", "Results/Prior_SQ_Cap_Decomposition.csv", "Work's prior-SQ cap decomposition"),
        ("wbm", "Code/gov_bond_market.py", "bond market allocation functions"), ("wbm", "Code/credit_choice.py", "shared-capacity allocation (LIQ_MIN, LEAK, K_MIN)"),
        ("wbm", "Interface.md", "bond market connection spec"),
        ("wip", "Interface.md", "insurance/pension connection spec"), ("wip", "Data/Observed_Insurance_Pension_Scope.csv", "observed insurance/pension scope (FoF 2025FY, SNA FY2024)"),
        ("wbl", "Code/claude_cb_liquidity.py", "bank liquidity functions"), ("wbl", "Data/Sources.md", "institutional/statistical classification of bank liquidity inputs"),
        ("pc", "Report.md", "previous Claude report (debt gap decomposition)"),
        ("b16", "Report.md", "B12-16 fiscal-cap discontinuity report"),
        ("obs", "Results/Observed_Government_Bond_Holders_2025CY.csv", "observed government bond holders (BOJ FoF 2025CY)")]
def path(inputs_dir, tag, rel): return os.path.join(inputs_dir, tag, FIXED[tag][1], rel)
def rows(inputs_dir, tag, rel):
    with open(path(inputs_dir, tag, rel), newline="", encoding="utf-8") as f: return list(csv.DictReader(f))
def num(s):
    try: return float(s) if s not in ("", None) else float("nan")
    except ValueError: return float("nan")
