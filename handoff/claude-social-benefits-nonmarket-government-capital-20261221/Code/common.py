"""Fixed-input registry.  Inputs are materialised as <inputs>/<tag>/<base><rel> with git show <commit>:<base><rel>."""
import os, csv
FIXED = {"req": ("f6141c5ad4118e0413b6130df49e30ea00e29b5a", "handoff/claude-social-benefits-nonmarket-government-capital-request-20261221/"),
         "wk": ("5d07428a4c87a86ed39695a601a298d1fb7f7eda", "handoff/chatgpt-anchor-transfer-native-integration-20261221/"),
         "pc": ("2741c260736002d92eaf78e58b5162f54290f5ca", "handoff/claude-government-transfer-counterparty-20261221/"),
         "sna": ("6d68061c02e6774647d1feda4aee35e91d0ce673", "handoff/chatgpt-primary-statistics-acquisition-20261219/"),
         "inc": ("47cca2b331831b8d4a2a68fdd54ce957122ab0bb", "handoff/chatgpt-government-income-production-20261220/")}
USED = [("req", "Request.md", "fixed request"),
        ("wk", "Report.md", "latest Work report"), ("wk", "Interface.md", "latest Work interface"),
        ("wk", "Code/NativeAnchorTransfer.py", "Work anchor-formation code (rules for S1/S3a)"),
        ("wk", "Results/Anchor_Fiscal_Rules.csv", "2026 fiscal rule trace (payroll, supplies, demand remainder)"),
        ("wk", "Results/Anchor_Three_Transfers.csv", "three settlements: fixed vs diagnostic"),
        ("wk", "Results/Anchor_Transactions.csv", "2026 transactions (fixed vs diagnostic, 4 series)"),
        ("wk", "Results/Anchor_Deposit_and_Financing.csv", "2026 deposit and financing by sector"),
        ("wk", "Results/Government_Scopes.csv", "government scope annual ledger (4 anchor series)"),
        ("wk", "Results/Annual.csv", "43-series annual output"),
        ("wk", "Results/Effects_Annual.csv", "annual effect vs comparator"),
        ("pc", "Report.md", "previous Claude report"), ("pc", "Code/gov_transfer.py", "previous Claude implementation"),
        ("pc", "Results/Observed_GFS_FY2024.csv", "observed FY2024 GFS rows (central/local/SS/GG)"),
        ("pc", "Data/Primary_Source_Ledger.csv", "observed cell ledger (GFS, SNA s6, R06-31)"),
        ("inc", "Results/Government_Upstream.csv", "regular-year government upstream (payroll, supplies, capital)"),
        ("inc", "Results/Government_Residual_Costs.csv", "regular-year residual decomposition"),
        ("inc", "Results/Transactions.csv", "regular-year transactions (capex, supplies, SS in-kind via producer aggregate)"),
        ("inc", "Results/noncash.csv", "regular-year non-cash items (imputed compensation)"),
        ("sna", "Data/Extracted/2024s6_jp.csv", "SNA general government sector accounts FY2023/FY2024 (central, local, SS, total)")]
def path(inputs_dir, tag, rel): return os.path.join(inputs_dir, tag, FIXED[tag][1], rel)
def rows(inputs_dir, tag, rel):
    with open(path(inputs_dir, tag, rel), newline="", encoding="utf-8") as f: return list(csv.DictReader(f))
def num(s):
    try: return float(s) if s not in ("", None) else float("nan")
    except ValueError: return float("nan")
