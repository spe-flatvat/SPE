"""Build comparable case totals, financing ledgers and 30-year public-data candidates."""
import sys
from pathlib import Path

import pandas as pd

out, baseline, sensitivity = map(Path, sys.argv[1:4])
annual = pd.read_csv(out / "Annual_Comparison.csv")
totals, anchors, cases = [], [], []
for (arm, case), table in annual.groupby(["arm", "case"]):
    table = table.set_index("year").sort_index()
    directory = (baseline / case if arm == "B0" else
                 sensitivity / ("ABC_" + case) if arm == "GovernmentSensitivity"
                 else out / "Raw" / (arm + "_" + case))
    kernel = pd.read_csv(directory / "Kernel_ON_Annual.csv", low_memory=False).query("year == 2026").iloc[0]
    anchors.append(dict(arm=arm, case=case, year=2026, gdp=kernel.real_gdp,
                        capacity=kernel.capacity,
                        firm_formation=kernel.capital_firm_real, government_debt=kernel.gg_debt,
                        government_unpaid=kernel.AP_GOV))
    last = table.loc[2055]
    cases.append(dict(arm=arm, case=case, years=30, gdp_2055=last.gdp,
                      real_gdp_sum=kernel.real_gdp + table.gdp.sum(),
                      market_volume_sum_2027_2055=table.market_volume.sum(),
                      domestic_credit_sum=table.bank_credit.sum(),
                      bank_government_purchase_sum=table.bank_bond_purchase.sum(),
                      export_claim_2055=last.export_claim, government_debt_2055=last.government_debt,
                      government_unpaid_2055=last.government_unpaid, bank_equity_min=table.bank_equity.min(),
                      max_irr_indicator=table.irr_indicator.max(), cb_draw_sum=table.cb_draw.sum(min_count=1)))
    if not case.endswith("_F"):
        continue
    totals.append(dict(arm=arm, case=case, **{
        field: table[field].sum() for field in (
            "f_planned_rebate", "f_planned_repayment", "f_rebate_cash_paid", "f_repayment_paid", "f_free_cash",
            "debt_new_financing_issue", "debt_refunding_issue", "debt_extra_redemption")},
        deferred_2055=last.f_deferred_balance))
cases = pd.DataFrame(cases)
cases.to_csv(out / "Case_Summary.csv", index=False)
public = pd.concat([pd.DataFrame(anchors), annual], ignore_index=True).sort_values(["arm", "case", "year"])
public.to_csv(out / "Candidate_Annual_30Y.csv", index=False)
pd.DataFrame(totals).to_csv(out / "F50_50_Ledger.csv", index=False)
financing = cases.set_index(["case", "arm"]).bank_government_purchase_sum.unstack()
for arm in ("FINAL50", "FINAL100", "GovernmentSensitivity"):
    if arm in financing:
        financing[arm + "_minus_B0"] = financing[arm] - financing.B0
financing.to_csv(out / "Bank_Financing_Comparison.csv")
