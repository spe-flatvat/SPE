"""Fixed-input registry shared by check_inputs.py and analyze.py.  Inputs are materialised from fixed commits with
   git archive <commit> <dir> | tar -x -C <inputs>/<tag>   (see Reproduce.md)."""
import os, csv
FIXED = {
 "e5bb": ("e5bb02077253140c05b125cec01c4fe79e042a0c", "handoff/chatgpt-credit-repayment-native-fix-20261220/"),
 "w2105": ("21058c3fb649c69ecc30c7390354edafe27697fd", "handoff/chatgpt-financial-intermediation-external-accounts-20261220/"),
 "w7432": ("74329442b3a378ee588aed990150a09d5b6d5441", "handoff/chatgpt-external-financing-settlement-20261220/"),
 "w1ea9": ("1ea9af04014035880e376cb9a547fa7916b0bb74", "handoff/chatgpt-primary-income-formation-20261220/"),
 "w9500": ("95002c9a8c701b22c38edd3f18ed959af0c5f9ba", "handoff/chatgpt-claude-property-income-native-integration-20261220/"),
 "w6d68": ("6d68061c02e6774647d1feda4aee35e91d0ce673", "handoff/chatgpt-primary-statistics-acquisition-20261219/"),
}
USED = [  # (tag, relative path, role)
 ("e5bb", "Results/CONTROL_NFC_Settled_Receipts.csv", "CONTROL NFC receipts by payer"),
 ("e5bb", "Results/STANDARD_NFC_Settled_Receipts.csv", "STANDARD NFC receipts by payer"),
 ("e5bb", "Results/R2/Borrower_Transactions.csv", "R2 borrower transactions"),
 ("e5bb", "Results/STANDARD/Borrower_Transactions.csv", "STANDARD borrower transactions"),
 ("e5bb", "Results/R2/Credit_Annual.csv", "R2 credit annual (funds, schedule, FIN ratios)"),
 ("e5bb", "Results/STANDARD/Credit_Annual.csv", "STANDARD credit annual"),
 ("e5bb", "Results/Annual.csv", "annual all cases"),
 ("e5bb", "Results/Cumulative.csv", "cumulative all cases"),
 ("e5bb", "Results/CONTROL_2043_Household.csv", "2043 household chain"),
 ("e5bb", "Results/CONTROL_2043_Transactions.csv", "2043 transactions"),
 ("e5bb", "Results/Household_Sales_2043.csv", "household sales"),
 ("e5bb", "Code/credit_engine.py", "cohort engine (fixed)"),
 ("w9500", "Results/Sector_Ledger.csv", "sector ledger; JOINT case = CONTROL"),
 ("w7432", "Results/External_Gross_Claims.csv", "external gross claims by category"),
 ("w7432", "Results/External_Recognized_Bridge.csv", "identified external position bridge"),
 ("w7432", "Results/trade_offset.csv", "symmetric set-off per year"),
 ("w7432", "Results/Observed_IIP_2025_Changes.csv", "observed IIP change decomposition"),
 ("w7432", "Results/USD_Market_Valuation_Test.csv", "valuation-only test"),
 ("w7432", "Results/Stage_Comparison.csv", "Work stage comparison (opening-only / opening+offset)"),
 ("w7432", "Data/Opening_IIP.csv", "IIP 2025 end opening by instrument"),
 ("w7432", "Data/Currency_Sector_Maturity.csv", "IIP currency x sector"),
 ("w7432", "Data/BOJ_Residency_Cells.csv", "BOJ flow of funds ROW cells"),
 ("w1ea9", "Data/BOP_Primary_FY.csv", "BOP primary income FY2024/25"),
 ("w6d68", "Data/Extracted/sjlong.csv", "BOJ flow of funds extract (independent re-derivation of 12.0506)"),
]
def load(inputs_dir, tag, rel):
    return os.path.join(inputs_dir, tag, FIXED[tag][1], rel)
def rows(inputs_dir, tag, rel):
    with open(load(inputs_dir, tag, rel), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))
def num(s):
    return float(s) if s not in ("", None) else 0.0
