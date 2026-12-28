"""Matched-case comparison in the public fixed environment."""
from pathlib import Path
import sys
import pandas as pd

out,b0,prior,runs=map(Path,sys.argv[1:])
current=pd.read_csv(out/"Candidate_Annual.csv")
original=pd.read_csv(b0/"Public_Baseline_Annual.csv")
old=pd.read_csv(prior/"Candidate_Annual.csv")
base_map={"consumption_volume":"hh_market_consumption_real","household_accrual_income":"hh_accrual_disposable_income",
          "household_consumption_cash_income":"hh_consumption_cash_reference","government_debt":"gov_debt",
          "government_unpaid":"government_unpaid","social_funds_unpaid":"social_unpaid",
          "credit_new_nfc":"firm_credit_approval","nfc_principal_arrears":"firm_arrears","government_interest":"gov_interest"}
original=original.rename(columns=base_map)
original["gov_unpaid_stock"]=original.government_unpaid+original.social_unpaid
original["case"]="B0_"+original.case
original=original.merge(pd.read_csv(out/"B0_Additional_Fixed_Fields.csv"),on=["case","year"],how="left",validate="one_to_one")
old=old[old.case.str.startswith(("B3_","B3CBP_"))].copy()
corr=[]
for tag,t in old.groupby("case"):
    d=runs/("X_"+tag)
    if not (d/"Sector_Book.csv").is_file():
        continue
    s=pd.read_csv(d/"Sector_Book.csv").query('instrument=="BOJLOAN"')
    c=pd.read_csv(d/"Credit_Annual.csv").set_index("year")
    asset=s[s.sector.eq("BOJ")].set_index("year").asset
    bank=s[s.sector.eq("BANK")].set_index("year").liability
    for y,a in asset.items():
        v=c.at[y,"cb_loan_close"] if "cb_loan_close" in c else bank.at[y]
        corr.append((tag,y,a,bank.at[y],v,max(abs(a-bank.at[y]),abs(v-a))))
    select=old.case.eq(tag)
    old.loc[select,"cb_loan"]=old.loc[select,"year"].map(asset)
    for field,column in (("bank_bonds","bonds_close"),("bank_deposits","deposits_close"),
                         ("bank_reserves","reserves_close"),("bank_capital_ratio","capital_ratio"),
                         ("bank_signed_liquidity","signed_liquidity_at_screen"),("firm_loans","loans_nfc_close"),
                         ("firm_credit_approval","approved_nfc"),("firm_credit_request","demand_nfc"),("firm_arrears","arrears_nfc_close")):
        if column in c:
            old.loc[select,field]=old.loc[select,"year"].map(c[column])
    newdata={}
    prof=pd.read_csv(d/"enterprise_profit.csv").query('sector=="NFC"').set_index("year")
    for col,source in (("firm_dividends_declared","dividend_declared"),("firm_deposits","deposits_close")):
        newdata[col]=prof[source]
    plan=pd.read_csv(d/"Corporate_Funding_Plan.csv").set_index("year")
    newdata["maintenance_demand"]=plan.maintenance_demand
    newdata["maintenance_unfunded"]=(plan.maintenance_demand-plan.investment_budget).clip(lower=0)
    cash=pd.read_csv(d/"Native_Government_Cash.csv")
    for field,account in (("government_unpaid","GOV_CENTRAL_LOCAL_POOL"),("social_unpaid","SOCIAL_SECURITY")):
        newdata[field]=cash[cash.account.eq(account)].set_index("year").payables_close
    f=pd.read_csv(d/"F_Rebate_Annual.csv").set_index("year")
    for name in ("planned_rebate","planned_repayment","rebate_booked","repayment_paid","rebate_cash_paid","deferred_balance"):
        if name in f:
            newdata["f_"+name]=f[name]
    for field,values in newdata.items():
        old.loc[select,field]=old.loc[select,"year"].map(values)

pd.DataFrame(corr,columns=["case","year","boj_asset","bank_liability","bank_credit_ledger","max_abs_difference"]).to_csv(out/"Prior_BOJLOAN_Correction.csv",index=False)
annual=pd.concat([original,old,current],ignore_index=True)
annual[["arm","condition"]]=annual.case.str.split("_",n=1,expand=True)
annual=annual[annual.year.between(2027,2055) & ~annual.arm.isin(["OFF","OFF3","DIAGSEED"])]
annual.to_csv(out/"Matched_Annual.csv",index=False,float_format="%.12g")
metrics=[k for k in current if k not in {"case","year","capacity"}]
rows=[]
for (arm,condition),all_years in annual.groupby(["arm","condition"]):
    x=all_years.set_index("year").sort_index()
    if not len(x)==29:
        continue
    for field in metrics:
        y=x[field]
        if y.notna().sum()==0:
            continue
        policy=(arm,condition,field,2055,y.at[2055],int(y.notna().sum()))
        rows.append(policy)
        # Stocks are compared at year-end only.
        stock=("deposits","_stock","_unpaid","_balance","gov_debt","bank_equity","bank_bonds","bank_reserves",
               "firm_loans","firm_arrears","cb_loan","capital_ratio","signed_liquidity")
        if not field.endswith(stock) and y.notna().sum()==29:
            rows.append((arm,condition,field,"2027–2055_sum",y.sum(),29))
    for field in ("real_gdp","nominal_gdp"):
        change=x[field].pct_change().loc[2045:2055].dropna()
        if not change.empty:
            rows.append((arm,condition,field,"worst_change_pct_2045–55",100*change.min(),11))
            rows.append((arm,condition,field,"worst_change_year",change.idxmin(),11))
    inv=x.firm_investment_real
    if inv.notna().sum()==29:
        tail=inv.loc[2045:2055]
        rows += [(arm,condition,"investment","years_below_half_of_2030",(tail<.5*inv.at[2030]).sum(),11),
                 (arm,condition,"investment","years_zero_2045–55",tail.abs().le(1e-8).sum(),11)]
    if x.cb_loan.notna().any():
        rows.append((arm,condition,"cb_loan","max_2027–2055",x.cb_loan.max(),x.cb_loan.notna().sum()))
s=pd.DataFrame(rows,columns=["arm","condition","metric","period","value","observations"])
s.to_csv(out/"Matched_Summary.csv",index=False,float_format="%.12g")
key=["condition","metric","period"]
delta=s.merge(s[s.arm.eq("B0")][key+["value"]].rename(columns={"value":"b0_value"}),on=key,how="inner")
delta["difference"]=delta.value-delta.b0_value
delta.to_csv(out/"Differences_vs_B0.csv",index=False,float_format="%.12g")
comparison=[]
for arm in s.arm.unique():
    if arm=="B0":
        continue
    for (metric,period), g in delta[delta.arm.eq(arm)&delta.value.notna()&delta.b0_value.notna()].groupby(["metric","period"]):
        comparison.append((arm,metric,period,len(g),";".join(sorted(g.condition)),g.value.mean(),g.b0_value.mean(),g.difference.mean()))
pd.DataFrame(comparison,columns=["arm","metric","period","matched_conditions","conditions","candidate_mean","b0_mean","paired_difference_mean"]).to_csv(out/"Matched_Means.csv",index=False,float_format="%.12g")
g=s[s.condition.str.endswith(("_SQ","_F","_N3"))].copy()
g[["scenario","policy"]]=g.condition.str.rsplit("_",n=1,expand=True)
g=g.pivot(index=["arm","scenario","metric","period"],columns="policy",values="value").reset_index()
for policy in ("N3","F"):
    if policy in g and "SQ" in g:
        g[policy+"_minus_SQ"]=g[policy]-g.SQ
g.to_csv(out/"Policy_Differences.csv",index=False,float_format="%.12g")
