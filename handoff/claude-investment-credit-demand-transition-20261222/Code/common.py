"""Fixed-input registry. Inputs materialised as <inputs>/<tag>/<base><rel> via git show <commit>:<base><rel>."""
import os, csv
WK = "4233654f0da66d80c72b0d9887096e0020817c34"
FIXED = {"req": ("f6a24ee72f873afce4ea4403221653ae0b93955a", "handoff/claude-investment-credit-demand-transition-request-20261222/"),
         "wk": (WK, "handoff/chatgpt-capital-scope-native-integration-20261222/"),
         "fa": (WK, "handoff/chatgpt-financial-agent-native-integration-20261220/Integration/Code/"),
         "dc": (WK, "handoff/chatgpt-cross-agent-discontinuity-diagnostic-20261220/Code/"),
         "ay": (WK, "handoff/chatgpt-fiscal-agent-native-integration-20261220/Code/"),
         "bi": ("b51ac447e15cbb99a181ce21aaf71050e6af3873", "handoff/chatgpt-bank-income-credit-feedback-20261222/"),
         "cl": ("aacc74179b8fdba8f5d251d048cb9c53d161914e", "handoff/claude-supply-capacity-policy-transmission-20261222/")}
USED = [("req", "Request.md", "fixed request"), ("wk", "Report.md", "latest Work report"), ("wk", "Interface.md", "Work capital-scope interface"),
        ("wk", "Results/Annual.csv", "95 series / 2,850 series-years"), ("wk", "Results/Native_Annual.csv", "8 native ON-1/ON-2 series, 102 columns"),
        ("wk", "Results/ON1_N3_2041_Trace.csv", "2039-2043 fund/credit trace of ON-1 N3 replacement 100%"),
        ("wk", "Results/Checks.csv", "Work checks"), ("wk", "Results/Completion.csv", "Work completion"),
        ("wk", "Code/AgentYear.patch", "capital-scope patch"), ("wk", "Code/CapitalScope.py", "capital-scope module"),
        ("fa", "fin_credit.py", "bank credit screen / repayment rule"), ("fa", "NativeCredit.py", "credit control iteration"),
        ("fa", "AgentYear.patch", "NFC cash/credit wiring (avail_n, credit_request_nfc, credit_funds_nfc)"),
        ("dc", "AgentYear.patch", "D_* diagnostic columns"), ("ay", "AgentYear.py", "annual fixed point"),
        ("bi", "Results/Credit_Annual.csv", "credit state for OFF/R1/R2 series (arrears reference)"),
        ("cl", "Report.md", "previous Claude report")]
def path(inputs_dir, tag, rel): return os.path.join(inputs_dir, tag, FIXED[tag][1], rel)
def rows(inputs_dir, tag, rel):
    with open(path(inputs_dir, tag, rel), newline="", encoding="utf-8") as f: return list(csv.DictReader(f))
def num(s):
    try: return float(s) if s not in ("", None) else None
    except ValueError: return None
