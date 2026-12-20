from hashlib import sha256
from pathlib import Path
import shutil
import pandas as pd

R=Path("cb-runs")
D=Path("cb/Results")
P=Path("pension/Results")
YEARS=list(range(2026,2056))
TOL=1e-8
checks=[]


def rd(d,n):
    return pd.read_csv(d/(n+".csv"))


def ck(case,name,vals,tol=TOL):
    error=pd.Series(vals).dropna().abs().max()
    assert error<=tol,(case,name,error,tol)
    checks.append((case,name,error,tol))


for name in ("ledger","Balance_Sheets","Cash_Annual","Government_Bond_Entries"):
    assert (R/"OFF"/(name+".csv")).read_bytes()==(P/"C2P2"/(name+".csv")).read_bytes(),name

p0=rd(P,"Annual_Comparison").query("case in ['C1P2','C2P2']").copy()
p0["case"]=p0.case.replace({"C1P2":"C1J0","C2P2":"C2J0"})
panels=[p0]
journals,boj,books,fiscals,credits,exts,iters,markets,unpaids=[],[],[],[],[],[],[],[],[]
for case in ("C1J1","C1J2","C1J2B","C2J1","C2J2","C2J2B"):
    d=R/case
    a=rd(d,"Kernel_ON_Annual").set_index("year")
    b=rd(d,"BOJ_Annual").set_index("year")
    book=rd(d,"Sector_Book")
    f=rd(d,"Kernel_ON_Fiscal").set_index(["year","scope"])
    gg=f.xs("GENERAL_GOVERNMENT",level="scope")
    cen=f.xs("CENTRAL",level="scope").loc[2027:]
    q=rd(d,"Government_Market").set_index("year")
    l=rd(d,"ledger")
    u=rd(d,"unpaid_lines")
    cash=rd(d,"Cash_Annual").set_index("year")
    j=rd(d,"BOJ_Entries")
    c=rd(d,"Credit_Annual").set_index("year")
    e=rd(d,"External_Annual").set_index("year")
    it=rd(d,"Iterations").groupby("year").tail(1)
    assert a.index.tolist()==YEARS and b.index.tolist()==YEARS[1:] and it.year.tolist()==YEARS[1:]
    ck(case,"anchor",[a.real_gdp[2026]-580.,a.gdp_nominal[2026]-600.])
    ck(case,"reserve locked",b.confirmed_reserves-394.859)
    ck(case,"no automatic supply",b.new_reserves+b.automatic_underwriting+q.reserves_added+q.boj_underwriting+
       cash.bop_ca_financed.loc[2027:]+e.external_cash_created)
    ck(case,"treasury exact funding",b.treasury_receipt-b.tax_paid-b.remit_paid)
    ck(case,"treasury applied once",b.treasury_receipt-b.treasury_posted)
    ck(case,"underwriting absent",q.settled-cen.net_issuance)
    ck(case,"fiscal frame",q.frame-cen.frame_cap_nominal)
    ck(case,"cash shortfall not removed",q.unraised-cen.uncovered_need)
    ck(case,"net debt carry",cen.debt_close-cen.debt_open-cen.net_financing)
    ck(case,"custody roll",b.custody_close-b.opening_custody-b.coupon_paid+
       b.tax_paid+b.remit_paid+b.interest_setoff)
    ck(case,"separate noncash coupon receivable",b.coupon_unpaid_close-b.coupon_unpaid_close.shift(fill_value=0.)
       -b.coupon_accrued+b.coupon_paid)
    ck(case,"opening custody carry",b.opening_custody-b.custody_close.shift(fill_value=0.))
    ck(case,"interest due carried",b.interest_unpaid_close-b.interest_unpaid_close.shift(fill_value=0.)-
       b.interest_accrued+b.interest_setoff)
    ck(case,"tax payable carry",b.tax_unpaid_close-b.tax_unpaid_close.shift(fill_value=0.)-
       b.tax_accrued+b.tax_paid)
    ck(case,"appropriation lag",b.remit_eligible_open-b.remit_unpaid_close.shift(fill_value=0.))
    ck(case,"remittance unpaid",b.remit_unpaid_close-b.remit_eligible_open-b.remit_declared+b.remit_paid)
    ck(case,"legal reserve roll",b.legal_close-b.legal_close.shift(fill_value=0.)-b.legal_increment)
    assert (b.remit_paid<=b.remit_eligible_open+TOL).all()
    assert (b.tax_paid+b.remit_paid+b.interest_setoff<=b.opening_custody+TOL).all()
    assert (b.loc[b.pretax-b.carried_loss_open<=0,"remit_declared"]==0).all()
    if case.endswith("J1"):
        ck(case,"no reserve interest J1",b.interest_accrued)
    else:
        ck(case,"specified interest on known reserves",b.interest_accrued-394.859*.005475)
    if not case.endswith("J2B"):
        ck(case,"interest remains unsettled",b.interest_setoff)
    signed=j.delta.where(j.side.eq("A"),-j.delta)
    ck(case,"transaction pair",signed.groupby([j.year,j.channel]).sum())
    cash_entries=j[j.channel.isin(["TAX_CASH","REMIT_CASH"]) & j.sector.eq("GOV") & j.instrument.eq("DEP")]
    ck(case,"treasury receipt in pair",b.treasury_receipt-cash_entries.groupby("year").delta.sum().reindex(b.index,fill_value=0.))
    gov_journal=rd(d,"accounting_journal").query("sector=='GOV'").set_index("year")
    expected_native_funding=cen.net_issuance+b.treasury_posted
    ck(case,"treasury receipt reaches actual GOV financing without second flow",
       gov_journal.financing_net.loc[2027:]-expected_native_funding)
    custody=book.query("instrument=='COUPON_CUSTODY'").groupby("year")[["asset","liability"]].sum()
    ck(case,"custody counterclaim total",custody.asset-custody.liability)
    own=book.query("sector=='BOJ'").groupby("year")[["asset","liability"]].sum()
    ck(case,"BOJ scoped balance sheet",own.asset-own.liability)
    res=book.query("instrument=='RESERVES'").groupby("year")[["asset","liability"]].sum()
    ck(case,"reserve asset and liability match",res.asset-res.liability)
    ck(case,"reserve flow zero",res.asset.diff())
    ck(case,"capital identity",a.capital_close-a.capital_open+a.depreciation_real-a.formation_real)
    ck(case,"capital carries",a.capital_open.values[1:]-a.capital_close.values[:-1])
    for key in it:
        if key.endswith("residual") or key=="cash_fiscal_delta":
            ck(case,key,it[key],1e-12 if key=="price_identity_residual" else TOL)
    a["fiscal_shortfall"]=gg.uncovered_need
    a["gg_pb"]=a.gg_pb.fillna(gg.pb)
    a["total_arrears"]=cash.payables_close
    a["new_credit_nfc"]=c.executed_nfc
    a["bank_purchase"]=e.bank_acquired
    a["bank_recovery"]=e.bank_recovered
    a["next_capacity"]=a.capacity.shift(-1)
    a["gov_cash_new_unpaid"]=u[u.payer.eq("GOV")].groupby("year").unpaid.sum().reindex(YEARS,fill_value=0.)
    a["nfc_wage_new_unpaid"]=u[u.payer.eq("NFC")&u.item.eq("wage")].groupby("year").unpaid.sum().reindex(YEARS,fill_value=0.)
    a["government_paid"]=l[l.payer.eq("GOV")].groupby("year").paid.sum().reindex(YEARS,fill_value=0.)
    scope="""real_gdp gdp_nominal HH_consumption I_firm gg_pb fiscal_shortfall AP_GOV total_arrears
       DEP_HH DEP_NFC capital_close capacity next_capacity bank_purchase bank_recovery new_credit_nfc
       gov_cash_new_unpaid nfc_wage_new_unpaid government_paid""".split()
    z=a[scope].join(q[["offer","settled","unabsorbed","above_frame","unraised","ins_actual"]])
    z=z.join(b[["treasury_receipt","tax_paid","remit_paid","remit_declared","interest_accrued","interest_setoff","custody_close"]])
    panels.append(z.reset_index().assign(case=case))
    for table,lst in ((b.reset_index(),boj),(j,journals),(book,books),(f.reset_index(),fiscals),
                     (c.reset_index(),credits),(e.reset_index(),exts),(it,iters),(q.reset_index(),markets),(u,unpaids)):
        lst.append(table.assign(case=case))
    dest=D/case;dest.mkdir(exist_ok=True)
    for name in ("ledger","Balance_Sheets","Cash_Annual","BOJ_Entries"):
        shutil.copyfile(d/(name+".csv"),dest/(name+".csv"))
    cols=rd(P/"C2P2","Supply_Allocation").columns
    a.reset_index()[cols].to_csv(dest/"Supply_Allocation.csv",index=False)
annual=pd.concat(panels,ignore_index=True)
annual.to_csv(D/"Annual_Comparison.csv",index=False)
for name,table in (("BOJ_Annual",boj),("BOJ_Entries",journals),("Sector_Book",books),("Fiscal_Scope",fiscals),
                   ("Domestic_Credit",credits),("External_Credit",exts),("Convergence",iters),
                   ("Government_Market",markets),("Unpaid_Lines",unpaids)):
    pd.concat(table,ignore_index=True).to_csv(D/(name+".csv"),index=False)
totals="""treasury_receipt tax_paid remit_paid remit_declared interest_accrued interest_setoff
         offer unabsorbed unraised fiscal_shortfall new_credit_nfc bank_purchase HH_consumption I_firm""".split()
annual.query("year>=2027").groupby("case")[totals].sum(min_count=1).to_csv(D/"Cumulative.csv")
evidence=[]
for p in sorted((R/"C2J2B").glob("*.csv")):
    assert p.read_bytes()==(R/"REPEAT"/p.name).read_bytes(),p
    evidence.append((p.name,p.stat().st_size,sha256(p.read_bytes()).hexdigest()))
pd.DataFrame(evidence,columns=["path","bytes","sha256"]).to_csv(D/"Repeat_Identity.csv",index=False)
pd.DataFrame(checks,columns=["case","check","max_abs","tolerance"]).to_csv(D/"Checks.csv",index=False)
print(annual.query("year==2055")[["case","real_gdp","gdp_nominal","HH_consumption","I_firm","gg_pb","AP_GOV",
                                 "treasury_receipt","interest_setoff"]].to_string(index=False))
print(len(checks),"numeric tests;",len(evidence),"repeated CSV")
