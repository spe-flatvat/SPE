"""Fixed-input registry (materialised with git archive <commit> <base>)."""
import os, csv
FIXED = {
 "w73bc": ("73bc878fe4c00d0fda068fac2730950023f0463f", "handoff/chatgpt-bank-central-bank-liquidity-native-integration-20261220/"),
 "w8d64": ("8d64c5347aeddfacff22c8b8e914b1f322be17fe", "handoff/chatgpt-cross-agent-credit-loss-native-integration-20261220/"),
 "w6d68": ("6d68061c02e6774647d1feda4aee35e91d0ce673", "handoff/chatgpt-primary-statistics-acquisition-20261219/"),
 "w2812": ("2812582f56f0e9e2cf564cf3c00732934c14c6db", "handoff/rp024-b12-12-integrated-full-series-20261219/"),
}
USED = [("w73bc", "Results/Annual.csv", "latest Work annual results C1M1/C1M2/C1OFF/C2M1"),
        ("w73bc", "Results/Other_Liability_Decomposition.csv", "FIN other liabilities"),
        ("w73bc", "Results/Checks.csv", "Work self-checks"),
        ("w8d64", "Results/Sector_Cash_Annual.csv", "sector cash in/out/deposits (C1/C2 D1/D2)"),
        ("w8d64", "Results/Claims_By_Class.csv", "claims by debtor/holder (unpaid stock)"),
        ("w6d68", "Data/Extracted/2024a1_jp.csv", "SNA GDP expenditure (FY2024)"),
        ("w6d68", "Data/Extracted/2024i5_jp.csv", "SNA household income account"),
        ("w6d68", "Data/Extracted/sjlong.csv", "BOJ flow of funds extract"),
        ("w2812", "Annual.csv", "old model B12-12 annual (36 series)")]
def path(inputs_dir, tag, rel): return os.path.join(inputs_dir, tag, FIXED[tag][1], rel)
def rows(inputs_dir, tag, rel):
    with open(path(inputs_dir, tag, rel), newline="", encoding="utf-8") as f: return list(csv.DictReader(f))
def num(s):
    try: return float(s) if s not in ("", None) else float("nan")
    except ValueError: return float("nan")
