"""Fixed-input registry. Inputs materialised as <inputs>/<tag>/<base><rel> via git show <commit>:<base><rel>."""
import os, csv
FIXED = {"req": ("1a94a733c1ec608dfa936202a5de817da3d77386", "handoff/claude-corporate-cash-plan-row-settlement-request-20261222/"),
         "w4": ("eea80393e199671787147d6182262f793e5a61ec", "handoff/chatgpt-intraperiod-financial-timing-20261222/"),
         "w3": ("a8ba96318defa16f35d683e8fcc803669ab6dea0", "handoff/chatgpt-native-equilibrium-branch-20261222/"),
         "pc": ("7d3cfc4fc06a777bebfec9fc191dc6bc3b80ff17", "handoff/claude-expectation-credit-timing-20261222/")}
USED = [("req", "Request.md", "fixed request"),
        ("w4", "Report.md", "latest Work report"), ("w4", "Interface.md", "latest Work interface"), ("w4", "Inputs/Evidence_Register.csv", "evidence classification"),
        ("w4", "Results/Accepted_Timing.csv", "30 case-year NFC accepted timing (R2 funds, ledger bridge)"), ("w4", "Results/NFC_Cash_Sources.csv", "NFC cash ledger rows"),
        ("w4", "Results/Investment_Delivery_Window.csv", "invoice terms/cash/credit/undelivered"), ("w4", "Results/Order_Stages.csv", "order stages"),
        ("w4", "Results/Credit_Cohorts_Window.csv", "NFC credit cohorts"), ("w4", "Results/Fixed_Evidence_Checks.csv", "Work checks"),
        ("pc", "Report.md", "previous Claude report"), ("pc", "Interface.md", "previous Claude interface"), ("pc", "Results/Unidentified.csv", "previous unidentified list"),
        ("pc", "Results/Sources.csv", "previous sources"), ("pc", "Code/expect.py", "time-tagged functions (copied byte-identical)"),
        ("pc", "Code/tests.py", "106 prior tests (copied as tests_prev.py)"), ("pc", "Code/fundalloc.py", "ledger (copied byte-identical)"), ("pc", "Code/check_inputs.py", "input checker (copied byte-identical)")]
def path(inputs_dir, tag, rel): return os.path.join(inputs_dir, tag, FIXED[tag][1], rel)
def rows(inputs_dir, tag, rel):
    with open(path(inputs_dir, tag, rel), newline="", encoding="utf-8") as f: return list(csv.DictReader(f))
def num(s):
    try: return float(s) if s not in ("", None) else None
    except ValueError: return None
