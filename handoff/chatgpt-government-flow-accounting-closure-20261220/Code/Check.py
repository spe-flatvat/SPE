"""Verify accepted cash, arrears and market-value proxy bridges."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

run, upstream, prior, out = map(Path, sys.argv[1:])
tolerance = 1e-8
j = pd.read_csv(run/"accounting_journal.csv")
j["sector"] = j.sector.replace(dict.fromkeys(("SS_PEN","SS_MED","SS_LTC","SS_OTH"),"SS"))
j = j.groupby(["year","sector"]).sum(numeric_only=True).reset_index()
c = pd.read_csv(run/"Cash_Annual.csv").fillna(0).set_index("year")
b = pd.read_csv(run/"Balance_Sheets.csv")
for point in ("open","close"):
    b[point+"_net"] = b[point+"_asset"]-b[point+"_liability"]
b["net_change"] = b.close_net-b.open_net
dep = b[b.instrument.eq("DEP")][["year","sector","net_change"]]
other = b[~b.instrument.eq("DEP")].groupby(["year","sector"])[["open_net","close_net","revaluation"]].sum()
total = b.groupby(["year","sector"])[["open_net","close_net"]].sum()
w = j.merge(dep,on=["year","sector"],validate="one_to_one").set_index(["year","sector"]).sort_index()
w = w.join(other.add_prefix("nondeposit_")).join(total.add_prefix("native_"))
bop = c.bop_ca_financed
w["bop_deposit_delta"] = [bop[y]*{"FIN":-1,"ROW":1}.get(s,0) for y,s in w.index]
w["external_wealth_delta"] = -w.bop_deposit_delta
domestic_funding = j[~j.sector.eq("FIN")].groupby("year").financing_net.sum()
w["funding_with_fin_counterpart"] = [
    -domestic_funding[y] if s=="FIN" else v
    for (y,s),v in w.financing_net.items()
]
w["deposit_expected"] = w.cash_net+w.repayment_net+w.funding_with_fin_counterpart+w.bop_deposit_delta
w["deposit_residual"] = w.net_change-w.deposit_expected
for k, sign in (("pay",-1),("recv",1)):
    z = {}
    for y,s in w.index:
        labels = ("SS_PEN","SS_MED","SS_LTC","SS_OTH") if s=="SS" else (s,)
        z[y,s] = sign*sum(c.at[y,f"{k}_{n}"] for n in labels if f"{k}_{n}" in c)
    w[k+"_stock_signed"] = pd.Series(z)
w["arrears_close_signed"] = w.pay_stock_signed+w.recv_stock_signed
w["arrears_open_signed"] = w.groupby(level="sector").arrears_close_signed.shift(fill_value=0.)
w["arrears_change"] = w.arrears_close_signed-w.arrears_open_signed
w["new_arrears_expected"] = w.transformed_net-w.cash_net-w.closure_memo_net
w["arrears_residual"] = w.arrears_change-w.new_arrears_expected+w.repayment_net
w["counterparty_reclassification"] = w.transformed_net-w.accrual_net+w.noncash_removed
w["recognized_net_lending"] = w.transformed_net-w.closure_memo_net
w["financial_side_variation"] = (w.funding_with_fin_counterpart+w.nondeposit_close_net
                                -w.nondeposit_open_net-w.nondeposit_revaluation)
w["external_close"] = [c.ext_claims_close[y]*{"FIN":1,"ROW":-1}.get(s,0) for y,s in w.index]
w["external_open"] = w.external_close-w.external_wealth_delta
w["financial_wealth_open"] = w.native_open_net+w.arrears_open_signed+w.external_open
w["financial_wealth_close"] = w.native_close_net+w.arrears_close_signed+w.external_close
w["financial_wealth_change"] = w.financial_wealth_close-w.financial_wealth_open
w["unexplained_vs_legacy_accrual"] = w.financial_wealth_change-w.accrual_net-w.nondeposit_revaluation
w["unexplained_after_classification"] = (w.financial_wealth_change-w.recognized_net_lending
                                         -w.financial_side_variation-w.nondeposit_revaluation)
for col in ("deposit_residual","arrears_residual","unexplained_after_classification"):
    maximum=w[col].abs().max()
    print(col,maximum)
    assert maximum<tolerance,(col,maximum)
print("source financial side, unassigned funding/instrument variation",w.financial_side_variation.abs().max())
for sector in ("NFC","UNID"):
    s=w.xs(sector,level="sector")
    print(sector,"largest legacy accrual gap",s.unexplained_vs_legacy_accrual.abs().idxmax(),
          s.unexplained_vs_legacy_accrual.abs().max())
w.to_csv(out/"Sector_Accounting_Bridge.csv")

def annual(path):
    cols=["year","real_gdp","gdp_nominal","gg_pb","HH_disposable","HH_consumption","I_firm","I_gg",
          "capital_open","capital_close","formation_real","depreciation_real","defl"]
    return pd.read_csv(path/"Kernel_ON_Annual.csv")[cols]
a=annual(run)
assert a.year.tolist()==list(range(2026,2056))
assert (a.iloc[0].real_gdp,a.iloc[0].gdp_nominal)==(580.,600.)
for label,path in (("prior",prior),("upstream_only",upstream),("full",run)):
    a2=annual(path).assign(mode=label)
    if label=="prior":
        compare=a2
    else:
        compare=pd.concat([compare,a2],ignore_index=True)
compare.to_csv(out/"Stage_Comparison.csv",index=False)
capital=a[["year","capital_open","capital_close","formation_real","depreciation_real","defl"]].copy()
capital["opening_price_proxy"] = capital.defl.shift().fillna(capital.defl)
capital["opening_nominal_proxy"] = capital.capital_open*capital.opening_price_proxy
capital["closing_nominal_proxy"] = capital.capital_close*capital.defl
capital["formation_nominal_proxy"] = capital.formation_real*capital.defl
capital["cfc_nominal_proxy"] = capital.depreciation_real*capital.defl
capital["opening_stock_revaluation_proxy"] = capital.capital_open*(capital.defl-capital.opening_price_proxy)
capital["residual"] = (capital.closing_nominal_proxy-capital.opening_nominal_proxy
                       -capital.formation_nominal_proxy+capital.cfc_nominal_proxy-capital.opening_stock_revaluation_proxy)
assert capital.residual.abs().max()<tolerance
capital.to_csv(out/"Productive_Capital_Proxy.csv",index=False)

for name,path in (("prior",prior),("upstream_only",upstream),("full",run)):
    t=pd.read_csv(path/"Transactions.csv")
    g=t[t.payer.eq("GOV")&t.item.str.contains("capex_purchase|production_subsidies|gov_")].copy()
    g=g[g.item.ne("gov_to_ss_transfer")]
    records=g.groupby(["year","item"]).amount_nominal_trn.sum().rename("amount_trn").reset_index().assign(stage=name)
    if name=="prior":
        plan=records
    else:
        plan=pd.concat([plan,records],ignore_index=True)
plan.to_csv(out/"Government_Claims_Comparison.csv",index=False)
u=pd.read_csv(run/"Government_Upstream.csv").set_index("year")
actual=plan[plan.stage.eq("full")&plan.item.str.contains("gov_other_outlay")].set_index("year").amount_trn
assert (u.unknown-actual).abs().max()<tolerance
s=compare[compare.year.isin((2027,2055))]
print(s[["year","mode","real_gdp","gdp_nominal","gg_pb"]].to_string(index=False))
