"""First year of each event, per arm and case (causal order).  usage: trace_new.py M24AT_RAW NEW_RAW ANNUAL_COMPARISON OUT_DIR"""
import sys
from pathlib import Path
import pandas as pd

BASE, NEW, annual, OUT = map(Path, sys.argv[1:])
A = pd.read_csv(annual)
rows = []
for (arm, case), d in A.groupby(["arm", "case"], sort=False):
    d = d.set_index("year").loc[2027:2055]
    root = BASE / case if arm == "BASE" else NEW / f"{arm}_{case}"
    cr = pd.read_csv(root / "Credit_Annual.csv").set_index("year").reindex(d.index)
    cut = d.firm_credit_request - d.firm_credit_approval
    yoy = d.real_gdp.pct_change() * 100
    inv = d.firm_investment_real
    events = dict(
        government_unpaid_over_10=d.gov_unpaid_new > 10,
        government_delivery_below_1=d.gov_delivery_ratio < 1 - 1e-9,
        central_bank_loan_drawn=d.cb_loan.fillna(0) > 1e-6,
        firm_free_cash_below_1=d.firm_free_cash_open < 1,
        firm_borrowing_starts=d.firm_credit_request > 1,
        firm_credit_cut_by_borrower_limit=(cut > 5) & (cr.cap_borrower_nfc <= d.firm_credit_approval + 1e-6),
        firm_credit_cut_by_bank_liquidity=(cut > 5) & (cr.cap_liquidity <= d.firm_credit_approval + 1e-6),
        firm_arrears_over_1=d.firm_arrears > 1,
        firm_investment_below_half_of_2030=inv < .5 * inv.loc[2030],
        real_gdp_yoy_le_minus2_from_2045=(yoy <= -2) & (yoy.index >= 2045),
    )
    for name, mask in events.items():
        hit = mask[mask.fillna(False)]
        rows.append(dict(arm=arm, case=case, event=name, first_year=int(hit.index[0]) if len(hit) else "", years=int(len(hit))))
pd.DataFrame(rows).to_csv(OUT / "Causal_Trace.csv", index=False)
print(len(rows), "rows")
