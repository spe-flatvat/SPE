"""Fixed-input registry (materialised with git archive <commit> <base>)."""
import os, csv
FIXED = {"wee37": ("ee3748d3b7bdfb17350e9ef580d3cef01332b45d", "handoff/chatgpt-integrated-model-critical-fixes-20261220/")}
USED = [("wee37", "Results/CashWedge/Problem_Year_Trace.csv", "2049 trial trace, cash-delivery diagnostic (1800 iterations, sampled)"),
        ("wee37", "Results/CashRetry/Problem_Year_Trace.csv", "2049 trial trace, damped retry"),
        ("wee37", "Results/CashWedge/SQ_Diagnostic_Annual.csv", "committed 2026-2048 cash-delivery diagnostic annual state"),
        ("wee37", "Results/SQ_C1_Annual.csv", "fixed conventional-fulfilment SQ C1 annual 2026-2055"),
        ("wee37", "Results/SQ_C2_Annual.csv", "fixed conventional-fulfilment SQ C2 annual 2026-2055"),
        ("wee37", "Logs/CashWedge_Convergence.log", "stop log"),
        ("wee37", "Logs/CashRetry_Convergence.log", "stop log (retry)"),
        ("wee37", "Logs/Initial_Cash_Delivery_Failure.log", "initial failure (2027)"),
        ("wee37", "Code/CashDelivery.py", "delivery_losses function"),
        ("wee37", "Code/AgentYear.patch", "diagnostic wiring and retry schedule")]
def path(inputs_dir, tag, rel): return os.path.join(inputs_dir, tag, FIXED[tag][1], rel)
def rows(inputs_dir, tag, rel):
    with open(path(inputs_dir, tag, rel), newline="", encoding="utf-8") as f: return list(csv.DictReader(f))
def num(s):
    try: return float(s) if s not in ("", None) else float("nan")
    except ValueError: return float("nan")
