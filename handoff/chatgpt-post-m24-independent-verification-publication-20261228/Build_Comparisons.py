"""Compare eligible observations without mixing B0 and diagnostic data."""
from pathlib import Path
import sys
import pandas as pd

out, b0, fixed = map(Path,sys.argv[1:])
derived=pd.read_csv(out/"Candidate_Annual.csv")
public=pd.read_csv(b0/"Public_Baseline_Annual.csv").set_index(["case","year"])
mapping={
 "real_gdp":"real_gdp","nominal_gdp":"nominal_gdp",
 "hh_accrual_disposable_income":"household_accrual_income",
 "hh_market_consumption_real":"consumption_volume",
 "hh_consumption_cash_reference":"household_consumption_cash_income", "gov_debt":"government_debt",
 "gov_unpaid_stock":None,"bank_equity":None,"gov_interest":"government_interest",
}
rows=[]
for case,g in derived.groupby("case"):
    base=case.split("_",1)[1]
    if base not in public.index.get_level_values(0):
        continue
    g=g.set_index("year")
    f=public.loc[base].loc[2027:2055]
    for key,col in mapping.items():
        if key=="gov_unpaid_stock":
            comp=f.government_unpaid+f.social_funds_unpaid
        elif col is None or col not in f:
            continue
        else:
            comp=f[col]
        series=g[key]
        for period,a,b in [("2055",series.at[2055],comp.at[2055])] + (
                [] if key in {"gov_debt","gov_unpaid_stock","bank_equity"} else [("2027–2055",series.sum(),comp.sum())]):
            rows.append(dict(case=case,baseline=base,metric=key,period=period,value=a,baseline_value=b,
                             delta=a-b,relative=(a-b)/abs(b) if b else None))
pd.DataFrame(rows).to_csv(out/"Same_Environment_B0_Comparison.csv",index=False,float_format="%.12g")
checks=pd.read_csv(fixed/"Case_Summary.csv")
cols=[c for c in checks if c in {"tag","arm","policy","growth","crisis","gov_unpaid_stock_2055","gov_debt_2055",
                              "cum_cb_interest","cb_loan_max","cum_real_gdp","firm_investment_stop_years",
                              "cum_hh_consumption_real","cum_firm_investment_real"}]
checks[checks.arm.isin(["B0L01","B3CB2","B3CBR175","B4CBP","B4"])][cols].to_csv(
      out/"Earlier_Sensitivity_Separate_Environment.csv",index=False)
