"""Fixed-input registry. Inputs materialised as <inputs>/<tag>/<base><rel> via git show <commit>:<base><rel>."""
import os, csv
FIXED = {"req": ("e387a8aefc84d2633c508cf3531ce60835b195ec", "handoff/claude-international-financial-settlement-request-20261222/"),
         "w5": ("4401e17397e0ff8a869c5cf0cde24594451d68ea", "handoff/chatgpt-row-settlement-native-20261222/"),
         "w4": ("eea80393e199671787147d6182262f793e5a61ec", "handoff/chatgpt-intraperiod-financial-timing-20261222/"),
         "pc": ("b9510a66aa813e8c0ad336f3f3d3b08625bcfe74", "handoff/claude-corporate-cash-plan-row-settlement-20261222/")}
USED = [("req", "Request.md", "fixed request"),
        ("w5", "Report.md", "latest Work report"), ("w5", "Results/Native_ROW_NFC.csv", "4 policies x 30 years ROW/NFC native observation (120 rows)"),
        ("w5", "Results/Evidence.csv", "Work evidence register"), ("w5", "Results/Settlement_Window.csv", "30 case-year window"), ("w5", "Results/Window_Sums.csv", "window sums"),
        ("w5", "Results/Native_Checks.csv", "Work native checks"), ("w5", "Results/Native_Byte_Identity.csv", "Work OFF byte identity"),
        ("w4", "Results/Accepted_Timing.csv", "opening free liquidity / capacity shadow (2039-43)"),
        ("pc", "Report.md", "previous Claude report"), ("pc", "Interface.md", "previous Claude interface"), ("pc", "Results/Export_Settlement_Trace.csv", "previous export trace (cash column read as e-14)"),
        ("pc", "Results/Unidentified.csv", "previous unidentified list"),
        ("pc", "Code/plan.py", "plan functions (copied byte-identical)"), ("pc", "Code/tests_plan.py", "117 tests (copied byte-identical)"), ("pc", "Code/expect.py", "time-tagged functions (copied)"),
        ("pc", "Code/fundalloc.py", "ledger (copied)"), ("pc", "Code/check_inputs.py", "input checker (copied)"), ("pc", "Code/tests_prev.py", "106 prior tests (copied)")]
def path(inputs_dir, tag, rel): return os.path.join(inputs_dir, tag, FIXED[tag][1], rel)
def rows(inputs_dir, tag, rel):
    with open(path(inputs_dir, tag, rel), newline="", encoding="utf-8") as f: return list(csv.DictReader(f))
def num(s):
    try: return float(s) if s not in ("", None) else None
    except ValueError: return None
