"""Fixed-input registry.  Inputs are materialised as <inputs>/<tag>/<base><rel> via git show <commit>:<base><rel>."""
import os, csv
WK = "2994516e1e3103c5297479a082464513f8ade7c8"
FIXED = {"req": ("bff664a7c59de27cd5e161fd85e80242139b8c1e", "handoff/claude-supply-capacity-policy-transmission-request-20261222/"),
         "wk": (WK, "handoff/chatgpt-real-economy-fiscal-evaluation-20261222/"),
         "cl": ("26c2314a3e07aebfa2d21a9471204cea82c2ab6e", "handoff/claude-real-gdp-fiscal-dependency-20261222/"),
         "dm": (WK, "handoff/chatgpt-common-macro-demography-labor-productivity-diagnostic-20261123/"),
         "ff": (WK, "handoff/f-foreign-quantity-20261120/"),
         "b2": (WK, "handoff/rp024-b11-2-capital-sensitivity-20261217/"),
         "b1": (WK, "handoff/rp024-b11-1-capital-evidence-20261217/"),
         "gr": (WK, "handoff/rp024-b10-3-price-nominal-real-dynamics-20261216/"),
         "ay": (WK, "handoff/chatgpt-fiscal-agent-native-integration-20261220/"),
         "ip": (WK, "handoff/chatgpt-common-investment-price-surplus-native-20261221/"),
         "ne": (WK, "handoff/rp024-b12-14-crisis-financing-integration-20261219/"),
         "ps": ("6d68061c02e6774647d1feda4aee35e91d0ce673", "handoff/chatgpt-primary-statistics-acquisition-20261219/"),
         "mn": ("ed36668086af97f1b7cb43f86f694adab86c3b32", "policies/")}
_PS = "Data/Extracted/"
USED = [("req", "Request.md", "fixed request"),
        ("wk", "Report.md", "latest Work report"), ("wk", "Results/Annual.csv", "annual output, 87 series / 2,610 series-years"),
        ("wk", "Results/Capacity_Contributions.csv", "Work log decomposition of capacity"), ("wk", "Results/Checks.csv", "Work checks"),
        ("cl", "Report.md", "previous Claude report"), ("cl", "Results/Pair_Decomposition_Annual.csv", "previous Claude pair decomposition"),
        ("dm", "SQ_Annual_Population_Labor_A_Core_GDP_2026_2055.csv", "demography/labor input (L_used, L_ratio, hours, TFP status)"),
        ("dm", "Diagnostic_Reproduce.py", "labor construction code (age-sex employment rates)"),
        ("ff", "Inputs.json", "LFS 2025 employment rates (9 bands x sex), IPSS five-year ages, sources"),
        ("b2", "Cases.json", "capital scope cases (nonhousing vs all assets)"), ("b1", "Report.md", "capital evidence report (scope of K0)"),
        ("gr", "Growth.py", "production capacity function"), ("ay", "Code/AgentYear.py", "annual fixed point"),
        ("ip", "Code/AgentYear.patch", "investment price patch"), ("ne", "Native_Entry.py", "runtime patch of capital constants"),
        ("mn", "New3linesPolicies.md", "formal N3 policy text"),
        ("ps", "Source_Ledger.csv", "primary statistics source ledger")] + \
       [("ps", _PS + f, "SNA capital account (FY2024)") for f in ("2024a3_jp.csv", "2024c1_jp.csv", "2024c2_jp.csv", "2024c3_jp.csv", "2024c4_jp.csv", "2024c5_jp.csv")]
def path(inputs_dir, tag, rel): return os.path.join(inputs_dir, tag, FIXED[tag][1], rel)
def rows(inputs_dir, tag, rel):
    with open(path(inputs_dir, tag, rel), newline="", encoding="utf-8") as f: return list(csv.DictReader(f))
def num(s):
    try: return float(s) if s not in ("", None) else None
    except ValueError: return None
