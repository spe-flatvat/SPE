"""Fixed-input registry. Inputs materialised as <inputs>/<tag>/<base><rel> via git show <commit>:<base><rel>."""
import os, csv
FIXED = {"req": ("c6753492042c9cf9308b2d2a4aa169c6f9baa8c8", "handoff/claude-working-capital-operating-cash-request-20261223/"),
         "cv": ("9d4fd7aa4cb5cbb84d455bbbf2bf6198af728ec4", "handoff/claude-row-funding-economic-validity-20261223/"),
         "w7": ("506bf48840a48e815b696f361a064cd738b83ae1", "handoff/chatgpt-corporate-funding-plan-native-20261223/"),
         "ps": ("6d68061c02e6774647d1feda4aee35e91d0ce673", "handoff/chatgpt-primary-statistics-acquisition-20261219/")}
CODE = ["check_inputs", "fundalloc", "expect", "plan", "intl", "tests_prev", "tests_plan", "tests_intl", "extacct", "tests_ext", "rowfund", "tests_row", "contract", "tests_contract"]
USED = [("req", "Request.md", "fixed request"), ("cv", "Report.md", "previous Claude report"), ("cv", "Interface.md", "previous Claude interface"), ("cv", "Results/Correction_Notice.csv", "maintained correction 1.93 -> 1.93e-14")] + \
       [("cv", f"Code/{n}.py", "reused code (copied byte-identical)") for n in CODE] + \
       [("w7", "Report.md", "latest Work report"), ("w7", "Interface.md", "latest Work interface"), ("w7", "Code/AgentYear.patch", "native patch: floor formula and funding plan hook"), ("w7", "Code/CorporateFunding.py", "Work funding waterfall"),
        ("w7", "Results/Annual.csv", "13 runs x 30 years"), ("w7", "Results/Corporate_Funding_Ledger.csv", "funding waterfall inputs/outputs per run-year"), ("w7", "Results/Fixed_M1_M7_Trace.csv", "fixed trace: operating cash, IF, cash gap, ROW flows"),
        ("w7", "Results/Checks.csv", "Work checks"),
        ("ps", "Data/Extracted/MOF_r6.csv", "MOF corporate statistics FY2023/2024 (all industries ex finance, sample survey)"), ("ps", "Data/Extracted/2024a1_jp.csv", "SNA FY/CY GDP and income (Cabinet Office)"),
        ("ps", "Data/Extracted/sjlong.csv", "BOJ flow of funds long series (NFC deposits/loans)")]
def path(inputs_dir, tag, rel): return os.path.join(inputs_dir, tag, FIXED[tag][1], rel)
def rows(inputs_dir, tag, rel):
    with open(path(inputs_dir, tag, rel), newline="", encoding="utf-8") as f: return list(csv.DictReader(f))
def num(s):
    try: return float(s) if s not in ("", None) else None
    except ValueError: return None
