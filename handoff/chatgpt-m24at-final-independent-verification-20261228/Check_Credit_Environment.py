"""Check PRIOR screening independently against the enterprise ledger and locate cross-environment differences."""
import csv
import json
import sys
from pathlib import Path

import pandas as pd

fixed, old, runs, evidence = map(Path, sys.argv[1:])
sources = ["Credit_Annual", "Kernel_ON_Annual", "Volume_Measure_Annual", "enterprise_profit",
           "Cash_Annual", "Government_Market", "Public_SS_Annual", "Bank_Income_Annual"]
checks, differences = [], []
with (evidence / "Representative_Reuse_Results.csv").open("w", newline="") as handle:
    writer = csv.writer(handle)
    writer.writerow(["case", "economic_csv_byte_match", "compared", "differing", "hint"])
    for path in sorted(runs.glob("X_*")):
        tag = path.name[2:]
        if not (path / "Kernel_ON_Annual.csv").is_file():
            continue
        if tag in {"GM_PZ_P_SQ", "GM_PZ_P_F", "G0_PZ_P_N3"}:
            ignore = {"Credit_Annual.csv", "Credit_Choice.csv", "Capacity_Choice.csv",
                      "Corporate_Funding_Plan.csv", "Intraperiod_NFC_Cash.csv"}
            other = old / path.name
            match, total, diff = 0, 0, []
            for file in sorted(path.glob("*.csv")):
                if file.name in ignore or not (other/file.name).is_file():
                    continue
                total += 1
                if file.read_bytes() == (other/file.name).read_bytes():
                    match += 1
                else:
                    diff.append(file.name)
            writer.writerow([tag, match, total, total-match, "|".join(diff)])
        credit = pd.read_csv(path / "Credit_Annual.csv").set_index("year").loc[2027:2055]
        accrual = pd.read_csv(path / "enterprise_profit.csv").query('sector == "NFC"').set_index("year")
        base = (accrual.entrepreneurial_profit - accrual.tax_accrued + accrual.cfc).clip(lower=0)
        expected = base.shift().loc[2027:2055]
        check = {
            "case": tag, "fixed_base_2026": float(base.loc[2026]),
            "lag_max_difference": float((credit.screening_base_nfc - expected).abs().max()),
            "current_basis_max_difference": float((credit.screening_base_nfc_current_year - base).loc[2027:2055].abs().max()),
            "six_times_max_difference": float((credit.debt_nfc_limit - expected*6).abs().max()),
            "partial_limit_active_years": int(credit.partial_limit_nfc.ne(0).sum()),
            "wrong_reference_rows": int((credit.screening_reference != "PRIOR_YEAR").sum()),
        }
        check["PASS"] = (len(credit) == 29 and check["wrong_reference_rows"] == 0
                         and all(check[k] <= 1e-8 for k in ("lag_max_difference",
                                                            "current_basis_max_difference",
                                                            "six_times_max_difference")))
        checks.append(check)
        raw = fixed / "Raw" / tag
        for name in sources:
            p, q = (root / (name + ".csv") for root in (path, raw))
            if not p.exists() or not q.exists():
                continue
            a, b = pd.read_csv(p), pd.read_csv(q)
            keys = ["year"] + [key for key in ("sector", "scheme", "account") if key in a and key in b]
            a, b = a.set_index(keys), b.set_index(keys)
            if a.index.has_duplicates or b.index.has_duplicates:
                continue
            for key in a.select_dtypes("number").columns.intersection(b.select_dtypes("number").columns):
                left, right = a[key].align(b[key], join="outer")
                d = (left - right).abs()
                if not d.notna().any():
                    continue
                delta = d[d > 0]
                material = d[d > 1e-8]

                def year(index):
                    if index is None:
                        return None
                    return index[0] if isinstance(index, tuple) else index

                differences.append(dict(case=tag, table=name, field=key,
                                        first_nonzero_year=year(delta.index[0]) if len(delta) else None,
                                        first_over_1e_8_year=year(material.index[0]) if len(material) else None,
                                        max_abs=d.max(), max_year=year(d.idxmax()),
                                        missing=int((left.isna() ^ right.isna()).sum())))

pd.DataFrame(checks).to_csv(evidence / "Credit_Reference_Checks.csv", index=False, float_format="%.14g")
pd.DataFrame(differences).to_csv(evidence / "Environment_Raw_Differences.csv", index=False, float_format="%.12g")
