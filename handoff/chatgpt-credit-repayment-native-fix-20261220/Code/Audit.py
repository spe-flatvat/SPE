"""Generate matching borrower cash ledgers and check native repayment results."""
from pathlib import Path
import argparse
import pandas as pd

YEARS = range(2026,2056)
TOL = 1e-8
VARIABLES = """gdp_nominal real_gdp capacity capital_open capital_close formation_real depreciation_real
HH_consumption HH_housing_inv HH_disposable HH_cash_resource I_firm F_fin_repl F_fin_exp
F_repl_wanted F_exp_wanted F_fund F_IF nominal_tax gg_pb""".split()


def read(run,name):
    return pd.read_csv(run/(name+".csv"))


def cash_legs(table,sector,value):
    return (table[table.payee.eq(sector)].groupby("year")[value].sum(),
            table[table.payer.eq(sector)].groupby("year")[value].sum())


def verify(label,name,value,checks,tol=TOL):
    maximum = pd.Series(value).abs().max()
    assert maximum <= tol, (label,name,maximum)
    checks.append(dict(case=label,test=name,max_abs_residual=maximum,tolerance=tol))


def borrower_tables(run, target):
    accrual = read(run,"ledger")
    repayments = read(run,"repayments")
    stock=read(run,"Balance_Sheets")
    journal=read(run,"accounting_journal")
    credit=read(run,"Credit_Annual").set_index("year")
    k=read(run,"Kernel_ON_Annual").set_index("year")
    moves=read(run,"Financial_Movements")
    derived=[]
    legs=[]
    for sector in ("HH","NFC"):
        label=sector.lower()
        b=stock.query("sector==@sector and instrument=='DEP'").set_index("year")[["open_asset","close_asset"]]
        l=stock.query("sector==@sector and instrument=='LOAN'").set_index("year")[["open_liability","close_liability"]]
        b=b.join(l).join(moves.query("sector==@sector").set_index("year").drop(columns="sector"))
        b["non_operating_financing"]=journal.query("sector==@sector").set_index("year").financing_net
        for name,table,val in (("incurred",accrual,"accrued"),("current_cash",accrual,"paid"),("prior_cash",repayments,"paid")):
            for direction,amount in zip(("in","out"),cash_legs(table,sector,val)):
                b[name+"_"+direction]=amount.reindex(b.index,fill_value=0.)
        b["cash_residual"]=b.open_asset+b.non_operating_financing+b.current_cash_in-b.current_cash_out+b.prior_cash_in-b.prior_cash_out-b.close_asset
        year=credit.index
        b["incremental_draw"]=credit["executed_"+label]
        b["incremental_principal"]=credit["principal_"+label]
        b["legacy_loan_draw"]=b.loan_draw-b.incremental_draw
        b["legacy_loan_repay"]=b.loan_repay-b.incremental_principal
        b["repayment_cash_from_opening"]=k.get("credit_funds_"+label)
        b["cash_available_before_incremental_repay_ex_draw"]=(
            b.close_asset+b.incremental_principal-b.loan_draw).clip(lower=0.)
        if "repayment_funds_"+label in credit:
            b["mode_repayment_cash"]=credit["repayment_funds_"+label]
        b["origin_of_sales_receipts"]="AGGREGATE_FUNGIBLE_CASH"
        capex=accrual[accrual.payer.eq(sector) & accrual.item.str.startswith("capex_purchase")]
        b["capex_paid"]=capex.groupby("year").paid.sum().reindex(b.index,fill_value=0.)
        b["investment_claims"]=capex.groupby("year").accrued.sum().reindex(b.index,fill_value=0.)
        for kind,table in (("CURRENT",accrual),("OLD_REPAYMENT",repayments)):
            legs.append(table[table.payer.eq(sector)|table.payee.eq(sector)].assign(borrower=sector,cash_timing=kind))
        derived.append(b.assign(borrower=sector))
    b=pd.concat(derived)
    b.to_csv(target/"Borrower_Balances.csv")
    pd.concat(legs).to_csv(target/"Borrower_Transactions.csv",index=False)
    return b


def control_trace(run, output):
    k=read(run,"Kernel_ON_Annual").set_index("year")
    cols="""HH_disposable HH_cash_resource HH_consumption HH_market_consumption owner_service
    HH_Yd HH_Yp HH_Cstar HH_C_desired HH_C_financed HH_fund HH_room HH_floor HH_housing_inv
    DEP_HH RAT_unrealised_C_hh RAT_scale HH_old_arrears_net_cash HH_income_tax HH_soc_contr
    HH_comp HH_prop_rec HH_prop_pay HH_cash_benefits HH_other_net""".split()
    trace=k.loc[2042:2043,cols].transpose()
    trace["difference"]=trace[2043]-trace[2042]
    trace.to_csv(output/"CONTROL_2043_Household.csv")
    l=read(run,"ledger")
    l.loc[l.year.isin([2042,2043]) & (l.payer.eq("HH")|l.payee.eq("HH")|
          (l.payee.eq("NFC") & l.payer.eq("ROW")))].to_csv(output/"CONTROL_2043_Transactions.csv",index=False)


def calculate(run,label,output,checks):
    k=read(run,"Kernel_ON_Annual").set_index("year")
    f=read(run,"Kernel_ON_Fiscal").query("scope=='GENERAL_GOVERNMENT'").set_index("year")
    cash=read(run,"Cash_Annual").set_index("year")
    assert list(k.index)==list(YEARS)
    assert (k.loc[2026,["gdp_nominal","real_gdp"]]==[600.,580.]).all()
    verify(label,"automatic BOP",cash.bop_ca_financed,checks)
    l=read(run,"ledger")
    n=read(run,"noncash")
    external=0.
    for t,col in ((l,"accrued"),(n,"amount")):
        s=t[t.item.str.startswith("property_income_external_") & (t.payer.eq("ROW")|t.payee.eq("ROW"))]
        external+=s[col].where(s.payer.eq("ROW"),-s[col]).groupby(s.year).sum().reindex(k.index,fill_value=0.)
    result=k[VARIABLES].copy()
    result["gni_diagnostic"]=k.gdp_nominal+external
    result["fiscal_gap"]=f.uncovered_need
    result["payables"]=cash.payables_close
    result["receivables"]=k.filter(regex=r"^AR_").sum(axis=1)
    verify(label,"payables/counterparty receivables",result.payables-result.receivables,checks)
    result["nfc_profit"]=read(run,"enterprise_profit").query("sector=='NFC'").set_index("year").entrepreneurial_profit
    result["realized_replacement_proxy"]=k[["I_firm","F_fin_repl"]].min(axis=1,skipna=False)
    result["realized_expansion_proxy"]=k.I_firm-result.realized_replacement_proxy
    it=read(run,"Iterations").groupby("year").tail(1)
    assert it.year.tolist()==list(YEARS)[1:]
    for key in it.filter(regex="residual$|^cash_fiscal_delta$"):
        verify(label,key,it[key],checks,1e-12 if key=="price_identity_residual" else TOL)
    if label!="CONTROL":
        target=output/label
        target.mkdir(exist_ok=True)
        credit=read(run,"Credit_Annual").set_index("year")
        borrower=borrower_tables(run,target)
        x=credit.loc[2027:]
        verify(label,"loan counterpart movements",borrower.open_liability+borrower.loan_draw-borrower.loan_repay-borrower.close_liability,checks)
        verify(label,"borrower cash roll",borrower.cash_residual,checks)
        verify(label,"principal conservation",x.incremental_loans_close.diff().fillna(x.incremental_loans_close.iloc[0])-x.executed_total+x.principal_repaid,checks)
        verify(label,"deposit creation",x.executed_total-x.deposits_created,checks)
        verify(label,"deposit destruction",x.principal_repaid-x.deposits_destroyed,checks)
        verify(label,"new arrears not above principal",(x.arrears_close-x.incremental_loans_close).clip(lower=0.),checks)
        if label in ("R1","R2"):
            c=read(run,"Credit_Cohorts")
            c.to_csv(target/"Credit_Cohorts.csv",index=False)
            summ=c.groupby("year")[["normal","overdue"]].sum().reindex(x.index,fill_value=0.)
            verify(label,"cohort close",summ.normal+summ.overdue-x.incremental_loans_close,checks)
            verify(label,"cohort arrears",summ.overdue-x.arrears_close,checks)
            for side in ("hh","nfc"):
                verify(label,side+" annual delinquency",x["opening_due_"+side]+x["scheduled_"+side]-x["principal_"+side]-x["arrears_"+side+"_close"],checks)
                row=borrower[borrower.borrower.eq(side.upper())].loc[2027:]
                funds=row["cash_available_before_incremental_repay_ex_draw"] if label=="R2" else row["repayment_cash_from_opening"]
                verify(label,side+" cash cap", (x["principal_"+side]-funds).clip(lower=0.),checks)
            for _,z in c.groupby(["borrower","origin"]):
                s=((z.year-z.origin).clip(lower=0,upper=5)/5)*z.original
                verify(label,"cohort equal instalments",s-z.scheduled_to_date,checks)
        result=result.join(credit.drop(columns=["status"],errors="ignore"),rsuffix="_credit")
        credit.to_csv(target/"Credit_Annual.csv")
    return result.assign(case=label)


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("runs",type=Path)
    ap.add_argument("output",type=Path)
    a=ap.parse_args()
    checks=[]
    names={"CONTROL":"CONTROL","STANDARD":"FIN_FINAL_STANDARD","R1":"REPAY_R1","R2":"REPAY_R2"}
    panes=[calculate(a.runs/folder,label,a.output,checks) for label,folder in names.items()]
    control_trace(a.runs/"CONTROL",a.output)
    # R3 is reporting on exactly the same R1 rows. Preserve an explicit numerical comparison.
    r1=panes[2]
    r3=r1.copy()
    r3["case"]="R3"
    delta=r3.select_dtypes("number")-r1.select_dtypes("number")
    verify("R3","display only",delta.abs().max(),checks)
    r3[["normal_hh_close","normal_nfc_close","arrears_hh_close","arrears_nfc_close","case"]].to_csv(a.output/"R3_Normal_Overdue.csv")
    annual=pd.concat(panes)
    annual.to_csv(a.output/"Annual.csv")
    measures="""real_gdp gdp_nominal gni_diagnostic HH_consumption I_firm fiscal_gap
    demand_hh demand_nfc approved_total executed_total scheduled_due principal_repaid new_arrears provision""".split()
    annual[annual.index>=2027].groupby("case")[measures].sum(min_count=1).to_csv(a.output/"Cumulative.csv")
    pd.DataFrame(checks).to_csv(a.output/"Audit.csv",index=False)


if __name__=="__main__":
    main()
