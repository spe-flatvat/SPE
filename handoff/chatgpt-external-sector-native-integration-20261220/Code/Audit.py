"""Exports from accepted native years and stock/flow checks at fixed tolerance."""
from pathlib import Path
import argparse
from hashlib import sha256
import pandas as pd
from NativeROW import category
from ext_sector import bop_identity, iip_reconcile

TOL=1e-8
YEARS=list(range(2026,2056))
CASES=("C1E1","C1E2","C2E1","C2E2","C2E3T","C2E3I")


def csv(folder,name):
    return pd.read_csv(folder/(name+".csv"))


def row(data):
    return data[data.payer.eq("ROW")|data.payee.eq("ROW")].copy()


def net(data,col):
    return data[col].where(data.payer.eq("ROW"),-data[col]).groupby(data.year).sum().reindex(YEARS,fill_value=0.)


def byyear(data,col):
    return data.groupby("year")[col].sum().reindex(YEARS,fill_value=0.)


def check(a,case,name,v,tol=TOL):
    residual=pd.Series(v).dropna().abs().max()
    assert residual<=tol,(case,name,residual,tol)
    a.append(dict(case=case,test=name,max_abs=residual,tol=tol))


def read_case(case,run,out,checks):
    d=out/case
    d.mkdir(exist_ok=True)
    k=csv(run,"Kernel_ON_Annual").set_index("year")
    fisc=csv(run,"Kernel_ON_Fiscal").query("scope=='GENERAL_GOVERNMENT'").set_index("year")
    cash=csv(run,"Cash_Annual").set_index("year")
    assert k.index.tolist()==YEARS
    check(checks,case,"anchor",k.loc[2026,["real_gdp","gdp_nominal"]].to_numpy()-[580.,600.])
    check(checks,case,"no automatic BOP",cash.bop_ca_financed)
    g=csv(run,"Government_Market")
    check(checks,case,"no BOJ underwriting or reserve supply",g.boj_underwriting+g.reserves_added)
    it=csv(run,"Iterations").groupby("year").tail(1)
    for col in it.filter(regex="residual$|cash_fiscal_delta"):
        check(checks,case,col,it[col],1e-12 if col=="price_identity_residual" else TOL)
    it.to_csv(d/"Convergence.csv",index=False)
    legs=[]
    for kind,file in (("ORIGINAL","Transactions"),("CURRENT_SETTLEMENT","ledger"),("OLD_REPAYMENT","repayments"),
                      ("NONCASH","noncash"),("NEW_UNPAID","unpaid_lines")):
        z=row(csv(run,file))
        z["channel"]=kind
        z["group"]=[category(i,p,q) for p,q,i in zip(z.payer,z.payee,z.item)]
        z["contract_currency"]="UNIDENTIFIED"
        z["value_basis"]="JPY_MODEL_UNIT"
        legs.append(z)
    panel=pd.concat(legs,ignore_index=True)
    panel.to_csv(d/"ROW_Items.csv",index=False)
    current=legs[1]
    old=legs[2]
    noncash=legs[3]
    stock=csv(run,"row_servicing")
    check(checks,case,"bilateral carry",stock.unpaid_open+stock.new_unpaid-stock.old_repaid-stock.unpaid_close)
    past=stock.groupby("year").unpaid_close.sum().reindex(YEARS,fill_value=0.)
    opening=stock.groupby("year").unpaid_open.sum().reindex(YEARS,fill_value=0.)
    check(checks,case,"past closing equals opening",past.shift(fill_value=0.)-opening)
    check(checks,case,"ROW debt servicing equals ROW liabilities",
          byyear(stock[stock.debtor.eq("ROW")],"unpaid_close")-k.AP_ROW)
    check(checks,case,"ROW claims servicing equals ROW assets",
          byyear(stock[stock.creditor.eq("ROW")],"unpaid_close")-k.AR_ROW)
    stock.to_csv(d/"Servicing_Bilateral.csv",index=False)
    eq=csv(run,"reinvest_equity").set_index("year")
    for side,num in (("assets","asset"),("liabilities","liability")):
        diff=[iip_reconcile(op,txn,0.,0.,close)["discrepancy"] for op,txn,close in zip(
            eq[side+"_open"],eq[num+"_addition"],eq[side+"_close"])]
        check(checks,case,"noncash equity "+side,diff)
    new_direct=net(noncash[noncash.item.str.contains("reinvested")],"amount")
    check(checks,case,"reinvested income recognized exactly once",new_direct-eq.asset_addition+eq.liability_addition)
    eq.to_csv(d/"Reinvestment_Equity.csv")
    journal=csv(run,"accounting_journal").query("sector=='ROW'").set_index("year")
    dep=csv(run,"Balance_Sheets").query("sector=='ROW' and instrument=='DEP'").set_index("year")
    paid=byyear(current[current.payer.eq("ROW")],"paid")+byyear(old[old.payer.eq("ROW")],"paid")
    got=byyear(current[current.payee.eq("ROW")],"paid")+byyear(old[old.payee.eq("ROW")],"paid")
    funds=dep.open_asset+got+journal.financing_net
    check(checks,case,"ROW finite funds",(paid-funds).clip(lower=0.))
    check(checks,case,"ROW deposit cash roll",funds-paid-dep.close_asset)
    check(checks,case,"ROW no unidentified financing",journal.financing_net)
    check(checks,case,"NFC no recovery spent before ownership transfer",(-k.DEP_NFC).clip(lower=0.))
    check(checks,case,"HH deposit floor at zero",(-k.DEP_HH).clip(lower=0.))
    offset=csv(run,"trade_offset").set_index("year")
    check(checks,case,"unconfirmed netting refused",offset.symmetric_setoff)
    exp=current[current.group.eq("trade_export")]
    imp=current[current.group.eq("trade_import_content")]
    b=pd.DataFrame(index=k.index)
    for kind,z in (("export",exp),("import",imp)):
        n=z.groupby("year")[["accrued","paid"]].sum()
        b=b.join(n.rename(columns=lambda x:kind+"_"+x))
    b["anchor_trade_availability"]=b.export_accrued.map(lambda x:"UNESTIMATED" if pd.isna(x) else "PRESENT")
    b["export_old_paid_serviced"]=byyear(stock[stock.debtor.eq("ROW") & stock.item.eq("exports")],"old_repaid")
    b["current_receipts_cash_old_separate"]=net(current,"paid")
    b["cash_paid_row"]=paid
    b["cash_received_row"]=got
    b["row_dep_open"]=dep.open_asset
    b["row_dep_close"]=dep.close_asset
    b["row_payables"]=k.AP_ROW
    b["row_receivables"]=k.AR_ROW
    b["primary_income_net_accrual"]=net(current[current.group.eq("primary_income")],"accrued")+net(noncash,"amount")
    b["primary_income_cash_current"]=net(current[current.group.eq("primary_income")],"paid")
    b["raw_CA_KA_mixed"]=-journal.accrual_net
    b["capital_account_separately_identified"]=False
    netclaims=k.AP_ROW-k.AR_ROW
    b["net_claim_change"]=netclaims.diff().fillna(netclaims.iloc[0])
    b["reinvest_transaction"]=eq.asset_addition-eq.liability_addition
    b["row_yen_deposit_change"]=dep.close_asset-dep.open_asset
    b["model_FA"]=b.net_claim_change+b.reinvest_transaction-b.row_yen_deposit_change
    b["eo_unfilled"]=[bop_identity(ca,0.,fa)["eo"] for ca,fa in zip(b.raw_CA_KA_mixed,b.model_FA)]
    b["model_IIP_open"]=(b.model_FA.cumsum()-b.model_FA)-dep.open_asset.iloc[0]
    b["model_IIP_close"]=b.model_FA.cumsum()-dep.open_asset.iloc[0]
    b["model_valuation"]=0.
    b["model_other_changes"]=0.
    check(checks,case,"identified IIP roll",b.model_IIP_open+b.model_FA-b.model_IIP_close)
    check(checks,case,"BOP sign",b.raw_CA_KA_mixed-b.model_FA+b.eo_unfilled)
    b.to_csv(d/"ROW_BOP_IIP.csv")
    try:
        stockbook=csv(run,"External_Books")
    except pd.errors.EmptyDataError:
        assert csv(run,"External_Annual")[["investor_close","bank_close"]].eq(0.).all().all()
        stockbook=pd.DataFrame(columns=["year","origin","item","owner","balance"])
    stockbook.to_csv(d/"Domestic_Assigned_Claim_Owners.csv",index=False)
    annual=k[["real_gdp","gdp_nominal","HH_cash_resource","HH_consumption","HH_disposable","I_firm","capital_close","capacity","gg_pb","AP_GOV","DEP_NFC"]].copy()
    annual["fiscal_shortfall"]=fisc.uncovered_need
    annual["total_unpaid"]=cash.payables_close
    annual["foreign_eq_valuation_not_estimated"]=True
    ownership=csv(run,"External_Annual").set_index("year")
    ownership.to_csv(d/"Assigned_Claims_Annual.csv")
    annual=annual.join(ownership[["bank_acquired","bank_recovered","investor_acquired","investor_recovered"]])
    annual["gni_identified_diagnostic"]=annual.gdp_nominal+b.primary_income_net_accrual
    annual["next_capacity"]=annual.capacity.shift(-1)
    return annual.join(b).assign(case=case)


def main():
    p=argparse.ArgumentParser()
    p.add_argument("runs",type=Path)
    p.add_argument("fixed",type=Path)
    p.add_argument("output",type=Path)
    a=p.parse_args()
    checks=[]
    frames=[read_case(c,a.runs/c,a.output,checks) for c in CASES]
    fixed=csv(a.fixed/"Results","Annual_Comparison").query("case in ['C1S2','C2S2']").copy().set_index("year")
    fixed["case"]=fixed.case.replace({"C1S2":"C1E0","C2S2":"C2E0"})
    references=[]
    for case in ("C1E0","C2E0"):
        path=a.output/case/"ROW_Cash_Comparison.csv"
        baseline=fixed[fixed.case.eq(case)]
        if path.exists():
            baseline=baseline.join(pd.read_csv(path).set_index("year"))
        references.append(baseline)
    combined=pd.concat([*references,*frames])
    combined.to_csv(a.output/"Annual_Comparison.csv")
    cols=["HH_consumption","I_firm","fiscal_shortfall","export_accrued","export_paid","import_accrued","import_paid","export_old_paid_serviced","cash_paid_row","cash_received_row"]
    combined.loc[combined.index>=2027].groupby("case")[cols].sum(min_count=1).to_csv(a.output/"Cumulative.csv")
    for c in ("C1","C2"):
        for f in sorted((a.runs/(c+"E1")).glob("*.csv")):
            assert f.read_bytes()==(a.runs/(c+"E2")/f.name).read_bytes(),(c,f.name)
            check(checks,c,"E1/E2 equivalence "+f.name,[0.])
    repeat=[]
    for case,review in (("C1E2","REPEAT_C1"),("C2E2","REPEAT")):
        ps={f.name for f in (a.runs/case).glob("*.csv")}
        assert ps=={f.name for f in (a.runs/review).glob("*.csv")}
        for f in sorted(ps):
            data=(a.runs/case/f).read_bytes()
            assert data==(a.runs/review/f).read_bytes(),(case,f)
            repeat.append(dict(case=case,path=f,bytes=len(data),sha256=sha256(data).hexdigest()))
    for name in ("Public_SS_Annual","Public_SS_Bilateral","repayments","accounting_journal","Government_Market"):
        assert (a.runs/"OFF"/(name+".csv")).read_bytes()==(a.fixed/"Results/C2S2"/(name+".csv")).read_bytes(),name
        check(checks,"OFF",name+" fixed bytes",[0.])
    pd.DataFrame(checks).to_csv(a.output/"Checks.csv",index=False)
    pd.DataFrame(repeat).to_csv(a.output/"Repeat_Identity.csv",index=False)
    print(len(checks),"checks;",len(repeat),"repeat files")


if __name__=="__main__":
    main()
