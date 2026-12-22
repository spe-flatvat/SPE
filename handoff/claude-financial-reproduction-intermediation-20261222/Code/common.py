"""Fixed-input registry.  Inputs are materialised as <inputs>/<tag>/<base><rel> with git show <commit>:<base><rel>."""
import os, csv
WK = "f75c60480cac516965efca5d70b1e4f4d2217be0"
FIXED = {"req": ("b695ddb7775378ed09ba84a9f356afdeb835b57b", "handoff/claude-financial-reproduction-intermediation-request-20261222/"),
         "wf": (WK, "handoff/chatgpt-financial-underwriting-native-integration-20261221/"),
         "wfa": (WK, "handoff/chatgpt-financial-agent-native-integration-20261220/Integration/"),
         "wip": ("1bd855f51788c634fe7dff34aca7c4594e5dbb24", "handoff/chatgpt-insurance-pension-native-integration-20261220/"),
         "pc": ("1cabba44a501e5b94354a8b5b65b1ab4f6ccb38a", "handoff/claude-financial-underwriting-liquidity-20261221/"),
         "obs": ("0e3a1b1d491077f3f85e93c7fd10254aa9501a48", "handoff/claude-government-bond-market-allocation-20261220/")}
USED = [("req", "Request.md", "fixed request"),
        ("wf", "Report.md", "latest Work report"), ("wf", "Results/Bank_Annual.csv", "bank annual trace, 8 series x 2026-2055"),
        ("wf", "Results/Insurance_Annual.csv", "insurance/pension custody annual trace"),
        ("wf", "Results/Candidate_Liquidity.csv", "candidate-level shared liquidity/capital ledger"),
        ("wf", "Results/BOJ_Annual.csv", "central bank trace (automatic underwriting, new reserves)"),
        ("wf", "Results/Annual.csv", "integrated annual output (bank_free_liquidity, placements)"),
        ("wf", "Code/NativeUnderwriting.py", "Work native underwriting implementation"),
        ("wfa", "Data/BOJ_Heterogeneity_2026Q1.csv", "BOJ flow-of-funds 2026Q1 sub-sector stocks with cells"),
        ("wfa", "Data/SNA_FIN_Income_FY2024.csv", "SNA financial-corporation income FY2024 with cells"),
        ("wip", "Data/Observed_Insurance_Pension_Scope.csv", "observed insurance/pension scope"),
        ("pc", "Report.md", "previous Claude report"), ("pc", "Code/fin_underwriting.py", "previous Claude pure functions"),
        ("obs", "Results/Observed_Government_Bond_Holders_2025CY.csv", "observed government bond holders (BOJ FoF 2025CY)")]
def path(inputs_dir, tag, rel): return os.path.join(inputs_dir, tag, FIXED[tag][1], rel)
def rows(inputs_dir, tag, rel):
    with open(path(inputs_dir, tag, rel), newline="", encoding="utf-8") as f: return list(csv.DictReader(f))
def num(s):
    try: return float(s) if s not in ("", None) else None
    except ValueError: return None
