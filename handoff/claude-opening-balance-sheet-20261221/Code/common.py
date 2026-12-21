"""Fixed-input registry.  Inputs are materialised as <inputs>/<tag>/<base><rel> with git show <commit>:<base><rel>."""
import os, csv
FIXED = {"req": ("704da2fa790b9d0ca5d77da99a191b000843fc60", "handoff/claude-common-opening-balance-sheet-request-20261221/"),
         "wk": ("a070812d67191a3189400c94d80c5fdb9d42280e", "handoff/chatgpt-government-funds-native-integration-20261221/"),
         "bs": ("a070812d67191a3189400c94d80c5fdb9d42280e", "handoff/chatgpt-asset-linked-property-income-20261220/"),
         "bs2": ("a070812d67191a3189400c94d80c5fdb9d42280e", "handoff/chatgpt-external-financial-native-integration-20261220/"),
         "sna": ("6d68061c02e6774647d1feda4aee35e91d0ce673", "handoff/chatgpt-primary-statistics-acquisition-20261219/"),
         "cl": ("d05ef9f96bfe3e297a4d3ff5fdee08ee2232e35b", "handoff/claude-government-funds-attribution-20261221/")}
USED = [("req", "Request.md", "fixed request"), ("wk", "Report.md", "latest Work report"), ("wk", "Results/Model_Opening_Boundary.csv", "GOV/SS opening boundary used by the latest Work"),
        ("wk", "Results/Cash_and_Counterparty.csv", "GOV/SS accounts and FIN aggregate deposit liability by series"), ("wk", "Results/Annual.csv", "35 series annual output (opening-year rows only used)"),
        ("bs", "Results/Balance_Sheets.csv", "model opening and closing balance sheets by sector and instrument (lineage of the latest Work)"),
        ("bs2", "Results/E1/Balance_Sheets.csv", "second delivery of the same model balance sheet, for identity check"),
        ("sna", "Data/Extracted/sjlong.csv", "Bank of Japan flow of funds by sector (stocks)"), ("sna", "Data/Extracted/2024ss3_jp.csv", "SNA 2024 general-government breakdown"),
        ("cl", "Report.md", "previous Claude report"), ("cl", "Code/gov_funds.py", "previous Claude pure functions")]
def path(inputs_dir, tag, rel): return os.path.join(inputs_dir, tag, FIXED[tag][1], rel)
def rows(inputs_dir, tag, rel):
    with open(path(inputs_dir, tag, rel), newline="", encoding="utf-8") as f: return list(csv.DictReader(f))
def num(s):
    try: return float(s) if s not in ("", None) else float("nan")
    except ValueError: return float("nan")
