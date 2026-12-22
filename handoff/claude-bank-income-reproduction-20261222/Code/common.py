"""Fixed-input registry.  Inputs are materialised as <inputs>/<tag>/<base><rel> with git show <commit>:<base><rel>."""
import os, csv
WK = "aed0751160b38b6729cdcc2b282e4a35cae2b73c"
FIXED = {"req": ("d8290c6fdd3e173a4191a3e588322739934c3ed8", "handoff/claude-bank-income-reproduction-request-20261222/"),
         "wr": (WK, "handoff/chatgpt-financial-reproduction-native-integration-20261222/"),
         "wfa": (WK, "handoff/chatgpt-financial-agent-native-integration-20261220/Integration/"),
         "wip": ("1bd855f51788c634fe7dff34aca7c4594e5dbb24", "handoff/chatgpt-insurance-pension-native-integration-20261220/"),
         "pc": ("514dffd2b7ae310b378c1a5dd9cec28baea759e1", "handoff/claude-financial-reproduction-intermediation-20261222/")}
USED = [("req", "Request.md", "fixed request"), ("wr", "Report.md", "latest Work report"),
        ("wr", "Results/Financial_Reproduction_Annual.csv", "bank/FIN reproduction annual trace (8 series)"),
        ("wr", "Results/Consolidated_FIN_Profit.csv", "consolidated FIN profit chain"),
        ("wr", "Results/Credit_Annual.csv", "bank credit annual trace incl. incremental loan stock"),
        ("wr", "Results/Reserve_Cash_Ledger.csv", "reserve proxy cash ledger by counterparty"),
        ("wr", "Results/Insurance_Pool.csv", "insurer custody pool trace"),
        ("wr", "Results/Candidate_Competition_2044_2048.csv", "candidate competition 2044-2048"),
        ("wfa", "Data/BOJ_Heterogeneity_2026Q1.csv", "BOJ flow of funds 2026Q1 sub-sector stocks with cells"),
        ("wfa", "Data/SNA_FIN_Income_FY2024.csv", "SNA financial-corporation income FY2024 with cells"),
        ("wfa", "Code/NativeCredit.py", "Work native credit wrapper (rate settings)"), ("wfa", "Code/fin_credit.py", "Work bank credit function (interest, retention, dividends)"),
        ("wip", "Data/Observed_Insurance_Pension_Scope.csv", "observed insurance/pension scope"),
        ("pc", "Report.md", "previous Claude report"), ("pc", "Code/fin_reproduction.py", "previous Claude pure functions")]
def path(inputs_dir, tag, rel): return os.path.join(inputs_dir, tag, FIXED[tag][1], rel)
def rows(inputs_dir, tag, rel):
    with open(path(inputs_dir, tag, rel), newline="", encoding="utf-8") as f: return list(csv.DictReader(f))
def num(s):
    try: return float(s) if s not in ("", None) else None
    except ValueError: return None
