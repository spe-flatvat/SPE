"""Reconcile complete claims, issuance scope and native solver experiments."""
import ast
import os
from pathlib import Path
import sys

import numpy as np
import pandas as pd

from credit_loss import threshold_jump, valuation

root, package = map(Path,sys.argv[1:3])
runs=root/"loss-runs"
results=package/"Results"
cases={f"{actor}{mode}":f"{actor}E1{mode}final" for actor in ("C1","C2") for mode in ("D1","D2")}
checks=[]
panels={}
capital_frames=[]
holders=[]
valuation_frames=[]
iterations=[]
fixed=pd.read_csv(root/"hh/Results/Annual.csv")
fixed_ledger=pd.read_csv(root/"hh/Results/Bond_Holder_Ledger.csv")


def read(path,name):
    return pd.read_csv(path/(name+".csv"))


def ix(path,name):
    return read(path,name).set_index("year")


def check(case, name, value, tol=1e-8):
    values=np.asarray(value,dtype=float).ravel()
    valid=values[~np.isnan(values)]
    worst=float(np.max(abs(valid))) if len(valid) else float("nan")
    checks.append((case,name,worst,tol,"PASS" if worst<=tol else "FAIL"))


def write(frame,name,index=False):
    frame.to_csv(results/(name+".csv"),index=index,float_format="%.15g")


for case, run in cases.items():
    folder=runs/run
    if not (folder/"Kernel_ON_Annual.csv").exists():
        checks.append((case,"native output missing",1,0,"STOP"))
        continue
    model=ix(folder,"Kernel_ON_Annual")
    if len(model)!=30:
        checks.append((case,"last committed year "+str(model.index.max()),1,0,"STOP"))
    gov=ix(folder,"Government_Market")
    bank=ix(folder,"Credit_Annual")
    cash=ix(folder,"Cash_Annual")
    assets=read(folder,"Balance_Sheets")
    claims=read(folder,"Claim_Roll")
    bonds=assets[assets.instrument.eq("BOND")].copy()
    annual=model[["gdp_nominal","real_gdp","capacity","capital_close","HH_consumption",
                  "HH_market_consumption","I_firm","HH_disposable","AP_GOV","AR_HH","DEP_HH",
                  "DEP_NFC","gg_debt","gg_pb","D_nfc_operating_cash_raw"]].copy()
    yearly_native=read(folder,"Iterations")
    accepted=yearly_native[yearly_native.year.isin(model.index)].groupby("year").tail(1)
    annual["iterations"]=accepted.set_index("year").iteration
    annual["real_hh"]=annual.HH_consumption/model.native_core_deflator.fillna(600/580)
    annual["real_firm"]=annual.I_firm/model.native_core_deflator.fillna(600/580)
    annual["next_capacity"]=annual.capacity.shift(-1)
    annual["government_unraised"]=gov.unraised
    annual["government_issue"]=gov.settled
    annual["bank_credit"]=bank.executed_total
    annual["bank_credit_nfc"]=bank.executed_nfc
    annual["bank_credit_hh"]=bank.executed_hh
    annual["bank_equity"]=bank.equity_close
    annual["bank_reserves"]=bank.reserves_close
    annual["bank_capacity_capital"]=bank.cap_capital
    annual["bank_capacity_liquidity"]=bank.cap_liquidity
    annual["NFC_signed_debt_room"]=bank.signed_debt_room
    annual["bank_screen_cause"]=bank.bank_nfc_screen_reason
    annual["bank_provision_delta"]=bank.provision
    if case.endswith("D2"):
        annual["bank_provision_stock"]=bank.loss_provision_close
    else:
        annual["bank_provision_stock"]=bank.provision.cumsum()
    annual["bank_provision_effect_cash"]=bank.loss_cash_effect if "loss_cash_effect" in bank else 0.
    annual["bond_fin_close"]=bonds.query("sector=='FIN'").set_index("year").close_asset
    annual["bond_hh_close"]=bonds.query("sector=='HH'").set_index("year").close_asset
    panels[case]=annual
    capital_frames.append(bank.assign(case=case).reset_index())
    iterations.append(accepted.assign(case=case))
    claims["face_residual"]=claims.open+claims.accrued+claims.acquired-claims.transferred-claims.repaid-claims.extinguished-claims.close
    check(case,"unchanged face roll",claims.face_residual)
    check(case,"no legal extinction",claims.extinguished,0)
    check(case,"realised loss no unconfirmed writeoff",claims.realised_loss,0)
    check(case,"non-negative closing face",claims.close.clip(upper=0))
    nonloan=claims[~claims.type.isin(["loan","legacy_loan"])]
    def sector_key(v):
        return "SS" if v.startswith("SS") else v
    for prefix, col in (("AP_","debtor"),("AR_","holder")):
        keys=nonloan[col].map(sector_key)
        grouped=nonloan.groupby([nonloan.year,keys]).close.sum().unstack(fill_value=0.)
        for field in model:
            if field.startswith(prefix) and field[len(prefix):] in assets.sector.unique():
                s=field[len(prefix):]
                part=grouped[s] if s in grouped else pd.Series(0.,index=model.index)
                check(case,field+" paired face",model[field]-part.reindex(model.index,fill_value=0.))
    loan=claims[claims.type.isin(["loan","legacy_loan"])]
    loans=loan.groupby(["year","debtor"]).close.sum().unstack(fill_value=0.)
    for borrower in ("HH","NFC"):
        check(case,borrower+" face against bank loan asset",loans[borrower]-model["LOAN_L_"+borrower])
    by_class=claims.groupby(["year","category","debtor","holder","valuation_status"])[
        ["open","accrued","acquired","transferred","repaid","extinguished","close","overdue",
         "recoverable","provision","book_net","realised_loss"]].sum(min_count=1).reset_index()
    valuation_frames.append(by_class.assign(case=case))
    if case.endswith("D2"):
        identified=claims.query("holder=='FIN' and valuation_status=='DIAGNOSTIC'").groupby("year").provision.sum()
        check(case,"bank provision stock equals FIN claims amounts",bank.loss_provision_close-identified.reindex(bank.index,fill_value=0.))
        check(case,"bank provision update only once",bank.loss_provision_close-bank.loss_provision_open-bank.provision)
        check(case,"bank screen equity after provision once",bank.loss_capital_screen-bank.equity_open+bank.provision)
        check(case,"provision does not pay cash",bank.loss_cash_effect,0)
    check(case,"bank reserves independent cash roll",bank.bank_reserve_close_residual)
    check(case,"no settlement funds from BOP",cash.bop_ca_financed,0)
    check(case,"no automatic BOJ purchase",gov.boj_underwriting,0)
    check(case,"no new reserves",gov.reserves_added,0)
    check(case,"fiscal issue within offer",(gov.settled-gov.offer).clip(lower=0))
    check(case,"fiscal offer within frame",(gov.offer-gov.frame).clip(lower=0))
    check(case,"nominal fixed anchor",model.loc[2026,"gdp_nominal"]-600,0)
    check(case,"real fixed anchor",model.loc[2026,"real_gdp"]-580,0)
    issuer=bonds.sector.isin(["GOV","SS"])
    bonds["asset_flow"]=bonds.flow.where(~issuer,0.)
    bonds["liability_flow"]=bonds.flow.where(issuer,0.)
    check(case,"bond asset roll",bonds.open_asset+bonds.asset_flow+bonds.revaluation-bonds.close_asset)
    check(case,"bond issuer roll",bonds.open_liability+bonds.liability_flow-bonds.close_liability)
    check(case,"bond holder and issuer scope",bonds.groupby("year").close_asset.sum()-bonds.groupby("year").close_liability.sum())
    bonds["known_separate_redemption"]=np.nan
    bonds["redemption_status"]="UNKNOWN_GROSS_NET_POSTINGS_ONLY"
    holders.append(bonds.assign(case=case))
    for field in accepted:
        if field.endswith("residual") or field=="cash_fiscal_delta":
            check(case,field,accepted[field],1e-12 if field=="price_identity_residual" else 1e-8)
    for first,last in ((2026,2035),(2036,2045),(2046,2050),(2051,2055)):
        write(claims[claims.year.between(first,last)],f"{case}_Claims_{first}_{last}")
    if case.endswith("D1"):
        h3=fixed[fixed.case.eq(case[:2]+"H3")].set_index("year")
        for field, adjusted in (("real_gdp","real_gdp"),("real_hh","real_consumption"),
                                ("real_firm","real_firm_investment"),("AP_GOV","AP_GOV"),
                                ("AR_HH","AR_HH"),("bank_credit","bank_credit_executed")):
            check(case,"H3 economy unchanged "+field,annual[field]-h3[adjusted])

files=("Kernel_ON_Annual","Cash_Annual","Bond_Sales","Government_Market","Claim_Roll","Credit_Annual","Iterations","ledger","repayments","Balance_Sheets")
orig=runs/cases["C1D2"]
rep=runs/"C1E1D2repeatfinal"
if (rep/"Claim_Roll.csv").exists() and (orig/"Claim_Roll.csv").exists():
    for name in files:
        file=name+".csv"
        check("D2 repeat","exact bytes "+name,int((orig/file).read_bytes()!=(rep/file).read_bytes()),0)
else:
    checks.append(("D2 repeat","results missing",1,0,"STOP"))
off=runs/"OFF"/"Native_Comparison.csv"
if off.is_file():
    frame=pd.read_csv(off)
    check("M21 OFF","363 fields/scopes 30 years",int(len(frame)!=363 or not frame.matched_years.eq(30).all()),0)
    check("M21 OFF","fixed numeric results",frame.max_abs_diff,0)
    write(frame,"OFF_Comparison")
base_off=runs/"C1E1"
if (base_off/"Kernel_ON_Annual.csv").exists():
    for name in ("Kernel_ON_Annual","Credit_Annual","Cash_Annual","Government_Market","Iterations","ledger","repayments","Balance_Sheets"):
        p=name+".csv"
        check("D OFF","H3 exact bytes "+name,int((base_off/p).read_bytes()!=(root/"hh-runs/C1E1H3coupon"/p).read_bytes()),0)

fixed_fin=fixed_ledger[fixed_ledger.sector.eq("FIN")].copy()
fixed_fin["unrecorded_asset_flow"]=fixed_fin.close_asset-fixed_fin.open_asset-fixed_fin.flow-fixed_fin.revaluation
field_scope=fixed_ledger.groupby(["case","year"]).agg(all_holders=("close_asset","sum"),all_issuers=("close_liability","sum"))
gov_scope=fixed_ledger[fixed_ledger.sector.eq("GOV")].set_index(["case","year"]).close_liability
ss_scope=fixed_ledger[fixed_ledger.sector.eq("SS")].set_index(["case","year"]).close_liability
field_scope["government_only"]=gov_scope
field_scope["social_security_issuer"]=ss_scope
field_scope["reported_difference_vs_government"]=field_scope.all_holders-gov_scope
field_scope["matched_scope_residual"]=field_scope.all_holders-field_scope.all_issuers
write(fixed_fin,"Original_FIN_Flow_Gap")
write(field_scope,"Original_Issuer_Scope",True)
if panels:
    annual=pd.concat(panels,names=["case"])
    write(annual,"Annual",True)
    write(pd.concat(capital_frames,ignore_index=True),"Bank_Provision_and_Capacity")
    write(pd.concat(valuation_frames,ignore_index=True),"Claims_By_Class")
    write(pd.concat(holders,ignore_index=True),"Bond_Positions")
    write(pd.concat(iterations,ignore_index=True),"Accepted_Iterations")
    flows="real_gdp real_hh real_firm government_issue government_unraised bank_credit".split()
    stocks="AP_GOV AR_HH DEP_HH DEP_NFC bank_equity bank_reserves bank_provision_stock bond_fin_close bond_hh_close capacity".split()
    delta={}
    for actor in ("C1","C2"):
        if actor+"D1" in panels and actor+"D2" in panels:
            delta[actor]=panels[actor+"D2"][flows+stocks]-panels[actor+"D1"][flows+stocks]
    if delta:
        write(pd.concat(delta,names=["case"]),"D2_minus_D1_Annual",True)
        rows=[]
        for actor,frame in delta.items():
            for metric in frame:
                vals=frame[metric]
                rows.append((actor,metric,vals.get(2041),vals.get(2042),vals.get(2055),
                             vals.sum(min_count=1) if metric in flows and vals.notna().sum()>=29 else np.nan))
        write(pd.DataFrame(rows,columns=["case","metric","y2041","y2042","y2055","sum_2027_2055"]),"D2_minus_D1_Windows")
    charts=[]
    for case,a in panels.items():
        for year in (2041,2042):
            if year not in a.index:
                continue
            for name in ("NFC_signed_debt_room","D_nfc_operating_cash_raw","bank_capacity_liquidity","bank_capacity_capital"):
                rows=threshold_jump(lambda value:max(0.,value),0.,1e-6)
                charts.append(dict(case=case,year=year,rule=name,argument=a.loc[year,name],**rows))
    write(pd.DataFrame(charts),"Thresholds")
    terminal=pd.concat(valuation_frames,ignore_index=True).query("year==2055 and valuation_status=='DIAGNOSTIC'")
    grid=[]
    for (case,category),group in terminal.groupby(["case","category"]):
        face=group.close.sum()
        overdue=group.overdue.sum()
        for rate in (.3,.5,.7,.9,1.):
            v=valuation(face,overdue,rate)
            grid.append(dict(case=case,category=category,face=face,overdue=overdue,recovery_rate=rate,**v))
    write(pd.DataFrame(grid),"Fixed_2055_Recovery_Sensitivity")

seed_rows=[]
seed_vectors=[]


def snapshots(folder,year):
    numeric={}
    specs={"Kernel_ON_Annual":[], "Balance_Sheets":["sector","instrument"],
           "Claim_Roll":["debtor","holder","item","origin","type"], "Credit_Annual":[],
           "ledger":["payer","payee","item"], "repayments":["payer","payee","item","origin_year"],
           "Capacity_Choice":[], "Government_Market":[]}
    for name,keys in specs.items():
        df=read(folder,name)
        df=df[df.year.eq(year)]
        if keys:
            df=df.groupby(keys,dropna=False).sum(numeric_only=True)
        numeric[name]=df.select_dtypes("number").to_numpy()
    return numeric


def state_delta(original, alternate):
    if any(original[k].shape!=alternate[k].shape for k in original):
        return np.inf
    return max(np.max(np.abs(np.nan_to_num(original[k]-alternate[k])),initial=0.) for k in original)


if (orig/"Claim_Roll.csv").exists():
    for year in (2041,2042):
        for seed in (8,-8):
            alt=runs/f"C1E1D2_y{year}_s{seed}final"
            if not (alt/"Iterations.csv").exists():
                seed_rows.append(dict(year=year,seed=seed,status="NO_TRACE"))
                continue
            iterations_year=read(alt,"Iterations").query("year==@year")
            vectors=iterations_year.loss_residual_vector.dropna() if "loss_residual_vector" in iterations_year else pd.Series(dtype=str)
            for i,v in vectors.items():
                seed_vectors.append(dict(year=year,seed=seed,iteration=iterations_year.loc[i,"iteration"],residual_vector=v))
            initial_comparable=0.
            accepted_year=False
            delta=np.nan
            final_vector=np.asarray(ast.literal_eval(vectors.iloc[-1])) if len(vectors) else np.asarray([np.nan])
            cycle=False
            if (alt/"Claim_Roll.csv").exists():
                m=ix(alt,"Kernel_ON_Annual")
                if year-1 in m.index:
                    initial_comparable=state_delta(snapshots(orig,year-1),snapshots(alt,year-1))
                else:
                    initial_comparable=np.nan
                accepted_year=year in m.index
                if accepted_year:
                    delta=state_delta(snapshots(orig,year),snapshots(alt,year))
            if not accepted_year and len(iterations_year)>=4 and "loss_trial_guess" in iterations_year:
                g=np.asarray([ast.literal_eval(v) for v in iterations_year.loss_trial_guess.dropna().tail(4)])
                if len(g)==4:
                    cycle=bool(np.max(abs(g[:2]-g[2:]))<=1e-8 and np.max(abs(g[0]-g[1]))>1e-8)
            if not accepted_year:
                status="PERIOD_2_DETECTED" if cycle else "UNCONVERGED"
            elif initial_comparable>1e-8:
                status="OPENING_DIFFERENT"
            elif delta>1e-8:
                status="ACCEPTED_STATE_DIFFERENCE"
            else:
                status="SAME_WITHIN_EXISTING_TOLERANCE"
            seed_rows.append(dict(year=year,seed=seed,opening_difference=initial_comparable,
                                  final_state_transaction_difference=delta,
                                  iterations=iterations_year.iteration.max(),max_final_residual=np.max(abs(final_vector)),
                                  status=status))
write(pd.DataFrame(seed_rows),"Restart_Comparisons")
write(pd.DataFrame(seed_vectors),"Restart_Residual_Vectors")
write(pd.DataFrame(checks,columns=["case","check","max_abs","tolerance","status"]),"Checks")
