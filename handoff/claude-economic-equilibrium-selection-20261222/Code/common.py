"""Fixed-input registry. Inputs materialised as <inputs>/<tag>/<base><rel> via git show <commit>:<base><rel>."""
import os, csv
FIXED = {"req": ("8eec7e89f92842c2a0cfacd569500598b7099a97", "handoff/claude-economic-equilibrium-selection-request-20261222/"),
         "w3": ("a8ba96318defa16f35d683e8fcc803669ab6dea0", "handoff/chatgpt-native-equilibrium-branch-20261222/"),
         "w2": ("be1b539786b075e2eafbebdeadab81e23266fa09", "handoff/chatgpt-corporate-debt-investment-native-20261222/"),
         "pc": ("f206049552c698e81ed60ce388e4ab3546aaf66f", "handoff/claude-native-equilibrium-funding-allocation-20261222/")}
USED = [("req", "Request.md", "fixed request"), ("w3", "Report.md", "latest Work report"), ("w3", "Interface.md", "latest Work interface"), ("w3", "Criteria.md", "branch criteria"),
        ("w3", "Results/Cases_2041.csv", "23 solver cases of 2041"), ("w3", "Results/Local_Map_2041.csv", "local map probes"), ("w3", "Results/Secant_True_Residual.csv", "state move vs residual change"),
        ("w3", "Results/Annual.csv", "100 series x 30 years"), ("w3", "Results/Checks.csv", "Work checks"), ("w3", "Code/AgentYear.patch", "audit patch"), ("w3", "Code/Cases.csv", "case definitions"),
        ("w2", "Report.md", "previous Work report (opening/screen reserves, repayment funds)"), ("w2", "Results/Debt_Key_Window.csv", "debt window: opening/screen bank state"),
        ("pc", "Report.md", "previous Claude report"), ("pc", "Code/fundalloc.py", "ledger / existing rule (copied byte-identical)"), ("pc", "Code/fixedpoint.py", "fixed-point diagnostics (copied byte-identical)")]
def path(inputs_dir, tag, rel): return os.path.join(inputs_dir, tag, FIXED[tag][1], rel)
def rows(inputs_dir, tag, rel):
    with open(path(inputs_dir, tag, rel), newline="", encoding="utf-8") as f: return list(csv.DictReader(f))
def num(s):
    try: return float(s) if s not in ("", None) else None
    except ValueError: return None
