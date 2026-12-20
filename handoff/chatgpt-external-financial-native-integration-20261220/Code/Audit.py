"""Publish complete source tables and reconcile scoped external assignments."""
import argparse
from pathlib import Path
from shutil import copyfile

import pandas as pd

from ext_settle import bop_reconcile

TOL=1e-8
YEARS=list(range(2026,2056))
RECORDS="""Transactions ledger repayments noncash unpaid_lines memo_closure_residual
Balance_Sheets Cash_Annual accounting_journal Financial_Movements
Credit_Annual Credit_Cohorts Kernel_ON_Fiscal enterprise_profit trade_offset
reinvest_equity external_asset_income_basis""".split()
SUPPLY="""real_gdp gdp_nominal defl capacity capital_open capital_close formation_real depreciation_real
desired_real gdp_expenditure_side RAT_scale native_replacement_transfer HH_C_desired HH_C_financed
HH_I_desired HH_I_financed RAT_unrealised_C_hh RAT_unrealised_I_hh RAT_unrealised_I_firm
F_repl_wanted F_exp_wanted F_fin_repl F_fin_exp F_delivered F_undelivered F_unfunded
HH_consumption HH_market_consumption HH_housing_inv I_firm I_gg I_npish X M""".split()
MACRO="""real_gdp gdp_nominal HH_disposable HH_cash_resource HH_consumption HH_housing_inv
I_firm capital_close capacity formation_real nominal_tax gg_pb""".split()


def read(path,name):
    return pd.read_csv(path/(name+".csv"))


def check(rows,case,name,values,tol=TOL):
    e=pd.Series(values).abs().max()
    assert e<=tol,(case,name,e,tol)
    rows.append(dict(case=case,test=name,residual=e,tolerance=tol))


def net(legs,value):
    t=legs[legs.payer.eq("ROW")|legs.payee.eq("ROW")]
    return t[value].where(t.payer.eq("ROW"),-t[value]).groupby(t.year).sum().reindex(YEARS,fill_value=0.)


def bop(run,k):
    j=read(run,"accounting_journal").query("sector=='ROW'").set_index("year")
    raw=read(run,"ledger")
    nc=read(run,"noncash")
    old=read(run,"repayments")
    balance=read(run,"Balance_Sheets").query("sector=='ROW' and instrument=='DEP'").set_index("year")
    ra=k.AP_ROW-k.AR_ROW
    claims=ra.diff().fillna(ra.iloc[0])
    cash=net(raw,"paid")
    recovered=net(old,"paid")
    accrual=-j.accrual_net
    eq=net(nc,"amount")
    memo=j.closure_memo_net
    identified=claims+eq-(balance.close_asset-balance.open_asset)
    out=pd.DataFrame([bop_reconcile(a,0.,b) for a,b in zip(accrual,identified)],index=pd.Index(YEARS,name="year"))
    out=out.rename(columns={"ca":"raw_CA_KA_mixed","ka":"no_separately_booked_KA","fa":"identified_FA","residual":"BOP_residual_open_scope"})
    out["transformed_settlement_accrual"]=net(raw,"accrued")
    out["cash_current_from_ROW_net"]=cash
    out["cash_old_from_ROW_net"]=recovered
    out["FA_net_claim_transaction"]=claims
    out["FA_reinvest_non_cash"]=eq
    out["FA_ROW_deposit_change_resident_sign"]=balance.open_asset-balance.close_asset
    out["closure_memo_net_ROW"]=memo
    out["Claude_definition_residual"]=accrual-claims-eq+memo-cash
    out["raw_minus_transformed_and_equity"]=accrual-out.transformed_settlement_accrual-eq
    out["transformed_unpaid_minus_claim_growth"]=out.transformed_settlement_accrual-cash-claims
    out["identified_current_goods_services"]=net(raw[raw.item.str.contains(r"export|import_content")],"accrued")
    out["identified_primary_settlement"]=net(raw[raw.item.str.startswith("property_income_external")],"accrued")+eq
    out["identified_secondary_transfers"]=net(raw[raw.item.str.contains("other_current_transfers")],"accrued")
    out["unclassified_or_mixed_current_capital"]=accrual-out.identified_current_goods_services-out.identified_primary_settlement-out.identified_secondary_transfers
    return out


def run_case(label,run,output,checks):
    folder=output/label
    folder.mkdir(exist_ok=True)
    k=read(run,"Kernel_ON_Annual").set_index("year")
    fiscal=read(run,"Kernel_ON_Fiscal").query("scope=='GENERAL_GOVERNMENT'").set_index("year")
    cash=read(run,"Cash_Annual").set_index("year")
    assert k.index.tolist()==YEARS
    assert tuple(k.loc[2026,["gdp_nominal","real_gdp"]])==(600.,580.)
    for title in RECORDS:
        source=run/(title+".csv")
        if title=="Credit_Cohorts" and not source.exists():
            assert read(run,"Credit_Annual").executed_total.fillna(0.).eq(0.).all()
            (folder/"Credit_Cohorts.csv").write_text("year,borrower,origin,maturity_year,original,paid_to_date,scheduled_to_date,normal,overdue\n")
        else:
            copyfile(source,folder/(title+".csv"))

    k[SUPPLY].to_csv(folder/"Supply_Allocation.csv")
    iteration=read(run,"Iterations").groupby("year").tail(1).set_index("year")
    assert iteration.index.tolist()==YEARS[1:]
    for col in iteration.filter(regex="residual$|cash_fiscal_delta"):
        check(checks,label,col,iteration[col],1e-12 if col=="price_identity_residual" else TOL)
    iteration.to_csv(folder/"Convergence.csv")
    check(checks,label,"automatic BOP financing",cash.bop_ca_financed)
    check(checks,label,"cash liabilities counterpart",cash.payables_close-k.filter(regex="^AR_").sum(axis=1))
    bs=read(run,"Balance_Sheets")
    for instrument in ("DEP","LOAN","BOND","FUND"):
        t=bs[bs.instrument.eq(instrument)].groupby("year")[["close_asset","close_liability"]].sum()
        check(checks,label,f"{instrument} assets and liabilities",t.close_asset-t.close_liability)
    k=k.drop(columns=["HH_networth_with_external_claim","NFC_networth_with_reassigned_claims"],errors="ignore")
    for sector in ("HH","NFC","FIN","ROW"):
        z=bs[bs.sector.eq(sector)].groupby("year")[["close_asset","close_liability"]].sum()
        k["networth_"+sector+"_including_claims"]=z.close_asset-z.close_liability+k["AR_"+sector]-k["AP_"+sector]
    k.to_csv(folder/"Annual_State.csv")
    journal=read(run,"accounting_journal")
    deposit=bs[bs.instrument.eq("DEP")].set_index(["year","sector"])
    for sector in ("HH","NFC","ROW"):
        j=journal[journal.sector.eq(sector)].set_index("year")
        z=deposit.xs(sector,level="sector")
        check(checks,label,sector+" paid cash, financing and deposits",
              z.open_asset+j.cash_net+j.repayment_net+j.financing_net-z.close_asset)
    b=bop(run,k)
    c=read(run,"Credit_Annual").set_index("year")
    result=k[MACRO].copy()
    l=read(run,"ledger")
    nc=read(run,"noncash")
    l=l[l.item.str.startswith("property_income_external")]
    nc=nc[nc.item.str.startswith("property_income_external")]
    result["gni_diagnostic"]=k.gdp_nominal+net(l,"accrued")+net(nc,"amount")
    result["fiscal_gap"]=fiscal.uncovered_need
    result["payables"]=cash.payables_close
    result["HH_deposit"]=k.DEP_HH
    result["NFC_deposit"]=k.DEP_NFC
    result["ROW_payables"]=k.AP_ROW
    result["ROW_receivables"]=k.AR_ROW
    result["ROW_deposit"]=k.DEP_ROW
    result["finance_execution"]=c.executed_total
    result["nfc_principal"]=c.principal_nfc
    result["nfc_scheduled"]=c.scheduled_nfc
    result["nfc_normal"]=c.normal_nfc_close
    result["nfc_overdue"]=c.arrears_nfc_close
    result["reserve_proxy"]=c.reserves_close
    result["capital_proxy"]=c.equity_close
    if label!="R2":
        for table in ("External_Acquisitions","External_Books","External_Entries","External_Annual"):
            copyfile(run/(table+".csv"),folder/(table+".csv"))
        e=read(run,"External_Annual").set_index("year")
        s=read(run,"External_Entries")
        balances=read(run,"External_Books").groupby(["year","owner"]).balance.sum().unstack().reindex(e.index).fillna(0.)
        s["signed"]=s.delta.where(s.inst.str.startswith("A:"),-s.delta)
        check(checks,label,"assignment legs",s.groupby(["year","claim","route"]).signed.sum())
        check(checks,label,"common FA envelope",(e.investor_acquired+e.bank_acquired-e.common_cap).clip(lower=0.))
        check(checks,label,"shared bank capacity",(e.bank_acquired-e.bank_shared_quote).clip(lower=0.))
        check(checks,label,"investor cash constraint",(e.investor_acquired-e.investor_cap).clip(lower=0.))
        check(checks,label,"claim treasury ROW unchanged",e.pure_foreign_liability_shift)
        check(checks,label,"no external cash creation",e.external_cash_created)
        check(checks,label,"investor stock roll",e.investor_close-e.investor_open-e.investor_acquired+e.investor_recovered)
        check(checks,label,"bank stock roll",e.bank_close-e.bank_open-e.bank_acquired+e.bank_recovered)
        for owner, item in (("HH","investor_close"),("FIN","bank_close")):
            if owner in balances:
                check(checks,label,owner+" claim ownership details",e[item]-balances[owner])
        check(checks,label,"assigned claims remain within ROW payables",(e.investor_close+e.bank_close-k.AP_ROW.loc[2027:]).clip(lower=0.))
        check(checks,label,"assignment does not change national FA",e.pure_foreign_liability_shift)
        result=result.join(e.drop(columns=["hh_cash_after","nfc_cash_after"]))
        b["domestic_assignment_national_FA"]=e.pure_foreign_liability_shift
    b.to_csv(folder/"BOP.csv")
    result["HH_networth_with_external_claim"]=k.networth_HH_including_claims
    return result.join(b).assign(case=label)


def main():
    p=argparse.ArgumentParser()
    p.add_argument("runs",type=Path)
    p.add_argument("output",type=Path)
    a=p.parse_args()
    checks=[]
    names={"R2":"REPAY_R2"}|{case:"EXTERNAL_FINAL_"+case for case in ("E1","E2","E3","E3B")}
    results=[run_case(case,a.runs/path,a.output,checks) for case,path in names.items()]
    annual=pd.concat(results)
    annual.to_csv(a.output/"Annual_Comparison.csv")
    items="""investor_acquired bank_acquired investor_recovered bank_recovered finance_execution nfc_principal
    fiscal_gap real_gdp gdp_nominal gni_diagnostic I_firm HH_consumption""".split()
    annual[annual.index>=2027].groupby("case")[items].sum(min_count=1).to_csv(a.output/"Cumulative.csv")
    pd.DataFrame(checks).to_csv(a.output/"Integrated_Checks.csv",index=False)
    b=bop(a.runs/"CONTROL",read(a.runs/"CONTROL","Kernel_ON_Annual").set_index("year"))
    b.to_csv(a.output/"BOP_CONTROL_Trace.csv")


if __name__=="__main__":
    main()
