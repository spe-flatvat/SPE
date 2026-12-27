"""Supplement raw-ledger checks for the fixed policy and exception readings."""
import csv
import json
import sys
from decimal import Decimal
from pathlib import Path

import pandas as pd

fixed, runs, evidence = map(Path, sys.argv[1:4])
D = Decimal
claim = {key: D(value) for key, value in csv.reader((evidence / "Copay_Method_Reproduction.csv").open())}
rates = {
    "N50CAP_additive_rounded_inputs": str(D("0.146") + claim["window_50_today_caps"] - claim["model_current_law"]),
    "N50CAP_fixed_unrounded_calculation_rounded_to_6dp": str(claim["N50CAP_additive"]),
    "corporate_mainline": "0.218",
    "corporate_DIRECT20": "0.20",
    "corporate_STAT_RATIO": str(D("0.218") * D(20) / D("29.74")),
    "corporate_STAT_NATIONAL": str(D("0.218") *
                                  (D(20) * (1 + D("0.103") + D("0.07")) + D("3.6")) /
                                  D("1.036") / D("29.74")),
}
data = {}
for case in sorted(runs.glob("X_*")):
    tag = case.name[2:]
    if not (case / "Cash_Annual.csv").exists() or not (case / "Kernel_ON_Annual.csv").exists():
        continue
    cash = pd.read_csv(case / "Cash_Annual.csv").set_index("year")
    if cash.index.max() != 2055:
        continue
    deposits = cash.filter(regex=r"^dep_").stack()
    low = float(deposits.min())
    row = {"minimum_cash_deposit": low, "minimum_cash_year_and_sector": [int(deposits.idxmin()[0]), str(deposits.idxmin()[1])],
           "C11_limit": -1e-6, "C11": "PASS" if low >= -1e-6 else "FAIL"}
    negative = float(cash.negative_funding_cases.abs().max())
    row["C12"] = "PASS" if negative <= 1e-8 else "FAIL"
    row["C12_limit"] = 1e-8
    row["C12_maximum_negative_funding_cases"] = negative
    if tag.split("_")[3] == "F":
        f = pd.read_csv(case / "F_Rebate_Annual.csv").set_index("year")
        rebate = float(f.rebate_arrears_close.abs().max())
        row.update(F_deferred_balance_2055=float(f.deferred_balance.at[2055]),
                   F_rebate_arrears_2055=float(f.rebate_arrears_close.at[2055]),
                   F_rebate_arrears_max=rebate, F_rebate_arrears_max_year=int(f.rebate_arrears_close.abs().idxmax()),
                   C18_limit=1e-8, C18="PASS" if rebate <= 1e-8 else "FAIL")
    if tag.endswith("_N3"):
        ltc = pd.read_csv(case / "Public_SS_Annual.csv")
        row["LTC_2026_2027"] = ltc.loc[(ltc.scheme == "LTC") & ltc.year.isin([2026, 2027]),
                                   ["year", "deposit_open", "cash_received", "cash_paid", "deposit_close",
                                    "unpaid_open", "new_unpaid", "old_repaid", "unpaid_close"]].to_dict("records")
    data[tag] = row
fixed_checks = pd.read_csv(fixed / "Results/Checks.csv").set_index("id")
fixed_fails = {}
for check in ("C13", "C13Y", "C18", "C11_GM_OFF", "C12_GM_OFF"):
    fixed_fails[check] = sorted(str(fixed_checks.at[check, "note"]).split(";"))
print(json.dumps({"model_rates": rates, "fixed_self_reported_fail_cases": fixed_fails, "raw_results": data},
                 ensure_ascii=False, indent=2))
