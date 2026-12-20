"""Fixed-input registry (materialised with git archive <commit> <base>)."""
import os, csv
W0 = "handoff/chatgpt-trade-credit-native-policy-comparison-20261220/"
FIXED = {"w0e2b": ("0e2b02048ec39275cad8575a98f4e75ab438825c", W0),
         "wee37": ("ee3748d3b7bdfb17350e9ef580d3cef01332b45d", "handoff/chatgpt-integrated-model-critical-fixes-20261220/")}
USED = [("w0e2b", "Results/Annual_Cases.csv", "annual results of all 0e2b cases (REPRO2, MAIN, LATE, C2, ...)"),
        ("w0e2b", "Results/MAIN_Invoice_Recognition.csv", "invoice-level order/cash/credit/undelivered, C1 2-day main"),
        ("w0e2b", "Results/LATE_Invoice_Recognition.csv", "invoice-level, C1 with 2053 bracket (30 years)"),
        ("w0e2b", "Results/CONTRACT_Invoice_Recognition.csv", "invoice-level, contingent-order route (30 years)"),
        ("w0e2b", "Results/Trace_C2_2052_part01.csv", "C2 2052 trial trace"), ("w0e2b", "Results/Trace_C2_2052_part02.csv", "C2 2052 trial trace"), ("w0e2b", "Results/Trace_C2_2052_part03.csv", "C2 2052 trial trace"),
        ("w0e2b", "Results/Trace_MAIN_2052_part01.csv", "C1 2052 (converged) + 2053 (stopped) trial trace"), ("w0e2b", "Results/Trace_MAIN_2052_part02.csv", "C1 trace"), ("w0e2b", "Results/Trace_MAIN_2052_part03.csv", "C1 trace"),
        ("w0e2b", "Results/Year_End_Residuals_C2.csv", "C2 committed year-end residuals"), ("w0e2b", "Results/Year_End_Residuals_MAIN.csv", "C1 committed year-end residuals"),
        ("w0e2b", "Results/Checks.csv", "Work case table"),
        ("w0e2b", "Code/AgentYear.patch", "trial wiring, solve-year selection"), ("w0e2b", "Code/Contingent/AgentYear.patch", "contingent-order wiring"),
        ("w0e2b", "Code/NativeTrade.py", "invoice classification inside the annual trial"), ("w0e2b", "Code/WedgeSolve.py", "bracket solver"),
        ("w0e2b", "Code/Launch.sh", "case launcher (solve years, upper bound)"), ("w0e2b", "Code/Bracket_Upper.txt", "wedge upper bound"),
        ("w0e2b", "Code/CashDelivery.py", None) if False else ("wee37", "Code/CashDelivery.py", "purchase item list"),
        ("wee37", "Code/AgentYear.patch", "S1-S4 diagnostic wiring (expenditure, consumption, capital hunks)"),
        ("wee37", "Results/SQ_C1_Annual.csv", "fixed conventional C1 annual (tax columns, latent excess demand)")]
def path(inputs_dir, tag, rel): return os.path.join(inputs_dir, tag, FIXED[tag][1], rel)
def rows(inputs_dir, tag, rel):
    with open(path(inputs_dir, tag, rel), newline="", encoding="utf-8") as f: return list(csv.DictReader(f))
def num(s):
    try: return float(s) if s not in ("", None) else float("nan")
    except ValueError: return float("nan")
