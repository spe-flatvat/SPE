"""Fixed-input registry. Inputs materialised as <inputs>/<tag>/<base><rel> via git show <commit>:<base><rel>."""
import os, csv
LATEST = "29c2e60d4d45992a995a09b906f81654eedd4a6c"
FIXED = {"req": ("d0d2de36b557ca0f1d6198c202275e50514df5eb", "handoff/claude-social-security-institutional-allocation-request-20261223/"),
         "w11": (LATEST, "handoff/chatgpt-row-income-payment-capacity-native-20261223/"),
         "ps": (LATEST, "handoff/chatgpt-public-social-security-funds-native-integration-20261220/"),
         "tc": (LATEST, "handoff/chatgpt-trade-credit-native-policy-comparison-20261220/"),
         "cr": ("a7fe745c079f23a93c91f368a4020491e8e10979", "handoff/claude-row-income-payment-capacity-20261223/")}
CODE_CR = ["check_inputs", "fundalloc", "expect", "plan", "intl", "tests_prev", "tests_plan", "tests_intl", "extacct", "tests_ext", "rowfund", "tests_row", "contract", "tests_contract", "workingcap", "tests_wc", "opcash", "tests_oc", "convdiag", "tests_cd", "alloc", "tests_al", "rowcap", "tests_rc"]
TX = ["AUD_RBOTH", "AUD_RF", "AUD_RN3", "AUD_RRF", "AUD_RRN3", "AUD_RRSQ", "AUD_RSQ", "RAUDIT", "RBOTH", "RF", "RKIND", "RN3", "RR08", "RR09", "RRBOTH", "RREPEAT", "RRF", "RRN3", "RRSQ", "RSQ"]
USED = [("req", "Request.md", "fixed request"), ("cr", "Report.md", "previous Claude report"), ("cr", "Results/Correction_Notice.csv", "maintained correction 1.93 -> 1.93e-14")] + \
       [("cr", f"Code/{n}.py", "reused code (copied byte-identical)") for n in CODE_CR] + \
       [("w11", r, "latest Work fixed original") for r in ["Report.md", "Interface.md", "Code/AgentYear.patch", "Results/Run_Execution.csv", "Logs/Initial_RRSQ.log", "Logs/Initial_RKIND.log"] + [f"Results/Transactions/{t}.csv" for t in TX]] + \
       [("ps", r, "predecessor social-security Work (fixed original)") for r in ["Code/NativeSS.py", "Code/ss_funds.py", "Data/SS_Scheme_Allocation_Shares.csv", "Data/Work_vs_Observed_FY2024_2027.csv", "Results/C1S2/Public_SS_Annual.csv", "Results/C1S2/Unidentified_Scheme_Transactions.csv", "Report.md"]] + \
       [("tc", r, "earlier rejection handling") for r in ["Code/WedgeSolve.py", "Logs/C2_Native.log"]]
def path(inputs_dir, tag, rel): return os.path.join(inputs_dir, tag, FIXED[tag][1], rel)
def rows(inputs_dir, tag, rel):
    with open(path(inputs_dir, tag, rel), newline="", encoding="utf-8") as f: return list(csv.DictReader(f))
