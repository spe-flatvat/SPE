"""Fixed-input registry.  Inputs are materialised as <inputs>/<tag>/<base><rel> with git show <commit>:<base><rel>."""
import os, csv
FIXED = {"req": ("00040ac0973efd46f0e0f6227a6a9958b4d482d3", "handoff/claude-government-transfer-counterparty-request-20261221/"),
         "wk": ("0e3eef3f5aa4c081910b5358142d1a57bf60195d", "handoff/chatgpt-opening-bs-unid-native-integration-20261221/"),
         "gfs": ("0e3eef3f5aa4c081910b5358142d1a57bf60195d", "handoff/chatgpt-national-fiscal-closure-20261121/"),
         "inc": ("47cca2b331831b8d4a2a68fdd54ce957122ab0bb", "handoff/chatgpt-government-income-production-20261220/"),
         "flow": ("140f396c12527d59cf58cb231e81b0d93968900d", "handoff/chatgpt-government-flow-accounting-closure-20261220/"),
         "sna": ("6d68061c02e6774647d1feda4aee35e91d0ce673", "handoff/chatgpt-primary-statistics-acquisition-20261219/"),
         "cl": ("e2adfed6e2db199859c983316bcd44a0ea6ffe12", "handoff/claude-opening-balance-sheet-20261221/")}
USED = [("req", "Request.md", "fixed request"), ("wk", "Report.md", "latest Work report"),
        ("wk", "Results/UNID_2026_Transactions.csv", "the 2026 UNID transactions (4 series)"), ("wk", "Results/UNID_Anchor_Waterfall.csv", "UNID 2026 waterfall"),
        ("wk", "Results/Common_Anchor_Event_Ledger.csv", "2026 anchor event ledger"), ("wk", "Results/UNID_Annual.csv", "UNID deposit and cash by year, series"), ("wk", "Results/Annual.csv", "39 series annual output (identity rows only)"),
        ("gfs", "SNA2024_GFS.xlsx", "SNA general government GFS-format operating statement (FY2024)"),
        ("inc", "Results/Government_Upstream.csv", "regular-year government upstream decomposition"), ("inc", "Results/UNID_Counterparty.csv", "UNID counterparty items by year"),
        ("inc", "Results/Government_Residual_Costs.csv", "regular-year residual cost decomposition"), ("inc", "Results/Government_Receipt_Bridge.csv", "regular-year receipt classification"),
        ("flow", "Results/Government_Upstream.csv", "earlier regular-year upstream decomposition"),
        ("sna", "Data/Extracted/2024s6_jp.csv", "SNA 2024 general government sector accounts (FY2024)"), ("sna", "Data/Extracted/R06-31.csv", "social security benefits by scheme"),
        ("cl", "Report.md", "previous Claude report")]
def path(inputs_dir, tag, rel): return os.path.join(inputs_dir, tag, FIXED[tag][1], rel)
def rows(inputs_dir, tag, rel):
    with open(path(inputs_dir, tag, rel), newline="", encoding="utf-8") as f: return list(csv.DictReader(f))
def num(s):
    try: return float(s) if s not in ("", None) else float("nan")
    except ValueError: return float("nan")
