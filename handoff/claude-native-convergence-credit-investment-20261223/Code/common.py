"""Fixed-input registry. Inputs materialised as <inputs>/<tag>/<base><rel> via git show <commit>:<base><rel>."""
import os, csv
FIXED = {"req": ("f6b7e8d6dfb8989950fde5f09a51c08fea6a4297", "handoff/claude-native-convergence-credit-investment-request-20261223/"),
         "w8": ("e2046ec0dfcecdb30b1658727e81b274acef1efd", "handoff/chatgpt-operating-cash-working-capital-native-20261223/"),
         "ce": ("e03ebe49eb5227ece938e0d6482ca8ad6edf8836", "handoff/claude-operating-cash-accrual-settlement-20261223/"),
         "cw": ("1bf078516c21d283a9daa19c5da976a5f3556b49", "handoff/claude-working-capital-operating-cash-20261223/"),
         "cv": ("9d4fd7aa4cb5cbb84d455bbbf2bf6198af728ec4", "handoff/claude-row-funding-economic-validity-20261223/"),
         "w7": ("506bf48840a48e815b696f361a064cd738b83ae1", "handoff/chatgpt-corporate-funding-plan-native-20261223/"),
         "w6": ("81ee12e2b4892bb6fef81c2ee1ce973ad9e6e732", "handoff/chatgpt-fiscal-agent-native-integration-20261220/")}
CODE_CV = ["check_inputs", "fundalloc", "expect", "plan", "intl", "tests_prev", "tests_plan", "tests_intl", "extacct", "tests_ext", "rowfund", "tests_row", "contract", "tests_contract"]
CODE_CW = ["workingcap", "tests_wc"]
CODE_CE = ["opcash", "tests_oc"]
W8 = ["Report.md", "Interface.md", "Reproduce.md", "Code/Native.patch", "Code/Local_Polish.patch", "Code/Polish.py", "Code/StagedNFC.py", "Code/Cases.csv", "Logs/WC_SQ_Initial_Nonconvergence.log", "Logs/WC_SQ_Local_Nonconvergence.log", "Logs/WC_SQ_Local_Polish.log", "Logs/WC_SQ_First.log",
      "Logs/Diagnostic_Repeat.log", "Logs/Initial.log", "Results/Annual.csv", "Results/Checks.csv", "Results/Evidence.csv", "Results/Execution.csv", "Results/Iterations_2041.csv", "Results/SQ_Initial_Accepted_Prefix.csv", "Results/SQ_Initial_Rejected_2042.csv"]
USED = [("req", "Request.md", "fixed request"), ("ce", "Report.md", "previous Claude report"), ("ce", "Interface.md", "previous Claude interface"), ("ce", "Results/Correction_Notice.csv", "maintained correction 1.93 -> 1.93e-14")] + \
       [(t, f"Code/{n}.py", "reused code (copied byte-identical)") for t, L in (("cv", CODE_CV), ("cw", CODE_CW), ("ce", CODE_CE)) for n in L] + \
       [("w8", r, "latest Work fixed original") for r in W8] + \
       [("w7", "Results/Corporate_Funding_Ledger.csv", "previous Work funding ledger (CP_SQ converged reference)"), ("w6", "Code/AgentYear.py", "predeclared TOL = 1e-8 and annual solver source")]
def path(inputs_dir, tag, rel): return os.path.join(inputs_dir, tag, FIXED[tag][1], rel)
def rows(inputs_dir, tag, rel):
    with open(path(inputs_dir, tag, rel), newline="", encoding="utf-8") as f: return list(csv.DictReader(f))
def num(s):
    try: return float(s) if s not in ("", None, "nan") else None
    except ValueError: return None
