"""Fixed-input registry. Inputs materialised as <inputs>/<tag>/<base><rel> via git show <commit>:<base><rel>."""
import os, csv
FIXED = {"req": ("ca2abf21b73157e96a33354bbe7b4d69f3376f12", "handoff/claude-row-funding-economic-validity-request-20261223/"),
         "c1": ("772436150277db453d4cc390b1bbe1cd6c5cbf89", "handoff/claude-row-funding-asset-demand-20261223/"),
         "w6": ("81ee12e2b4892bb6fef81c2ee1ce973ad9e6e732", "handoff/chatgpt-row-funding-native-continuation-20261223/"),
         "w5b": ("74b448efc1d570eafb88ff2ef8e88adeac5421bb", "handoff/chatgpt-external-finance-native-integration-20261223/"),
         "oi": ("74329442b3a378ee588aed990150a09d5b6d5441", "handoff/chatgpt-external-financing-settlement-20261220/")}
CODE = ["check_inputs", "fundalloc", "expect", "plan", "intl", "tests_prev", "tests_plan", "tests_intl", "extacct", "tests_ext", "rowfund", "tests_row"]
USED = [("req", "Request.md", "fixed request"), ("c1", "Report.md", "previous Claude report"), ("c1", "Interface.md", "previous Claude interface"), ("c1", "Results/Correction_Notice.csv", "maintained correction 1.93 -> 1.93e-14")] + \
       [("c1", f"Code/{n}.py", "reused code (copied byte-identical)") for n in CODE] + \
       [("w6", "Report.md", "latest Work report"), ("w6", "Interface.md", "latest Work interface"), ("w6", "Code/Cases.csv", "13 runs"),
        ("w6", "Results/Annual.csv", "13 runs x 30 years levels"), ("w6", "Results/Annual_Differences.csv", "differences vs reference"), ("w6", "Results/Funding.csv", "issue/reservation/refund"),
        ("w6", "Results/Transactions.csv", "journal events"), ("w6", "Results/Bond_Cohorts.csv", "bond cohorts"), ("w6", "Results/Export_Claim_Journal.csv", "export claim journal"), ("w6", "Results/Export_Conversions.csv", "in-kind/cash conversions"),
        ("w6", "Results/Checks.csv", "Work checks"),
        ("w5b", "Results/Annual.csv", "reference (EF_*) levels incl. operating cash"), ("w5b", "Results/Export_Claim_Journal.csv", "reference export claim journal"),
        ("oi", "Data/Opening_IIP.csv", "MOF IIP 2025 by instrument"), ("oi", "Results/Observed_IIP_2025_Changes.csv", "MOF IIP 2025 roll"), ("oi", "Data/Currency_Sector_Maturity.csv", "MOF IIP currency x sector")]
def path(inputs_dir, tag, rel): return os.path.join(inputs_dir, tag, FIXED[tag][1], rel)
def rows(inputs_dir, tag, rel):
    with open(path(inputs_dir, tag, rel), newline="", encoding="utf-8") as f: return list(csv.DictReader(f))
def num(s):
    try: return float(s) if s not in ("", None) else None
    except ValueError: return None
