"""Fixed-input registry. Inputs materialised as <inputs>/<tag>/<base><rel> via git show <commit>:<base><rel>."""
import os, csv
FIXED = {"req": ("7bce2c7a51b8b8976f9a4561fe961890ee9d4714", "handoff/claude-expectation-credit-timing-request-20261222/"),
         "w4": ("eea80393e199671787147d6182262f793e5a61ec", "handoff/chatgpt-intraperiod-financial-timing-20261222/"),
         "w3": ("a8ba96318defa16f35d683e8fcc803669ab6dea0", "handoff/chatgpt-native-equilibrium-branch-20261222/"),
         "pc": ("e7fd424c417abccc4f3c8caf8a872e54d50d2e68", "handoff/claude-economic-equilibrium-selection-20261222/")}
USED = [("req", "Request.md", "fixed request"), ("w4", "Report.md", "latest Work report"), ("w4", "Interface.md", "latest Work interface"),
        ("w4", "Inputs/Evidence_Register.csv", "evidence classification"), ("w4", "Inputs/BOJ_Heterogeneity_2026Q1.csv", "BOJ balances"),
        ("w4", "Results/Fixed_Information_Sets.csv", "4 policies x 2039-43 information sets"), ("w4", "Results/Order_Stages.csv", "30 case-years order stages"),
        ("w4", "Results/Branches_2041.csv", "2041 branches"), ("w4", "Results/Fixed_Evidence_Checks.csv", "Work checks"), ("w4", "Results/NFC_Source_Totals.csv", "NFC receipts by source/payer"),
        ("w3", "Results/Local_Map_2041.csv", "local map probes (Jacobian columns)"), ("w3", "Results/Cases_2041.csv", "23 solver cases"),
        ("pc", "Report.md", "previous Claude report"), ("pc", "Code/fundalloc.py", "ledger (copied byte-identical)"), ("pc", "Code/timing.py", "timing functions (reference)")]
def path(inputs_dir, tag, rel): return os.path.join(inputs_dir, tag, FIXED[tag][1], rel)
def rows(inputs_dir, tag, rel):
    with open(path(inputs_dir, tag, rel), newline="", encoding="utf-8") as f: return list(csv.DictReader(f))
def num(s):
    try: return float(s) if s not in ("", None) else None
    except ValueError: return None
