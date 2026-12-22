"""Fixed-input registry. Inputs materialised as <inputs>/<tag>/<base><rel> via git show <commit>:<base><rel>."""
import os, csv
FIXED = {"req": ("b4680e235f8aa11c4dff17629afa9aad1ed2eac0", "handoff/claude-operating-cash-accrual-settlement-request-20261223/"),
         "cw": ("1bf078516c21d283a9daa19c5da976a5f3556b49", "handoff/claude-working-capital-operating-cash-20261223/"),
         "cv": ("9d4fd7aa4cb5cbb84d455bbbf2bf6198af728ec4", "handoff/claude-row-funding-economic-validity-20261223/"),
         "w7": ("506bf48840a48e815b696f361a064cd738b83ae1", "handoff/chatgpt-corporate-funding-plan-native-20261223/"),
         "w6": ("81ee12e2b4892bb6fef81c2ee1ce973ad9e6e732", "handoff/chatgpt-fiscal-agent-native-integration-20261220/"),
         "ps": ("6d68061c02e6774647d1feda4aee35e91d0ce673", "handoff/chatgpt-primary-statistics-acquisition-20261219/")}
CODE_CV = ["check_inputs", "fundalloc", "expect", "plan", "intl", "tests_prev", "tests_plan", "tests_intl", "extacct", "tests_ext", "rowfund", "tests_row", "contract", "tests_contract"]
CODE_CW = ["workingcap", "tests_wc"]
USED = [("req", "Request.md", "fixed request"), ("cw", "Report.md", "previous Claude report"), ("cw", "Interface.md", "previous Claude interface"), ("cw", "Results/Correction_Notice.csv", "maintained correction 1.93 -> 1.93e-14"),
        ("cw", "Results/Observed_Corporate_Ratios.csv", "observed corporate ratios (MOF/SNA/BOJ) already extracted")] + \
       [("cv", f"Code/{n}.py", "reused code (copied byte-identical)") for n in CODE_CV] + [("cw", f"Code/{n}.py", "reused code (copied byte-identical)") for n in CODE_CW] + \
       [("w7", "Report.md", "latest Work report"), ("w7", "Interface.md", "latest Work interface"), ("w7", "Code/AgentYear.patch", "funding plan hook: operating_cash = IF + firm_cash_gap"), ("w7", "Code/CorporateFunding.py", "funding waterfall"),
        ("w7", "Results/Annual.csv", "13 runs x 30 years"), ("w7", "Results/Corporate_Funding_Ledger.csv", "funding ledger"), ("w7", "Results/Fixed_M1_M7_Trace.csv", "fixed trace: IF, cash gap, ROW export flows"),
        ("w6", "Code/CashBridge.py", "native cash gap definition (accrued - paid, old claim repayments)"), ("w6", "Code/Settlement.py", "native proportional clearing of unpaid claims"), ("w6", "Code/AgentYear.py", "native hook where firm_cash_gap enters IF"),
        ("ps", "Data/Extracted/MOF_r6.csv", "MOF corporate statistics FY2023/2024"), ("ps", "Data/Extracted/2024a1_jp.csv", "SNA FY GDP and income")]
def path(inputs_dir, tag, rel): return os.path.join(inputs_dir, tag, FIXED[tag][1], rel)
def rows(inputs_dir, tag, rel):
    with open(path(inputs_dir, tag, rel), newline="", encoding="utf-8") as f: return list(csv.DictReader(f))
def num(s):
    try: return float(s) if s not in ("", None) else None
    except ValueError: return None
