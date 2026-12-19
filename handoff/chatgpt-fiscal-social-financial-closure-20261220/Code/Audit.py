"""Reconstruct cash, accrual and financial-wealth evidence from accepted trials."""
from pathlib import Path
import sys

import numpy as np
import pandas as pd

run, prior, out = map(Path, sys.argv[1:])
out.mkdir(exist_ok=True)
fiscal = pd.read_csv(run / "Kernel_ON_Fiscal.csv")
accrual = pd.read_csv(run / "Transactions.csv").rename(columns={"amount_nominal_trn": "amount"})
cash = pd.read_csv(run / "ledger.csv")
repay = pd.read_csv(run / "repayments.csv")
bal = pd.read_csv(run / "Balance_Sheets.csv")
annual_cash = pd.read_csv(run / "Cash_Annual.csv").fillna(0)
medical = pd.read_csv(run / "Medical_Claims.csv")

def group(t, sector, value, side):
    return t[t[side].eq(sector)].groupby("year")[value].sum()

def net(t, sector, value):
    return group(t, sector, value, "payee").subtract(group(t, sector, value, "payer"), fill_value=0)

def unid(root, case):
    a = pd.read_csv(root/"Transactions.csv").rename(columns={"amount_nominal_trn":"accrued"})
    c = pd.read_csv(root/"ledger.csv")
    r = pd.read_csv(root/"repayments.csv")
    frames = []
    for t, measure in ((a,"accrued"), (c,"paid"), (r,"paid")):
        u = t[t.payer.eq("UNID") ^ t.payee.eq("UNID")].copy()
        u["direction"] = np.where(u.payee.eq("UNID"), "in", "out")
        u["counterparty"] = np.where(u.payee.eq("UNID"), u.payer, u.payee)
        g = u.groupby(["year","direction","counterparty","item"])[measure].sum().reset_index()
        g["stage"] = case
        g["basis"] = ("repayment" if t is r else measure)
        frames.append(g.rename(columns={measure:"amount"}))
    return pd.concat(frames, ignore_index=True)

unid_table = pd.concat([unid(prior,"prior"),unid(run,"closure")],ignore_index=True)
unid_table.to_csv(out/"UNID_Counterparty.csv",index=False)
stocks = bal[bal.instrument.eq("DEP") & bal.sector.eq("UNID")].set_index("year")
u = pd.DataFrame({"opening":stocks.open_asset,"closing":stocks.close_asset})
u["net_current_cash"] = net(cash,"UNID","paid")
u["net_repayment_cash"] = net(repay,"UNID","paid").reindex(u.index).fillna(0.)
u["unexplained_deposit_change"] = u.closing-u.opening-u.net_current_cash-u.net_repayment_cash
u.to_csv(out/"UNID_Deposit_Bridge.csv")
assert u.unexplained_deposit_change.abs().max()<1e-8

def aggregate(names, t, side):
    return t[side].isin(names)

schemes = ("SS_PEN","SS_MED","SS_LTC","SS_OTH")
gov = {"GOV",*schemes}
gg = fiscal[fiscal.scope.eq("GENERAL_GOVERNMENT")].set_index("year")
pub = fiscal[fiscal.scope.isin(["CENTRAL","LOCAL","SOCIAL_SECURITY"])].groupby("year").sum(numeric_only=True)
g = gg[["pb","primary_revenue","primary_expenditure","uncovered_need","debt_close"]].copy()
g["internal_transfer_fiscal_expense_eliminated"] = pub.primary_expenditure-gg.primary_expenditure
g["internal_transfer_fiscal_receipt_eliminated"] = pub.primary_revenue-gg.primary_revenue
for t, value, label, names in ((accrual,"amount","accrual",{"GOV","SS"}),(cash,"paid","cash",gov)):
    p, q = aggregate(names,t,"payer"), aggregate(names,t,"payee")
    for mask, name in ((p&q&t.item.eq("gov_to_ss_transfer"),"gov_to_ss"),
                       (p&~q&t.item.ne("gg_interest_paid"),"primary_out"),
                       (~p&q&t.item.ne("gg_interest_received"),"primary_in"),
                       (p&t.item.eq("gg_interest_paid"),"interest_paid")):
        g[label+"_"+name] = t[mask].groupby("year")[value].sum()
g["cash_primary_balance"] = g.cash_primary_in-g.cash_primary_out
central = fiscal[fiscal.scope.eq("CENTRAL")].set_index("year")
gov_bond = bal[bal.instrument.eq("BOND") & bal.sector.eq("GOV")].set_index("year")
g["central_net_issuance_fiscal"] = central.net_issuance
g["central_net_redemption_fiscal"] = central.net_redemption
g["central_gov_bond_liability_change"] = gov_bond.close_liability-gov_bond.open_liability
g["central_issuance_less_bond_change"] = g.central_net_issuance_fiscal-g.central_gov_bond_liability_change
g.to_csv(out/"Consolidated_Fiscal.csv")

scheme_rows=[]
for name in schemes:
    for side in ("payer","payee"):
        s = cash[cash[side].eq(name)].groupby(["year","item"])[["accrued","paid"]].sum().reset_index()
        scheme_rows.append(s.assign(scheme=name,direction="out" if side=="payer" else "in"))
pd.concat(scheme_rows,ignore_index=True).to_csv(out/"Scheme_Flows.csv",index=False)

m = medical[["year","baseline_patient_model_trn","baseline_insurance_and_public_model_trn","baseline_medical_bill_trn"]].set_index("year").copy()
selectors = [
 ("patient",cash.item.eq("patient_charge_within_consumption")),
 ("insurer_provider",cash.payer.eq("SS_MED")&cash.payee.eq("NFC")&cash.item.str.startswith("ss_inkind_market")),
 ("public_insurer",cash.payer.eq("GOV")&cash.payee.eq("SS_MED")&cash.item.eq("gov_to_ss_transfer")),
]
for label, mask in selectors:
    for value in ("accrued","paid"):
        m[label+"_"+value] = cash[mask].groupby("year")[value].sum()
    m[label+"_unpaid"] = m[label+"_accrued"]-m[label+"_paid"]
m["provider_receipts"] = m.patient_paid+m.insurer_provider_paid
m["model_patient_unmapped"] = m.baseline_patient_model_trn-m.patient_accrued
m.to_csv(out/"Medical_Payment_Chain.csv")

# Cash counterpart and foreign position by construction. Distinguish the
# incremental diagnostic from the observed, all-sector market-value NIIP.
external = annual_cash.set_index("year")[["ext_claims_close","bop_ca_financed","dep_ROW"]].copy()
external["ext_open"] = external.ext_claims_close.shift(fill_value=0.)
external["row_net_liability_close"] = external.ext_claims_close
external["fin_deposit_counterpart_flow"] = external.bop_ca_financed
external["row_cash_current_account"] = -net(cash,"ROW","paid")
external["row_flow_gap"] = external.row_cash_current_account-external.bop_ca_financed
external["stock_gap"] = external.ext_claims_close-external.ext_open-external.bop_ca_financed
assert external[["row_flow_gap","stock_gap"]].abs().to_numpy().max()<1e-8
external.to_csv(out/"External_Counterparts.csv")

# Apply arrears and the paired external claim to the native instrument stocks.
# The independently measured accrual residual is retained. Capital is a
# separate real productive stock, with no invented sector-level market prices.
for pos in ("open","close"):
    bal[pos+"_net"] = bal[pos+"_asset"]-bal[pos+"_liability"]
bal = bal.groupby(["year","sector"])[["open_net","close_net","revaluation"]].sum().reset_index()
stock_rows=[]
for sector,s in bal.groupby("sector"):
    z = s.set_index("year").copy()
    ac = annual_cash.set_index("year")
    names = schemes if sector=="SS" else (sector,)
    for label,prefix in (("payable","pay_"),("receivable","recv_")):
        z[label+"_close"]=sum((ac.get(prefix+k,pd.Series(0.,index=ac.index)) for k in names))
        z[label+"_open"]=z[label+"_close"].shift(fill_value=0.)
    sign = {"FIN":1,"ROW":-1}.get(sector,0)
    z["external_net_open"]=sign*external.ext_open
    z["external_net_close"]=sign*external.ext_claims_close
    for p in ("open","close"):
        z["financial_wealth_"+p]=z[p+"_net"]+z["receivable_"+p]-z["payable_"+p]+z["external_net_"+p]
    z["wealth_change"]=z.financial_wealth_close-z.financial_wealth_open
    z["native_net_accrual"]=net(accrual,sector,"amount").reindex(z.index).fillna(0.)
    z["unexplained_vs_native_accrual"] = z.wealth_change-z.native_net_accrual-z.revaluation
    stock_rows.append(z.assign(sector=sector).reset_index())
pd.concat(stock_rows,ignore_index=True).to_csv(out/"Financial_Wealth_Bridge.csv",index=False)
print("UNID maximum unexplained deposit change",u.unexplained_deposit_change.abs().max())
print("external maximum residual",external[["row_flow_gap","stock_gap"]].abs().to_numpy().max())
print("2055 fiscal",g.iloc[-1].to_dict())
print("2055 medical",m.iloc[-1].to_dict())
