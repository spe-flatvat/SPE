"""Demand/capacity structure and independent identity checks.  usage: structure.py LABEL=RUNDIR ...  -> out/Structure_Annual.csv, out/Identity_Checks.csv"""
import sys
from pathlib import Path
import pandas as pd, numpy as np
rows=[]; checks=[]
for arg in sys.argv[1:]:
    label,d=arg.split('=',1); d=Path(d)
    k=pd.read_csv(d/'Kernel_ON_Annual.csv').set_index('year'); k=k[k.index>2026]
    c=pd.read_csv(d/'Credit_Annual.csv').set_index('year').reindex(k.index)
    v=pd.read_csv(d/'Volume_Measure_Annual.csv').set_index('year').reindex(k.index)
    e=pd.read_csv(d/'External_Finance_Annual.csv').set_index('year').reindex(k.index)
    P=k.defl
    s=pd.DataFrame(index=k.index)
    s['capacity']=k.capacity; s['desired_real']=k.desired_real; s['real_volume']=k.real_volume
    s['real_gdp']=v.real_gdp_constant_price; s['desired_over_capacity']=k.desired_real/k.capacity; s['utilization']=k.real_volume/k.capacity
    s['private_scale']=k.RAT_scale
    # demand orders in model real units (gross of import content)
    s['gov_orders_protected']=(k.G_cash+k.G_noncash_cfc+k.I_gg)/P
    s['npish_protected']=(k.C_npish+k.I_npish)/P
    s['export_orders']=k.EX_order_nominal/P; s['export_delivered']=k.X/P
    s['hh_consumption_desired']=k.HH_C_financed/P; s['hh_consumption']=k.HH_consumption/P
    s['hh_housing_desired']=k.HH_I_financed/P
    s['firm_orders']=(k.F_fin_repl+k.F_fin_exp)/P; s['firm_expansion_orders']=k.F_fin_exp/P; s['firm_delivered']=k.I_firm/P
    s['firm_unfunded']=k.F_unfunded/P; s['firm_expected_output']=k.F_Yexp_real
    s['hh_disposable_real']=k.HH_disposable/P; s['hh_saving_nominal']=k.HH_saving; s['hh_deposits']=k.DEP_HH
    s['hh_deposits_over_gdp']=k.DEP_HH/k.gdp_nominal; s['price_deflator']=P
    s['gov_share_of_capacity']=s.gov_orders_protected/k.capacity; s['export_order_share_of_capacity']=s.export_orders/k.capacity
    s['firm_investment_real']=k.capital_firm_real; s['formation_real']=k.formation_real; s['depreciation_real']=k.depreciation_real
    s['capital_close']=k.capital_close; s['government_debt']=k.gg_debt; s['government_unpaid']=k.AP_GOV
    s['household_income']=k.HH_disposable; s['nominal_gdp']=k.gdp_nominal
    s['market_consumption_real']=v.market_volume_constant_price
    s['credit_demand']=c.get('demand_nfc'); s['credit_approval']=c.approved_nfc; s['credit_execution']=c.executed_nfc; s['nfc_arrears']=c.arrears_nfc_close
    s['export_claim']=e.closing_export_claim
    rows.append(s.reset_index().assign(case=label))
    # independent identities
    prod=580*k.b10_technology*k.b10_disruption*k.b10_labor_index**0.65
    # capital exponent and reference stock are read back, not assumed
    ratio=(k.capacity/prod)**(1/0.35); ref=(k.b10_capital_open-k.b10_damage)/ratio
    roll=k.capital_close-(k.capital_open-k.depreciation_real+k.formation_real-k.b10_damage+k.b10_repair)
    carry=k.capital_open-k.capital_close.shift()
    dep_rate=k.depreciation_real/k.capital_open
    checks.append(dict(case=label,first_year=int(k.index.min()),last_year=int(k.index.max()),
        capital_reference_min=ref.min(),capital_reference_max=ref.max(),depreciation_rate_min=dep_rate.min(),depreciation_rate_max=dep_rate.max(),
        capital_roll_max=roll.abs().max(),capital_carry_max=carry.abs().max(),
        nominal_expenditure_identity_max=v.gdp_components_residual.abs().max() if 'gdp_components_residual' in v else np.nan,
        output_minus_min_capacity_demand_max=(k.real_volume-np.minimum(k.capacity,k.desired_real)).abs().max(),
        years=len(k),years_at_capacity=int(((k.real_volume-k.capacity).abs()<1e-6).sum()),
        years_desired_above_capacity=int((k.desired_real>k.capacity+1e-6).sum())))
pd.concat(rows).to_csv('out/Structure_Annual.csv',index=False,float_format='%.6f')
ch=pd.DataFrame(checks); ch.to_csv('out/Identity_Checks.csv',index=False,float_format='%.6g')
print(ch.T.to_string())
