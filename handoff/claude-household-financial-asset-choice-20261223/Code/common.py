"""Fixed-input registry. Inputs materialised as <inputs>/<tag>/<base><rel> via git show <commit>:<base><rel>."""
import os, csv
FIXED = {"req": ("ef0345aa8d868e15afe8f1802a36c49464d7b3f0", "handoff/claude-household-financial-asset-choice-request-20261223/"),
         "w12": ("d3805ddb3eca837392de310d5c6a5d552a6eadd4", "handoff/chatgpt-social-security-institutional-allocation-native-20261223/"),
         "w10": ("8071c60047ed48bf1e25fea343e741fa41e6121e", "handoff/chatgpt-corporate-allocation-contract-credit-native-20261223/"),
         "st": ("6d68061c02e6774647d1feda4aee35e91d0ce673", "handoff/chatgpt-primary-statistics-acquisition-20261219/"),
         "cf": ("772436150277db453d4cc390b1bbe1cd6c5cbf89", "handoff/claude-row-funding-asset-demand-20261223/"),
         "cs": ("cdf8d447a8a60a94dd635098e27587fd2a09045f", "handoff/claude-social-security-institutional-allocation-20261223/")}
CODE_CS = ["check_inputs", "fundalloc", "expect", "plan", "intl", "tests_prev", "tests_plan", "tests_intl", "extacct", "tests_ext", "rowfund", "tests_row", "contract", "tests_contract", "workingcap", "tests_wc", "opcash", "tests_oc", "convdiag", "tests_cd", "alloc", "tests_al", "rowcap", "tests_rc", "ssalloc", "tests_ss"]
USED = [("req", "Request.md", "fixed request"), ("cs", "Report.md", "previous Claude report"), ("cs", "Results/Correction_Notice.csv", "maintained correction 1.93 -> 1.93e-14")] + \
       [("cs", f"Code/{n}.py", "reused code (copied byte-identical)") for n in CODE_CS] + \
       [("w12", r, "latest Work fixed original") for r in ["Report.md", "Interface.md", "Results/Annual.csv", "Results/Execution.csv"]] + \
       [("w10", "Results/Annual.csv", "candidate-A Work: household disposable/consumption and ROW columns")] + \
       [("st", f"Data/Extracted/{n}", "primary statistics (fixed original)") for n in ["sjfy.csv", "2024si4_jp.csv", "2024i5_jp.csv", "2024c4_jp.csv"]] + \
       [("cf", f"Results/{n}", "previous Claude ROW delivery") for n in ["Domestic_Holder_Observable.csv", "Scope_Audit.csv"]]
def path(inputs_dir, tag, rel): return os.path.join(inputs_dir, tag, FIXED[tag][1], rel)
def rows(inputs_dir, tag, rel):
    with open(path(inputs_dir, tag, rel), newline="", encoding="utf-8") as f: return list(csv.DictReader(f))
