"""Read finalized native jobs and verify household behavior against the cash and securities ledgers."""
import csv
import re
from pathlib import Path
import sys

import numpy as np
import pandas as pd

root, delivery = map(Path,sys.argv[1:3])
runs=root/"hh-runs"
out=delivery/"Results"
out.mkdir(exist_ok=True)
cases = {f"{credit}H{mode}":f"{credit}E1"+{0:"",1:"H1coupon",2:"H2coupon",3:"H3coupon"}[mode]
         for credit in ("C1","C2") for mode in range(4)}
cases.update({f"{credit}HBOOK":f"{credit}E1HBOOKcoupon" for credit in ("C1","C2")})
reference=root/"bank-runs"
checks=[]
annual={}
books=[]
journals=[]
accepted=[]
repeat_files=("Kernel_ON_Annual","Cash_Annual","Balance_Sheets","Government_Market",
              "ledger","repayments","Iterations","Credit_Annual","Government_Bond_Entries")


def read(folder,name):
    return pd.read_csv(folder/(name+".csv"))


def by_year(folder,name):
    return read(folder,name).set_index("year")


def check(case,name,delta,tolerance=1e-8):
    arr=np.asarray(delta,dtype=float).ravel()
    values=arr[~np.isnan(arr)]
    value=float(np.max(abs(values))) if len(values) else float("nan")
    checks.append((case,name,value,tolerance,"PASS" if value<=tolerance else "FAIL"))


def year_net(table,sector):
    return (table.paid * (table.payee.eq(sector).astype(int)-table.payer.eq(sector).astype(int))).groupby(table.year).sum()


for case,run in cases.items():
    folder=runs/run
    if not (folder/"Kernel_ON_Annual.csv").is_file():
        checks.append((case,"native output unavailable",1,0,"STOP"))
        continue
    model=by_year(folder,"Kernel_ON_Annual")
    cash=by_year(folder,"Cash_Annual")
    gov=by_year(folder,"Government_Market")
    assets=read(folder,"Balance_Sheets")
    hold=assets.query("sector=='HH' and instrument=='BOND'").set_index("year")
    govhold=assets.query("sector=='GOV' and instrument=='BOND'").set_index("year")
    dep=assets.query("sector=='HH' and instrument=='DEP'").set_index("year")
    loans=assets.query("sector=='HH' and instrument=='LOAN'").set_index("year")
    bank=by_year(folder,"Credit_Annual")
    native=read(folder,"Iterations")
    last=native[native.year.isin(model.index)].groupby("year").tail(1).set_index("year")
    last["iterations"]=native.groupby("year").size()
    accepted.append(last.assign(case=case).reset_index())
    journal=read(folder,"ledger")
    old=read(folder,"repayments")
    actual=journal[journal.payer.eq("HH")|journal.payee.eq("HH")].copy()
    previous=old[old.payer.eq("HH")|old.payee.eq("HH")].copy()
    journals.append(pd.concat([actual.assign(case=case,kind="current"),previous.assign(case=case,kind="old")]))
    c_mask=actual.item.str.startswith(("consumption_incl_vat","patient_charge_within_consumption"))
    capex=actual.item.str.startswith("capex_purchase")
    data=model[["gdp_nominal","real_gdp","HH_disposable","HH_market_consumption","HH_consumption","owner_service",
                "HH_saving","HH_floor","AR_HH","AP_HH","AP_GOV","I_firm","capital_close","capacity",
                "gg_pb","gg_debt","HH_C_desired","HH_C_financed"]].copy()
    data["next_capacity"]=data.capacity.shift(-1)
    data["real_consumption"]=data.HH_consumption/model.native_core_deflator.fillna(600/580)
    data["real_firm_investment"]=data.I_firm/model.native_core_deflator.fillna(600/580)
    data["cash_income_current"]=year_net(actual[~(c_mask|capex)],"HH")
    data["cash_old_net"]=year_net(previous,"HH").reindex(data.index,fill_value=0.)
    data["cash_consumption"]=actual.loc[c_mask & actual.payer.eq("HH")].groupby("year").paid.sum().reindex(data.index,fill_value=0.)
    data["cash_saving_current"]=data.cash_income_current-data.cash_consumption
    data["cash_saving_including_old"]=data.cash_saving_current+data.cash_old_net
    data["accrual_saving"]=data.HH_disposable-data.HH_consumption
    data["cash_deposit_open"],data["cash_deposit_close"]=dep.open_asset,dep.close_asset
    data["hh_loan_open"],data["hh_loan_close"]=loans.open_liability,loans.close_liability
    data["bond_open"],data["bond_close"]=hold.open_asset,hold.close_asset
    data["gov_bond_open"],data["gov_bond_close"]=govhold.open_liability,govhold.close_liability
    data["bond_primary"]=gov.hh_actual.reindex(data.index,fill_value=0.)
    data["bond_secondary_purchase"]=gov.hh_secondary.reindex(data.index,fill_value=0.)
    data["bond_sale"]=0.
    data["bond_redemption"]=0.
    data["bond_stock_change"]=data.bond_close-data.bond_open
    coupons=actual.query("payer=='GOV' and payee=='HH' and item=='gg_interest_direct_holder'").groupby("year")
    data["bond_coupon_accrued"]=coupons.accrued.sum().reindex(data.index,fill_value=0.)
    data["bond_coupon_paid"]=coupons.paid.sum().reindex(data.index,fill_value=0.)
    coupon_basis=read(folder,"domestic_coupon_basis").query("holder=='HH'").set_index("year")
    coupon_move=by_year(folder,"Bond_Sales").coupon_transferred
    data["bond_coupon_origin_matched"]=coupon_basis.matched
    data["bond_coupon_reassigned"]=coupon_move.reindex(data.index,fill_value=0.)
    if not case.endswith("H0"):
        check(case,"identified coupon legs add to accrued claim",
              data.bond_coupon_origin_matched+data.bond_coupon_reassigned-data.bond_coupon_accrued)
    data["gov_settled"]=gov.settled
    data["gov_offer"]=gov.offer
    data["gov_unraised"]=gov.unraised
    data["bank_credit_executed"]=bank.executed_total
    data["bank_credit_hh_executed"]=bank.executed_hh
    data["bank_credit_nfc_executed"]=bank.executed_nfc
    data["bank_credit_liquidity_cap"]=bank.cap_liquidity
    data["bank_reserves"]=bank.reserves_close
    data["bank_equity"]=bank.equity_close
    data["iterations"]=last.iterations
    for col in model:
        if col.startswith(("HH_native_","HH_choice_")):
            data[col]=model[col]
    data["consumption_financing_gap"]=data.HH_C_desired-data.HH_C_financed
    annual[case]=data
    summary=assets.query("instrument=='BOND'")[["year","sector","open_asset","open_liability","close_asset","close_liability","flow","revaluation"]]
    books.append(summary.assign(case=case))
    if list(data.index) != list(range(2026,2056)):
        checks.append((case, f"30-year target stopped after {data.index.max()}", 1, 0, "STOP"))
    failed_year = native[~native.year.isin(model.index)].groupby("year").tail(1)
    if len(failed_year):
        failed_year.assign(case=case).to_csv(out/(case+"_Last_Uncommitted_Trial.csv"),index=False)
    check(case,"fixed nominal anchor",data.loc[2026,"gdp_nominal"]-600,0)
    check(case,"fixed real anchor",data.loc[2026,"real_gdp"]-580,0)
    check(case,"HH bond identity",data.bond_stock_change-data.bond_primary-data.bond_secondary_purchase)
    check(case,"HH bond opening lag",data.bond_open-data.bond_close.shift())
    check(case,"government bond holder asset pairing",summary.groupby("year").close_asset.sum()-summary.groupby("year").close_liability.sum())
    check(case,"HH deposits matched",dep.close_asset-cash.dep_HH)
    check(case,"HH minimum deposits",cash.dep_HH.clip(upper=0))
    check(case,"no reserves added",gov.reserves_added,0)
    check(case,"no automatic BOJ underwriting",gov.boj_underwriting,0)
    check(case,"no automatic BOP",cash.bop_ca_financed,0)
    check(case,"government issue cap",(gov.settled-gov.offer).clip(lower=0))
    check(case,"cash coupon covered by accrual",(data.bond_coupon_paid-data.bond_coupon_accrued).clip(lower=0))
    check(case,"cash payment keys unique",int(actual.duplicated(["year","payer","payee","item"]).any()),0)
    if case[-1] in "13":
        check(case,"current net income from settled ledger",data.HH_native_cash_current-data.cash_income_current)
        check(case,"old cash receipts separately identified",data.HH_native_cash_old-data.cash_old_net)
        check(case,"finite deposit withdrawal",
              (sum(data["HH_native_draw_"+kind] for kind in ("investable","precaution","living"))-dep.open_asset).clip(lower=0))
        check(case,"no fictitious sale proceeds",data.HH_native_draw_bond,0)
        check(case,"uncleared consumption excluded from financed amount",
              (data.HH_C_financed-data.HH_native_target+data.HH_native_unmet).abs())
    if case[-1] in "23":
        check(case,"new secondary trade is absent",data.bond_secondary_purchase,0)
        check(case,"actual primary below approved",(data.bond_primary-data.HH_choice_approved).clip(lower=0))
        check(case,"approved with confirmed cash",(data.bond_primary-data.HH_choice_executed).clip(lower=0))
        check(case,"actual primary below investable funds",(data.bond_primary-data.HH_choice_investable).clip(lower=0))
    for col in last.columns:
        if col.endswith("residual") or col=="cash_fiscal_delta":
            check(case,col,last[col],1e-12 if col=="price_identity_residual" else 1e-8)
    if case.endswith("H0"):
        fixed=reference/(case[:2]+"E1L3")
        for name in repeat_files:
            filename=name+".csv"
            check(case,"fixed L3 exact bytes "+name,int((fixed/filename).read_bytes()!=(folder/filename).read_bytes()),0)

for credit in ("C1","C2"):
    key=credit+"H3"
    repeated=runs/(credit+"E1H3repeatcoupon")
    original=runs/cases[key]
    if (repeated/"Kernel_ON_Annual.csv").exists() and (original/"Kernel_ON_Annual.csv").exists():
        for name in repeat_files:
            filename=name+".csv"
            check(key+"_repeat","exact bytes "+name,int((repeated/filename).read_bytes()!=
                  (original/filename).read_bytes()),0)
    else:
        checks.append((key+"_repeat","repeated output unavailable",1,0,"STOP"))

if (runs/"OFF"/"Native_Comparison.csv").exists():
    off=read(runs/"OFF","Native_Comparison")
    check("M21_OFF","363 fields/scopes 30 years",int(len(off)!=363 or not off.matched_years.eq(30).all()),0)
    check("M21_OFF","fixed numeric comparison",off.max_abs_diff,0)
    off.to_csv(out/"OFF_Comparison.csv",index=False)
else:
    checks.append(("M21_OFF","OFF output unavailable",1,0,"STOP"))
pd.DataFrame(checks,columns=["case","check","max_abs","tolerance","status"]).to_csv(out/"Checks.csv",index=False)
pd.concat(annual,names=["case"]).to_csv(out/"Annual.csv",float_format="%.15g")
pd.concat(books).to_csv(out/"Bond_Holder_Ledger.csv",index=False)
pd.concat(journals).to_csv(out/"HH_Cash_Transactions.csv",index=False)
pd.concat(accepted).to_csv(out/"Accepted_Iterations.csv",index=False)
flows="real_gdp real_consumption real_firm_investment cash_income_current cash_consumption cash_saving_current cash_old_net bond_primary bond_secondary_purchase bond_coupon_paid gov_settled gov_unraised bank_credit_executed".split()
stocks="cash_deposit_close bond_close AR_HH AP_GOV bank_reserves gg_debt capacity".split()
rows=[]
diffs={}
for case,data in annual.items():
    if case.endswith("H0") or case[:2]+"H0" not in annual:
        continue
    delta=data[flows+stocks]-annual[case[:2]+"H0"][flows+stocks]
    diffs[case]=delta
    for metric in delta:
        values=delta[metric]
        rows.append(dict(case=case,metric=metric,y2042=values.loc[2042],y2055=values.loc[2055],
                         sum_2027_2055=values.loc[2027:].sum(min_count=1) if metric in flows else np.nan))
if diffs:
    pd.concat(diffs,names=["case"]).to_csv(out/"Annual_Difference.csv",float_format="%.15g")
pd.DataFrame(rows).to_csv(out/"Summary_Difference.csv",index=False,float_format="%.15g")
binding=[]
for case,a in annual.items():
    selected=a.loc[2042:].copy()
    selected["case"]=case
    binding.append(selected[["case","HH_floor","cash_deposit_open","HH_C_desired","consumption_financing_gap",
                             "HH_choice_wish","HH_choice_approved","bond_primary","gov_unraised","AP_GOV",
                             "bank_credit_executed","next_capacity"] if "HH_choice_wish" in selected else
                            ["case","HH_floor","cash_deposit_open","HH_C_desired","consumption_financing_gap","bond_primary",
                             "gov_unraised","AP_GOV","bank_credit_executed","next_capacity"]])
pd.concat(binding).to_csv(out/"Binding_2042_2055.csv")
spread = []
for mode in ("H0","HBOOK","H1","H2","H3"):
    one,two="C1"+mode,"C2"+mode
    if one in annual and two in annual:
        left,right=annual[one],annual[two]
        common=left.index.intersection(right.index)
        spread.append((left.loc[common,flows+stocks]-right.loc[common,flows+stocks]).loc[2042:].assign(mode=mode))
if spread:
    pd.concat(spread).to_csv(out/"C1_C2_Difference_2042_2055.csv")
book_effect=[]
for spec, data in annual.items():
    control=spec[:2]+"HBOOK"
    if spec[-1] not in "123" or control not in annual:
        continue
    base=annual[control]
    common=data.index.intersection(base.index)
    book_effect.append((data.loc[common,flows+stocks]-base.loc[common,flows+stocks]).assign(case=spec))
if book_effect:
    pd.concat(book_effect).to_csv(out/"Behavior_Difference_Against_Book_Control.csv")
