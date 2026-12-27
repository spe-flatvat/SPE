"""Summarize accounting contributions, screening pathways and numeric reproducibility."""
import sys
from pathlib import Path
import pandas as pd

out, old, new, fixed = map(Path, sys.argv[1:])
d = pd.read_csv(out/"GDP_Contributions.csv")
m = pd.read_csv(out/"Policy_Differences.csv")
bounds = pd.read_csv(out/"Environment_Differences.csv")
main = d[d.case.str.fullmatch(r"(G0|GM)_(PZ|NA|CP|TW)_P_(F|N3)")]
drivers = ["household_consumption","npish_consumption","firm_investment","other_investment",
           "government_consumption","net_exports","domestic_delivery_gap"]
rows=[]
for key,x in main.groupby("case"):
    case=x.iloc[0].comparator
    reproducibility=bounds[(bounds.case.isin([key,case])) & bounds.metric.eq("real_gdp")]
    norm=m[(m.case==key)&(m.metric=="real_gdp")&(m.period=="2027–2055")].iloc[0]
    end=m[(m.case==key)&(m.metric=="real_gdp")&(m.period=="2055")].iloc[0]
    row = dict(case=key, comparator=case,cumulative_real_gap=x.real_gap.sum(),cumulative_real_percent=norm.relative*100,
          real_gap_2055=end.delta,real_gap_2055_percent=end.relative*100,
          environment_annual_width_sum=float(reproducibility.max_abs.sum()),
          environment_width_conservative_29years=29*float(reproducibility.max_abs.sum()),
          maximum_nominal_bridge_residual=x.nominal_residual.abs().max(),maximum_real_bridge_residual=x.real_residual.abs().max(),
          capacity_years=int((x.branch=="CAPACITY").sum()),sq_capacity_years=int((x.sq_branch=="CAPACITY").sum()))
    row.update({k: x[k+"_real_at_sq_deflator"].sum() for k in drivers})
    row.update(price_wedge=x.wedge_effect.sum(),deflator=x.deflator_effect.sum())
    rows.append(row)
pd.DataFrame(rows).to_csv(out/"GDP_Drivers_Summary.csv",index=False,float_format="%.12g")
rows=[]
for tag in ("GM_PZ_P_N3","GM_TW_P_N3","GM_NA_P_N3","GM_CP_P_N3"):
    for label,root in (("M24ar",old),("M24at",new)):
        root=root/("X_"+tag)
        if not (root/"Kernel_ON_Annual.csv").is_file(): continue
        v=pd.read_csv(root/"Volume_Measure_Annual.csv").set_index("year").loc[2027:2055]
        k=pd.read_csv(root/"Kernel_ON_Annual.csv").set_index("year")
        c=pd.read_csv(root/"Credit_Annual.csv").set_index("year")
        z=k.loc[2030:2055].I_firm.abs().le(1e-8)
        zero=int(z[z].index[0]) if z.any() else None
        vals=dict(case=tag,version=label,first_investment_zero=zero,
                  gdp_year_of_biggest_decline=v.real_gdp_constant_price.pct_change().idxmin(),
                  gdp_biggest_yoy_decline=v.real_gdp_constant_price.pct_change().min(),
                  real_gdp_2055=v.real_gdp_constant_price.at[2055],
                  real_gdp_cum=v.real_gdp_constant_price.sum())
        if zero:
            vals.update(gdp_yoy_at_stop=v.real_gdp_constant_price.pct_change().at[zero],
                        borrower_limit=c.debt_nfc_limit.at[zero],debt_at_screen=c.debt_nfc_at_screen.at[zero],
                        credit_demand=c.demand_nfc.at[zero],credit_executed=c.executed_nfc.at[zero],
                        credit_reason=c.bank_nfc_screen_reason.at[zero],
                        bank_capital_cap=c.cap_capital.at[zero],bank_liquidity_cap=c.cap_liquidity.at[zero],
                        arrears_at_stop=c.arrears_nfc_close.at[zero],
                        replacement_shortfall=k.capital_replacement_shortfall.at[zero])
        rows.append(vals)
pd.DataFrame(rows).to_csv(out/"Investment_Stop_Comparison.csv",index=False,float_format="%.12g")
rows=[]
for case in sorted(m[m.metric.eq("real_gdp")].case.unique()):
    if not case.endswith("_P_F"): continue
    root=new/("X_"+case)
    if not (root/"F_Rebate_Annual.csv").exists(): root=old/("X_"+case)
    f=pd.read_csv(root/"F_Rebate_Annual.csv")
    rows.append(dict(case=case,planned_rebate=f.planned_rebate.sum(),planned_repayment=f.planned_repayment.sum(),
                     cash_paid=f.rebate_cash_paid.sum()+f.rebate_old_arrears_paid.sum(),
                     repayment_paid=f.repayment_paid.sum(),deferred_close=f.deferred_balance.iloc[-1],
                     max_unpaid=f.rebate_arrears_close.abs().max()))
pd.DataFrame(rows).to_csv(out/"F_Allocation.csv",index=False,float_format="%.12g")
