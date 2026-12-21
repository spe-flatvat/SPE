"""Fixed-input registry.  Inputs are materialised as <inputs>/<tag>/<base><rel> with git show <commit>:<base><rel>."""
import os, csv
FIXED = {"wd3": ("d3fd482f7bd181df47cfd2523dcc5b47cea7aef5", "handoff/chatgpt-f-education-property-native-integration-20261221/"),
         "cep": ("ba794b1051ad99d0b4ab304a45a8cb5a07395426", "handoff/claude-enterprise-profit-tax-base-20261220/"),
         "c8db": ("8db247795e12df8838dc208c6c310f3f73373fc8", "handoff/claude-f-education-land-property-tax-base-20261221/"),
         "p2d16": ("2d168a8bc17e6879d3fa1614e0159568514729c6", "policies/"),
         "req": ("1eb3baf6f65ea7d2c307c437437ab84a68784ce4", "handoff/claude-f-corporate-defense-hyper-depreciation-request-20261221/")}
USED = [("req", "Request.md", "fixed request"),
        ("wd3", "Results/Annual.csv", "latest Work annual state, 6 series x 30 years"), ("wd3", "Report.md", "latest Work report"),
        ("cep", "Code/profit_bridge.py", "Claude corporate profit bridge (reused byte-identical)"), ("cep", "Interface.md", "profit bridge interface"),
        ("cep", "Report.md", "Claude enterprise profit report"), ("cep", "Data/SNA_FY2024_Corporate.csv", "SNA FY2024 NFC/FIN observed items"),
        ("cep", "Data/Fixed_Annual_Corporate_Inputs.csv", "fixed annual corporate inputs (SQ)"),
        ("c8db", "Code/tax_policy.py", "pure functions (reused)"), ("c8db", "Code/fulfilment.py", "pure functions (reused)"), ("c8db", "Code/f_base.py", "pure functions (reused)"),
        ("c8db", "Report.md", "previous Claude report"),
        ("p2d16", "FreedomPolicies.md", "formal F text"), ("p2d16", "StatusQuo.md", "formal SQ text")]
def path(inputs_dir, tag, rel): return os.path.join(inputs_dir, tag, FIXED[tag][1], rel)
def rows(inputs_dir, tag, rel):
    with open(path(inputs_dir, tag, rel), newline="", encoding="utf-8") as f: return list(csv.DictReader(f))
def num(s):
    try: return float(s) if s not in ("", None) else float("nan")
    except ValueError: return float("nan")
