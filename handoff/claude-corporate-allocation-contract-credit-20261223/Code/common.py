"""Fixed-input registry. Inputs materialised as <inputs>/<tag>/<base><rel> via git show <commit>:<base><rel>."""
import os, csv
FIXED = {"req": ("e37e5002c25f6e357f9acd3dabf64e28d70fba7a", "handoff/claude-corporate-allocation-contract-credit-request-20261223/"),
         "w9": ("75a59408ed58b0b492ee4b2b83de52afb68eec96", "handoff/chatgpt-native-convergence-credit-investment-20261223/"),
         "cn": ("8a1cc21850d76c5e114eb4a0c9ead1ff16f25712", "handoff/claude-native-convergence-credit-investment-20261223/"),
         "ce": ("e03ebe49eb5227ece938e0d6482ca8ad6edf8836", "handoff/claude-operating-cash-accrual-settlement-20261223/"),
         "cw": ("1bf078516c21d283a9daa19c5da976a5f3556b49", "handoff/claude-working-capital-operating-cash-20261223/"),
         "cv": ("9d4fd7aa4cb5cbb84d455bbbf2bf6198af728ec4", "handoff/claude-row-funding-economic-validity-20261223/"),
         "w7": ("506bf48840a48e815b696f361a064cd738b83ae1", "handoff/chatgpt-corporate-funding-plan-native-20261223/")}
CODE_CV = ["check_inputs", "fundalloc", "expect", "plan", "intl", "tests_prev", "tests_plan", "tests_intl", "extacct", "tests_ext", "rowfund", "tests_row", "contract", "tests_contract"]
CODE_CW = ["workingcap", "tests_wc"]; CODE_CE = ["opcash", "tests_oc"]; CODE_CN = ["convdiag", "tests_cd"]
OPENINGS = ["N3_1_2041", "N3_08_2041", "N3_09_2041", "N3_REPEAT_2041", "N3_REPEAT_2042", "N3_REPEAT_2044", "N3_KIND_2041", "N3_KIND_2042", "N3_KIND_2044", "SQ_OFF_2041", "SQ_OFF_2042", "SQ_DIAG_2041", "SQ_DIAG_2042", "SQ_SAME_OPEN_2042"]
W9 = ["Report.md", "Interface.md", "Reproduce.md", "Code/AgentYear.patch", "Code/ConvergenceTrace.py", "Results/Allocation_Shadow.csv", "Results/Candidates.csv", "Results/Mechanism.csv", "Results/Jacobian_Summary.csv", "Results/Accepted_And_Stalled.csv", "Results/Probe_Active.csv", "Results/Four_Policy_Fixed_Paths.csv", "Results/Execution.csv", "Results/Native_Checks.csv",
      "Results/N3_1_Annual.csv", "Results/N3_08_Annual.csv", "Results/N3_09_Annual.csv", "Results/N3_REPEAT_Annual.csv", "Results/N3_KIND_Annual.csv", "Results/SQ_OFF_Annual.csv"] + [f"Results/{o}_Opening.json" for o in OPENINGS]
USED = [("req", "Request.md", "fixed request"), ("cn", "Report.md", "previous Claude report"), ("cn", "Interface.md", "previous Claude interface"), ("cn", "Results/Correction_Notice.csv", "maintained correction 1.93 -> 1.93e-14")] + \
       [(t, f"Code/{n}.py", "reused code (copied byte-identical)") for t, L in (("cv", CODE_CV), ("cw", CODE_CW), ("ce", CODE_CE), ("cn", CODE_CN)) for n in L] + [("w9", r, "latest Work fixed original") for r in W9]
def path(inputs_dir, tag, rel): return os.path.join(inputs_dir, tag, FIXED[tag][1], rel)
def rows(inputs_dir, tag, rel):
    with open(path(inputs_dir, tag, rel), newline="", encoding="utf-8") as f: return list(csv.DictReader(f))
