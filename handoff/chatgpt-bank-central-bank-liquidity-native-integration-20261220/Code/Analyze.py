"""Build comparison from fixed D2 tables and accepted native years."""
from pathlib import Path
import sys

import numpy as np
import pandas as pd

root, target = map(Path, sys.argv[1:])
fixed = root/"inputs/handoff/chatgpt-cross-agent-credit-loss-native-integration-20261220/Results"
runs = root/"bank-cb-runs"
out = target/"Results"
checks = []


def load(folder, name):
    return pd.read_csv(folder/(name+".csv"))


def indexed(folder, name):
    return load(folder, name).set_index("year")


def check(case, label, residual, tol=1e-8):
    a = pd.Series(np.atleast_1d(residual)).dropna()
    value = a.abs().max() if len(a) else np.nan
    checks.append((case,label,value,tol,"PASS" if value <= tol else "FAIL"))


def output(data, filename):
    data.to_csv(out/(filename+".csv"),float_format="%.14g",index=False)


fields = """gdp_nominal real_gdp capacity capital_close HH_consumption HH_market_consumption
I_firm HH_disposable AP_GOV AR_HH DEP_HH DEP_NFC gg_debt gg_pb""".split()
bank_fields = """executed_total executed_hh executed_nfc demand_hh demand_nfc
approved_hh approved_nfc reserves_open_proxy reserves_close deposits_open deposits_close
equity_open equity_close assets_close bonds_open bonds_close bank_cash_flow
legacy_deposit_net legacy_loan_net_hh legacy_loan_net_nfc bond_net
cash_net_before_reserve_memo deposits_created deposits_destroyed reserve_leak_memo
dividends_declared dividends_paid dividends_payable_close cap_capital cap_liquidity
loss_provision_close loss_cash_effect""".split()

base = load(fixed,"Annual").set_index(["case","year"])
base_bank = load(fixed,"Bank_Provision_and_Capacity").set_index(["case","year"])
fixed_cash = load(fixed,"Sector_Cash_Annual").set_index(["case","year"])
prior = {}
for c in ("C1","C2"):
    a=base.loc[c+"D2",fields+["government_unraised","government_issue","bond_fin_close"]]
    b=base_bank.loc[c+"D2"].reindex(columns=bank_fields)
    prior[c] = a.join(b)
    prior[c]["other_liability_unidentified"] = b.assets_close-b.deposits_close-b.equity_close-b.dividends_payable_close
    prior[c]["bond_excluded_scope"] = a.bond_fin_close-b.bonds_close
    prior[c]["bop_auto"] = fixed_cash.loc[c+"D2","bop_ca_financed"]

series = []
ledgers = []
stocks = []
portfolio_rows = []
other_rows = []
funding_flows = []
comparisons = {}
for name in ("C1M1","C2M1","C1M2","C1OFF"):
    folder=runs/name
    if not (folder/"Kernel_ON_Annual.csv").exists():
        checks.append((name,"Missing complete output",1,0,"STOP"))
        continue
    c=name[:2]
    annual=indexed(folder,"Kernel_ON_Annual")
    fiscal=indexed(folder,"Government_Market")
    cash=indexed(folder,"Cash_Annual")
    bank=indexed(folder,"Credit_Annual")
    it=indexed(folder,"Iterations").groupby(level=0).tail(1)
    bond=load(folder,"Balance_Sheets").query("instrument == 'BOND'")
    fin_bond=bond[bond.sector.eq("FIN")].set_index("year").close_asset
    panel=annual[fields].join(bank[bank.columns.difference(annual.columns,sort=False)])
    panel["government_unraised"]=fiscal.unraised
    panel["government_issue"]=fiscal.settled
    panel["bond_fin_close"]=fin_bond
    panel["bop_auto"]=cash.bop_ca_financed
    panel["other_liability_unidentified"]=panel.assets_close-panel.deposits_close-panel.equity_close-panel.dividends_payable_close
    panel["bond_excluded_scope"]=panel.bond_fin_close-panel.bonds_close
    panel["Customer_Sales"]=indexed(folder,"Bond_Sales").sold
    panel["nominal_deflator"]=panel.gdp_nominal/panel.real_gdp
    panel["real_hh"]=panel.HH_consumption/panel.nominal_deflator
    panel["real_firm"]=panel.I_firm/panel.nominal_deflator
    active = panel.loc[2027:2055]
    check(name,"year count",int(list(panel.index)!=list(range(2026,2056))),0)
    check(name,"anchor",panel.loc[2026,["gdp_nominal","real_gdp"]]-[600.,580.],0)
    check(name,"no auto BOP",panel.bop_auto,0)
    check(name,"no reserve supply and underwriting",fiscal.reserves_added+fiscal.boj_underwriting,0)
    check(name,"one commit per year",29-(bank.status=="COMMITTED").sum(),0)
    for k in it.filter(regex="residual$|cash_fiscal_delta"):
        check(name,"accepted "+k,it[k],1e-12 if k=="price_identity_residual" else 1e-8)
    for sector in ("HH","NFC","ROW"):
        check(name,"nonnegative cash "+sector,cash["dep_"+sector].clip(upper=0))
    check(name,"issuer bonds matched",bond.groupby("year").close_asset.sum()-bond.groupby("year").close_liability.sum())
    check(name,"reserve roll",active.reserves_close-active.reserves_open_proxy-active.bank_cash_flow+active.reserve_leak_memo)
    check(name,"deposit roll",active.deposits_close-active.deposits_open-active.legacy_deposit_net-active.deposits_created+active.deposits_destroyed)
    check(name,"one for one loan deposit",active.executed_total-active.deposits_created)
    check(name,"dividend claims roll",active.dividends_payable_close-active.dividends_payable_close.shift(fill_value=0)-active.dividends_declared+active.dividends_paid)
    check(name,"arrears roll",cash.payables_close.diff()-cash.new_unpaid+cash.repaid)
    scope = load(folder,"Sector_Book")
    ins = scope.query("sector == 'INS_PENSION' and instrument == 'BOND'").set_index("year").asset
    check(name,"FIN scope difference equals incremental pension bonds",active.bond_excluded_scope-ins+ins.loc[2026])
    gov = indexed(folder,"Government_Market")
    sales = indexed(folder,"Bond_Sales")
    panel["primary_bond_bank"]=gov.fin_actual
    panel["primary_bond_ins"]=gov.ins_actual
    panel["primary_gov_bank_deposit"]=gov.bank_deposit_creation
    panel["customer_bond_sale_reserve"]=sales.reserve_change
    panel["customer_bond_sale_dep"]=sales.fin_deposit_liability_change
    check(name,"customer sale reserve zero",sales.reserve_change,0)
    check(name,"customer sale deposit counterpart",sales.sold+sales.fin_deposit_liability_change)
    central = scope.query("instrument == 'RESERVES'").groupby("year")[["asset","liability"]].sum()
    check(name,"central bank reserve accounting pair",central.asset-central.liability)
    panel["existing_boj_paired_reserve_book"]=central.liability
    panel["next_capacity"]=panel.capacity.shift(-1)
    panel["unidentified_liability_change"]=panel.other_liability_unidentified.diff()
    panel["reserve_change"]=panel.reserves_close-panel.reserves_open_proxy
    data=panel.reset_index().assign(case=name)
    series.append(data)
    if name.endswith("OFF"):
        delta=panel[prior[c].columns]-prior[c]
        check(name,"D2 fixed delivered tables equality",delta.to_numpy().ravel())
        continue
    for col in ("facility_draw","facility_borrowing","facility_interest","facility_collateral_locked","facility_principal_paid"):
        check(name,col,active[col],0)
    check(name,"dividend current/prior sum",active.dividend_current_paid+active.dividend_prior_paid-active.dividends_paid)
    check(name,"invoice dividend stock",active.dividend_invoice_close-active.dividends_payable_close)
    check(name,"no second equity dividend charge",active.equity_close-active.equity_open-
          active.retention_for_equity-active.net_interest_new+active.provision)
    req=active.signed_liquidity_at_screen
    check(name,"signed liquidity formula",req-(active.proxy_at_screen-active.proxy_encumbered-
          active.liq_min_parameter*active.deposits_at_screen))
    check(name,"native cap from signed liquidity",req.clip(lower=0)/active.liquidity_cost_parameter-active.cap_liquidity)
    check(name,"leak traces only new credit",active.reserve_leak_memo-active.executed_total*active.leakage_parameter)
    l=load(folder,"Bank_Reserve_Entries")
    check(name,"accepted reserve entries sum to reserve roll",
          l.groupby("year").signed_proxy_flow.sum()-panel.reserve_change)
    if name.endswith("M1"):
        ledgers.append(l.assign(case=name))
        stocks.append(scope.query("sector in ['BOJ','BANK','INS_PENSION']").assign(case=name))
        portfolio_rows.append(load(folder,"Credit_Choice").assign(case=name))
        moves=load(folder,"Financial_Movements")
        moves=moves[(moves.loan_draw!=0)|(moves.loan_repay!=0)|(moves.bond_issue!=0)|
                    (moves.nonfin_bond_purchase!=0)]
        funding_flows.append(moves.assign(case=name))
        for label, panel_ref in ((name,panel),(c+"M0",prior[c])):
            z=panel_ref[["assets_close","deposits_close","equity_close","dividends_payable_close",
                         "other_liability_unidentified"]].copy()
            for col in list(z.columns):
                z[col+"_change"]=z[col].diff()
            other_rows.append(z.reset_index().assign(case=label, classification="UNIDENTIFIED_COMPOSITION"))
    if name.endswith("M1"):
        comparisons[c] = panel[prior[c].columns]-prior[c]
if len(series):
    output(pd.concat(series,ignore_index=True),"Annual")
if ledgers:
    output(pd.concat(ledgers,ignore_index=True),"Reserve_Transactions")
    output(pd.concat(funding_flows,ignore_index=True),"Funding_Transactions")
    output(pd.concat(portfolio_rows,ignore_index=True),"Constraint_Decisions")
    output(pd.concat(other_rows,ignore_index=True),"Other_Liability_Decomposition")
    output(pd.concat(stocks,ignore_index=True),"Bank_Central_Bank_Balance_Sheets")
if comparisons:
    delta=pd.concat(comparisons,names=["C","year"]).reset_index()
    output(delta,"Annual_Delta")
    flows="gdp_nominal real_gdp HH_consumption I_firm gg_pb government_issue bank_cash_flow executed_total".split()
    records=[]
    for c,d in comparisons.items():
        for field in d:
            for start in (2027,2048,2055):
                v=d.loc[start:2055,field]
                is_flow=field in flows and start!=2055
                records.append((c,start,2055,field,"FLOW_SUM" if is_flow else "END_VALUE",
                                v.sum(min_count=1) if is_flow else v.iloc[-1]))
    output(pd.DataFrame(records,columns=["C","from","to","metric","aggregation","delta"]),"Windows")
if (runs/"C1M2/Kernel_ON_Annual.csv").exists() and (runs/"C1M1/Kernel_ON_Annual.csv").exists():
    a,b=(runs/n for n in ("C1M1","C1M2"))
    files=sorted(p.name for p in a.glob("*.csv"))
    check("C1","M1 and M2 repeat file set",int(files!=sorted(p.name for p in b.glob("*.csv"))),0)
    identical=[]
    for f in files:
        same=(a/f).read_bytes()==(b/f).read_bytes()
        identical.append((f,(a/f).stat().st_size,same))
        check("C1","M1–M2 repeat "+f,int(not same),0)
    output(pd.DataFrame(identical,columns=["file","bytes","exact_match"]),"Repeat")
output(pd.DataFrame(checks,columns=["case","check","max_abs","tolerance","status"]),"Checks")
if series:
    dst=[]
    for case,d in pd.concat(series,ignore_index=True).query("case in ['C1M1','C2M1'] and year >= 2027").groupby("case"):
        for k in (.08,.10,.12,.14,.16):
            raw=d.proxy_at_screen-d.proxy_encumbered-k*d.deposits_at_screen
            dst.append((case,k,d.loc[raw<=1e-8,"year"].min(),raw.iloc[-1],
                        .01*(d.reserves_close.iloc[-1]-.30*d.deposits_close.iloc[-1])))
    output(pd.DataFrame(dst,columns=["case","minimum_ratio_assumption","first_nonpositive_year",
                                    "2055_signed_margin","2055_static_income_delta_rate_plus_1pp"]),"Static_Sensitivity")
