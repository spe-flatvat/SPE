"""Fixed-input registry.  Inputs are materialised as <inputs>/<tag>/<base><rel> with git show <commit>:<base><rel>."""
import os, csv
FIXED = {"req": ("6a33d2173e8ca095a76319fa4925afbd1b34326f", "handoff/claude-common-investment-price-government-surplus-request-20261221/"),
         "wk": ("9a27b13adbb5d5e05df5a070a74ea1f110dcdd00", "handoff/chatgpt-common-transmission-counterfactual-20261221/"),
         "ptx": ("86202aa525d10a58f7897aa39e213b4dd762fae4", "handoff/chatgpt-common-personal-tax-n3-integration-20261221/"),
         "ctr": ("cd0f4288053599768539baf806717a33039c33c8", "handoff/claude-n3-economic-fiscal-transmission-20261221/")}
USED = [("req", "Request.md", "fixed request"),
        ("wk", "Report.md", "latest Work report"), ("wk", "Settings.json", "CF settings"), ("wk", "Code/AgentYear.patch", "diagnostic hook: formation conversion in the native year"),
        ("wk", "Results/Demand_Supply.csv", "demand/supply, price, capital, investment ledger (9 series)"), ("wk", "Results/Annual.csv", "annual state, 27 series x 30 years"),
        ("wk", "Results/Effects_Annual.csv", "Work-reported differences"), ("wk", "Results/Fiscal_Bridge.csv", "consolidated fiscal ledger"),
        ("wk", "Results/Fiscal_Scopes.csv", "fiscal ledger by scope (CENTRAL/LOCAL/SOCIAL_SECURITY)"), ("wk", "Results/Fiscal_N3_BOTH_minus_PERSONAL.csv", "Work fiscal difference"),
        ("ptx", "Results/Cash_Reconciliation.csv", "sector cash reconciliation (prior Work)"),
        ("ctr", "Report.md", "previous Claude report"), ("ctr", "Interface.md", "previous Claude interface")]
def path(inputs_dir, tag, rel): return os.path.join(inputs_dir, tag, FIXED[tag][1], rel)
def rows(inputs_dir, tag, rel):
    with open(path(inputs_dir, tag, rel), newline="", encoding="utf-8") as f: return list(csv.DictReader(f))
def num(s):
    try: return float(s) if s not in ("", None) else float("nan")
    except ValueError: return float("nan")
