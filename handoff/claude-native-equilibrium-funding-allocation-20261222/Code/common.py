"""Fixed-input registry. Inputs materialised as <inputs>/<tag>/<base><rel> via git show <commit>:<base><rel>."""
import os, csv
WK = "be1b539786b075e2eafbebdeadab81e23266fa09"
FIXED = {"req": ("93fb8b897e5cda4f368553e5ac49803daaf5cc40", "handoff/claude-native-equilibrium-funding-allocation-request-20261222/"),
         "wk": (WK, "handoff/chatgpt-corporate-debt-investment-native-20261222/"),
         "pc": ("5f7436a9bdc96311a2202bb1085c136706cd6887", "handoff/claude-investment-credit-demand-transition-20261222/")}
USED = [("req", "Request.md", "fixed request"), ("wk", "Report.md", "latest Work report"), ("wk", "Interface.md", "Work interface"),
        ("wk", "Code/AgentYear.patch", "2041 solver trace patch (damping .35, LOW_SEED, LOW_DAMPING, stepper i>=65)"),
        ("wk", "Code/Static_Waterfall.py", "Work static waterfall"), ("wk", "Results/Solver_2041.csv", "487 trial iterations of 2041 (6 cases)"),
        ("wk", "Results/Solver_Comparison.csv", "difference vs current, LOW cases"), ("wk", "Results/Debt_Key_Window.csv", "debt window of 4 CAP ON-1 series"),
        ("wk", "Results/Static_Waterfall_2041.csv", "Work static waterfall values"), ("wk", "Results/Annual.csv", "97 series x 30 years"),
        ("wk", "Results/Checks.csv", "Work checks"), ("wk", "Results/Credit_Priority.csv", "bank candidate ranking"),
        ("pc", "Report.md", "previous Claude report")]
def path(inputs_dir, tag, rel): return os.path.join(inputs_dir, tag, FIXED[tag][1], rel)
def rows(inputs_dir, tag, rel):
    with open(path(inputs_dir, tag, rel), newline="", encoding="utf-8") as f: return list(csv.DictReader(f))
def num(s):
    try: return float(s) if s not in ("", None) else None
    except ValueError: return None
