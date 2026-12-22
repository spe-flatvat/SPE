"""Fixed-input registry.  Inputs are materialised as <inputs>/<tag>/<base><rel> with git show <commit>:<base><rel>."""
import os, csv
WK = "b51ac447e15cbb99a181ce21aaf71050e6af3873"
FIXED = {"req": ("8d5b2c62655a11ee837ae33e463bcb8c7295bb06", "handoff/claude-real-gdp-fiscal-dependency-request-20261222/"),
         "wk": (WK, "handoff/chatgpt-bank-income-credit-feedback-20261222/"),
         "wg": (WK, "handoff/rp024-b10-3-price-nominal-real-dynamics-20261216/"),
         "wa": (WK, "handoff/chatgpt-fiscal-agent-native-integration-20261220/"),
         "wn": (WK, "handoff/rp024-b12-14-crisis-financing-integration-20261219/"),
         "wi": (WK, "handoff/chatgpt-common-investment-price-surplus-native-20261221/"),
         "pc": ("954b672014f19d3817e0ce90e3557cfd19d8fbae", "handoff/claude-bank-income-reproduction-20261222/")}
USED = [("req", "Request.md", "fixed request"), ("wk", "Report.md", "latest Work report"),
        ("wk", "Results/Annual.csv", "annual output of 83 series (2490 series-years)"), ("wk", "Results/Effects_2055.csv", "2055 effects of R1/R2 vs fixed OFF"),
        ("wk", "Results/Fiscal_Annual.csv", "general-government fiscal annual (720 rows)"),
        ("wn", "Native_Entry.py", "runtime patch of Growth.py constants (initial capital 2.8388x580, depreciation 0.0779)"),
        ("wi", "Code/AgentYear.patch", "investment-price patch (capacity/depreciation/repricing lines)"),
        ("wg", "Growth.py", "production capacity function (capacity formula, capital roll)"),
        ("wa", "Code/AgentYear.py", "annual fixed point: real GDP = min(capacity, latent demand / deflator)"),
        ("pc", "Report.md", "previous Claude report")]
def path(inputs_dir, tag, rel): return os.path.join(inputs_dir, tag, FIXED[tag][1], rel)
def rows(inputs_dir, tag, rel):
    with open(path(inputs_dir, tag, rel), newline="", encoding="utf-8") as f: return list(csv.DictReader(f))
def num(s):
    try: return float(s) if s not in ("", None) else None
    except ValueError: return None
