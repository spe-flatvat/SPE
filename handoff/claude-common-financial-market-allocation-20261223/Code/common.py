"""Fixed-input registry. Inputs materialised as <inputs>/<tag>/<base><rel> via git show <commit>:<base><rel>."""
import os, csv
FIXED = {"req": ("2d1362700b14f67015a8cac8acbdf9cccbd47d91", "handoff/claude-common-financial-market-allocation-request-20261223/"),
         "w13": ("aad5bb0c677e5d7d1c00450ae68fc547a7e73334", "handoff/chatgpt-household-financial-asset-choice-native-20261223/"),
         "w12": ("d3805ddb3eca837392de310d5c6a5d552a6eadd4", "handoff/chatgpt-social-security-institutional-allocation-native-20261223/"),
         "hh": ("3b4834bfd89ef4527e85537741b80e93009fd5c3", "handoff/claude-household-financial-asset-choice-20261223/")}
CODE_HH = ["check_inputs", "fundalloc", "expect", "plan", "intl", "tests_prev", "tests_plan", "tests_intl", "extacct", "tests_ext", "rowfund", "tests_row", "contract", "tests_contract", "workingcap", "tests_wc", "opcash", "tests_oc", "convdiag", "tests_cd", "alloc", "tests_al", "rowcap", "tests_rc", "ssalloc", "tests_ss", "hhasset", "tests_hh"]
LOGS = ["HH_RF", "HH_RSQ", "HH_RBOTH", "HH_F", "HH_SQ", "HH_RN3"]
USED = [("req", "Request.md", "fixed request")] + \
       [("hh", f"Code/{n}.py", "reused code (copied byte-identical)") for n in CODE_HH] + \
       [("w13", r, "latest Work fixed original") for r in ["Report.md", "Results/Annual.csv", "Results/Execution.csv", "Results/Government_Bond_Entries.csv", "Results/Unaccepted_Final_Trial.csv", "Results/Stop_Comparison.csv", "Results/Columns.md", "Results/Run_Times.csv", "Code/AgentYear.patch", "Code/NativeHHAsset.py"]] + \
       [("w13", f"Logs/{n}.log", "latest Work native log") for n in LOGS] + \
       [("w12", "Results/Annual.csv", "OFF reference: previous Work annual series (SRF etc.)"), ("w12", "Results/Execution.csv", "previous Work execution record")]
def path(inputs_dir, tag, rel): return os.path.join(inputs_dir, tag, FIXED[tag][1], rel)
def rows(inputs_dir, tag, rel):
    with open(path(inputs_dir, tag, rel), newline="", encoding="utf-8") as f: return list(csv.DictReader(f))
