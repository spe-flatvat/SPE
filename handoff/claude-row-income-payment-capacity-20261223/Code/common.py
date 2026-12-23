"""Fixed-input registry. Inputs materialised as <inputs>/<tag>/<base><rel> via git show <commit>:<base><rel>."""
import os, csv
FIXED = {"req": ("e657998bf927bbbac323bf7d225efce00dd0b116", "handoff/claude-row-income-payment-capacity-request-20261223/"),
         "w10": ("8071c60047ed48bf1e25fea343e741fa41e6121e", "handoff/chatgpt-corporate-allocation-contract-credit-native-20261223/"),
         "cc": ("b80a9e2fb00c1908591b2526f8b2a728efc60fbc", "handoff/claude-corporate-allocation-contract-credit-20261223/"),
         "cr": ("772436150277db453d4cc390b1bbe1cd6c5cbf89", "handoff/claude-row-funding-asset-demand-20261223/"),
         "w9": ("75a59408ed58b0b492ee4b2b83de52afb68eec96", "handoff/chatgpt-native-convergence-credit-investment-20261223/")}
CODE_CC = ["check_inputs", "fundalloc", "expect", "plan", "intl", "tests_prev", "tests_plan", "tests_intl", "extacct", "tests_ext", "rowfund", "tests_row", "contract", "tests_contract", "workingcap", "tests_wc", "opcash", "tests_oc", "convdiag", "tests_cd", "alloc", "tests_al"]
USED = [("req", "Request.md", "fixed request"), ("cc", "Report.md", "previous Claude report"), ("cc", "Results/Correction_Notice.csv", "maintained correction 1.93 -> 1.93e-14")] + \
       [("cc", f"Code/{n}.py", "reused code (copied byte-identical)") for n in CODE_CC] + \
       [("w10", r, "latest Work fixed original") for r in ["Report.md", "Interface.md", "Code/AgentYear.patch", "Results/Annual.csv", "Results/Cash_Transactions_Focus.csv", "Results/Focus_Years.csv", "Results/Execution.csv"]] + \
       [("cr", r, "previous Claude ROW delivery (derived from primary statistics)") for r in ["Results/ROW_Need_Decomposition.csv", "Results/ROW_Obligations_Observed.csv", "Results/Scope_Audit.csv", "Results/Unidentified.csv", "Interface.md"]] + \
       [("w9", "Results/Four_Policy_Fixed_Paths.csv", "fixed 7-case reference paths")]
def path(inputs_dir, tag, rel): return os.path.join(inputs_dir, tag, FIXED[tag][1], rel)
def rows(inputs_dir, tag, rel):
    with open(path(inputs_dir, tag, rel), newline="", encoding="utf-8") as f: return list(csv.DictReader(f))
