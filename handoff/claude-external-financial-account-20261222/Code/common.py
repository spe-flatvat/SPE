"""Fixed-input registry. Inputs materialised as <inputs>/<tag>/<base><rel> via git show <commit>:<base><rel>."""
import os, csv
FIXED = {"req": ("1e8b3f8c2fd41a92cd8275eada66e4c76759762d", "handoff/claude-external-financial-account-request-20261222/"),
         "w5": ("4401e17397e0ff8a869c5cf0cde24594451d68ea", "handoff/chatgpt-row-settlement-native-20261222/"),
         "pc": ("2f8a2f81c17c9552be9e91e1acc7e4a5ba2c6025", "handoff/claude-international-financial-settlement-20261222/"),
         "oi": ("74329442b3a378ee588aed990150a09d5b6d5441", "handoff/chatgpt-external-financing-settlement-20261220/"),
         "bp": ("1ea9af04014035880e376cb9a547fa7916b0bb74", "handoff/chatgpt-primary-income-formation-20261220/"),
         "p2": ("b9510a66aa813e8c0ad336f3f3d3b08625bcfe74", "handoff/claude-corporate-cash-plan-row-settlement-20261222/")}
USED = [("req", "Request.md", "fixed request"),
        ("w5", "Report.md", "latest Work report"), ("w5", "Results/Native_ROW_NFC.csv", "4 policies x 30 years ROW/NFC native observation (120 rows)"),
        ("w5", "Results/Window_Sums.csv", "window sums"),
        ("pc", "Report.md", "previous Claude report"), ("pc", "Interface.md", "previous Claude interface"),
        ("pc", "Results/Trade_Finance_Window.csv", "opening free liquidity / capacity, 2039-43 (artificial advance rate flagged)"),
        ("pc", "Results/Correction_Notice.csv", "maintained correction 1.93 -> 1.93e-14"),
        ("pc", "Results/Unidentified.csv", "previous unidentified list"),
        ("pc", "Code/plan.py", "plan functions (copied byte-identical)"), ("pc", "Code/tests_plan.py", "117 tests (copied)"), ("pc", "Code/expect.py", "time-tagged functions (copied)"),
        ("pc", "Code/fundalloc.py", "ledger (copied)"), ("pc", "Code/check_inputs.py", "input checker (copied)"), ("pc", "Code/tests_prev.py", "106 prior tests (copied)"),
        ("pc", "Code/intl.py", "international functions (copied)"), ("pc", "Code/tests_intl.py", "141 tests (copied)"),
        ("oi", "Data/Opening_IIP.csv", "MOF IIP 2025 end and 2026Q1 prelim by instrument (via Work)"),
        ("oi", "Results/Observed_IIP_2025_Changes.csv", "MOF IIP 2025 stock change: transactions/FX/other (aggregate)"),
        ("oi", "Data/Currency_Sector_Maturity.csv", "MOF IIP currency x resident sector x maturity"),
        ("oi", "Data/BOJ_Residency_Cells.csv", "BOJ flow of funds ROW/CB cells"),
        ("bp", "Data/BOP_Primary_FY.csv", "MOF BOP primary income FY2025/2024"),
        ("p2", "Results/Summary_2041.csv", "2041 three-branch summary (diagnostic reference only)")]
def path(inputs_dir, tag, rel): return os.path.join(inputs_dir, tag, FIXED[tag][1], rel)
def rows(inputs_dir, tag, rel):
    with open(path(inputs_dir, tag, rel), newline="", encoding="utf-8") as f: return list(csv.DictReader(f))
def num(s):
    try: return float(s) if s not in ("", None) else None
    except ValueError: return None
