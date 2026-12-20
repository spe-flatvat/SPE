"""Fixed-input registry (materialised with git archive <commit> <base>)."""
import os, csv
FIXED = {
 "wef15": ("ef1519c27b742180138c824f91d44868f60ff653", "handoff/chatgpt-household-consumption-asset-choice-native-integration-20261220/"),
 "wfc3c": ("fc3ce4a7a2b8713fa0028c2f9160fd8c91f31a4d", "handoff/chatgpt-bank-credit-asset-choice-native-integration-20261220/"),
 "w4225": ("422533b11d9a01addc5a87956b568ec85a542b01", "handoff/chatgpt-cross-agent-discontinuity-diagnostic-20261220/"),
 "w6d68": ("6d68061c02e6774647d1feda4aee35e91d0ce673", "handoff/chatgpt-primary-statistics-acquisition-20261219/"),
}
USED = [("wef15", "Results/Annual.csv", "latest Work annual results (H0-H3, C1/C2, HBOOK)"),
        ("wef15", "Results/Bond_Holder_Ledger.csv", "government-bond holder ledger"),
        ("wef15", "Results/Accepted_Iterations.csv", "accepted iteration counts and residuals"),
        ("wfc3c", "Results/Annual.csv", "bank integration annual results: sector arrears AR_/AP_, bank equity/capital/liquidity"),
        ("w4225", "Results/Government_Arrears.csv", "prior ledger of government unpaid items (2050-2055 window)"),
        ("w4225", "Results/Portfolio_Branches.csv", "bank portfolio branches (liquidity / capital use coefficients)"),
        ("w6d68", "Data/Extracted/sjlong.csv", "BOJ flow of funds extract")]
def path(inputs_dir, tag, rel): return os.path.join(inputs_dir, tag, FIXED[tag][1], rel)
def rows(inputs_dir, tag, rel):
    with open(path(inputs_dir, tag, rel), newline="", encoding="utf-8") as f: return list(csv.DictReader(f))
def num(s):
    try: return float(s) if s not in ("", None) else float("nan")
    except ValueError: return float("nan")
