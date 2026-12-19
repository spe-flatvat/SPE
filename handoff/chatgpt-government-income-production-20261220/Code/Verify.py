"""Independent annual expenditure, income, cash and compensation checks."""
from pathlib import Path
import sys

import pandas as pd

full, payroll, prior, out = map(Path,sys.argv[1:])
eps=1e-8
a=pd.read_csv(full/"Kernel_ON_Annual.csv").set_index("year")
p=pd.read_csv(payroll/"Kernel_ON_Annual.csv").set_index("year")
o=pd.read_csv(prior/"Kernel_ON_Annual.csv").set_index("year")
t=pd.read_csv(full/"ledger.csv")
raw=pd.read_csv(full/"Transactions.csv")
f=pd.read_csv(full/"Fiscal_Source_Components.csv").groupby("year").sum(numeric_only=True)
regular=a.loc[2027:].copy()

def near(name, values):
    maximum=values.abs().max()
    print(name, maximum)
    assert pd.notna(maximum) and maximum<eps,(name,maximum)

def flow(table,item,value):
    return table[table.item.eq(item)].groupby("year")[value].sum().reindex(regular.index,fill_value=0.)

near("compensation partition",
     regular.comp_total-regular.gov_compensation-regular.private_wage-regular.private_employer)
near("government compensation components",regular.gov_compensation-regular.gov_wage-regular.gov_employer-regular.gov_imputed)
near("direct payroll claim",regular.gov_wage-flow(t,"government_cash_wage","accrued"))
near("government imputed compensation noncash",flow(t,"government_imputed_compensation","paid"))
near("former government payroll conduit",flow(t,"gov_payroll_via_producer_aggregate","paid"))
near("rent consumption partition",regular.HH_consumption-regular.HH_market_consumption-regular.owner_service)
near("market household spending and patient partition",regular.HH_market_consumption-
     t[t.payer.eq("HH") & t.item.str.startswith(("consumption_incl_vat","patient_charge_within_consumption"))].groupby("year").accrued.sum())
near("compensation income approach",
     regular.gdp_nominal-regular.comp_total-regular.os_total-regular.cfc_model_nominal
     -f.consumption_tax-f.other_tax+(regular.gdp_nominal*0 + flow(raw,"production_subsidies","amount_nominal_trn")))
near("expenditure reconstruction",regular.gdp_nominal-
     (regular.HH_consumption+regular.C_npish+regular.HH_housing_inv+regular.I_firm+regular.I_gg+regular.I_npish
      +regular.G_cash+regular.gov_cfc+regular.X-regular.M))
near("nonmarket modeled production costs",
     regular.gov_output_cost-regular.gov_compensation-regular.gov_intermediate-regular.gov_cfc)
checks=regular[["gov_compensation","gov_wage","gov_employer","gov_imputed","private_wage","private_employer",
                "gov_intermediate","gov_cfc","gov_fiscal_cfc","gov_output_cost","gov_final_before_sales",
                "owner_service","owner_os","owner_cfc","HH_market_consumption","HH_disposable",
                "HH_cash_resource","gdp_nominal","real_gdp"]].copy()
checks["gov_wage_paid"]=flow(t,"government_cash_wage","paid")
checks["gov_wage_unpaid"]=checks.gov_wage-checks.gov_wage_paid
checks["gov_va_cost"]=checks.gov_output_cost-checks.gov_intermediate
checks["government_other_final_before_sales"]=checks.gov_final_before_sales-checks.gov_output_cost
checks.to_csv(out/"Income_Production_Bridge.csv")
cols=["real_gdp","gdp_nominal","gg_pb","HH_consumption","HH_disposable","HH_cash_resource","I_firm","I_gg","capital_close"]
comparison=pd.concat({name:x[cols] for name,x in (("prior",o),("payroll",p),("full",a))},names=["mode"])
comparison.to_csv(out/"Stage_Comparison.csv")
new=t[t.item.str.contains("government_.*_unidentified_payer|other_revenue_unclassified_payer",regex=True)]
new.groupby(["year","payer","payee","item"])[["accrued","paid"]].sum().to_csv(out/"Government_Receipt_Bridge.csv")
summary=comparison.reset_index().query("year in [2027, 2055]")
print(summary[["mode","year","real_gdp","gdp_nominal","gg_pb"]].to_string(index=False))
print("government cash wages",checks.gov_wage.sum(),checks.gov_wage_paid.sum())
print("owner service range",regular.owner_service.min(),regular.owner_service.max())
