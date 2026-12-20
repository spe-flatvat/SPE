from pathlib import Path
from hashlib import sha256
import shutil
import pandas as pd

R=Path("p-runs")
D=Path("pension/Results")
K=Path("k/Results")
YEARS=list(range(2026,2056))
TOL=1e-8
checks=[]


def read(folder,name):
    return pd.read_csv(folder/(name+".csv"))


def check(case,test,v,tol=TOL):
    err=pd.Series(v).dropna().abs().max()
    assert err<=tol,(case,test,err,tol)
    checks.append((case,test,err,tol))


def agg(a,where,key):
    return a[where].groupby("year")[key].sum().reindex(YEARS,fill_value=0.)


for name in ("ledger","Balance_Sheets","Cash_Annual","Credit_Annual","External_Annual","Government_Bond_Entries"):
    assert (R/"OFF"/(name+".csv")).read_bytes()==(K/"C2K3"/(name+".csv")).read_bytes(),name

ref=read(K,"Annual_Comparison").query("case in ['C1K3','C2K3']").copy()
ref["case"]=ref.case.replace({"C1K3":"C1P0","C2K3":"C2P0"})
p0=read(K,"Sector_Coupon").query("sector=='INS_PENSION' and case in ['C1K3','C2K3']").copy()
p0["case"]=p0.case.replace({"C1K3":"C1P0","C2K3":"C2P0"})
panels=[ref]
ins, books, grants, market, fiscal, iterations, use, credit, ext, unmatched = [],[],[],[],[],[],[],[],[],[]
for case in ("C1P1","C1P2","C2P1","C2P2","C2P3"):
    d=R/case
    a=read(d,"Kernel_ON_Annual").set_index("year")
    m=read(d,"Government_Market").set_index("year")
    q=read(d,"Insurance_Annual").set_index("year")
    coupons=read(d,"Sector_Coupon")
    s=read(d,"Sector_Book")
    l=read(d,"ledger")
    c=read(d,"Credit_Annual").set_index("year")
    e=read(d,"External_Annual").set_index("year")
    cash=read(d,"Cash_Annual").set_index("year")
    f=read(d,"Kernel_ON_Fiscal").set_index(["year","scope"])
    cen=f.xs("CENTRAL",level="scope").loc[2027:]
    gg=f.xs("GENERAL_GOVERNMENT",level="scope")
    it=read(d,"Iterations").groupby("year").tail(1)
    assert a.index.tolist()==YEARS and m.index.tolist()==YEARS[1:] and it.year.tolist()==YEARS[1:],case
    check(case,"2026 anchors",[a.real_gdp[2026]-580.,a.gdp_nominal[2026]-600.])
    check(case,"government actual issue",m.fin_actual+m.hh_actual+m.nfc_actual+m.ins_actual-m.settled)
    check(case,"treasury funding receipt",m.settled-cen.net_issuance)
    check(case,"unabsorbed",m.offer-m.settled-m.unabsorbed)
    check(case,"unraised",m.above_frame+m.unabsorbed-m.unraised)
    check(case,"central shortfall fiscal ledger",m.unraised-cen.uncovered_need)
    check(case,"unchanged fiscal frame",m.frame-cen.frame_cap_nominal)
    check(case,"no automatic funds",cash.bop_ca_financed.loc[2027:]+e.external_cash_created+m.reserves_added+m.boj_underwriting)
    check(case,"purchase actual",m.ins_actual-q.ins_actual)
    assert (q.ins_actual<=q.investable+TOL).all() and (q.ins_actual<=q.willing+TOL).all()
    assert (q.confirmed<=q.custody_open+TOL).all()
    assert (q.investable<=q.confirmed+TOL).all()
    check(case,"custody continuity",q.custody_open-q.custody_close.shift(fill_value=0.))
    check(case,"custody cash and purchase",q.custody_open+q.coupon_paid-q.ins_actual-q.custody_close)
    check(case,"insurer bond roll",q.insurer_bond_close-233.585033-q.ins_actual.cumsum())
    check(case,"policy asset/liability",q.hh_entitlement-q.fund_liab)
    check(case,"insurance policy noncash roll",q.fund_liab-233.585033-q.policy_income_noncash.cumsum())
    check(case,"no unverified live premiums or benefits",q.premium_live+q.benefit_live)
    check(case,"parallel payable continuity",q.old_due_diag-q.benefit_unpaid_diag.shift(fill_value=0.))
    check(case,"parallel benefit unpaid",q.old_due_diag+q.policy_benefit_diag-q.benefit_paid_diag-q.benefit_unpaid_diag)
    check(case,"actual coupon attribution",q.coupon_paid-coupons.query("sector=='INS_PENSION'").set_index("year").paid)
    custody=s.query("instrument=='COUPON_CUSTODY'").groupby("year")[["asset","liability"]].sum()
    check(case,"custody bilateral pair",custody.asset-custody.liability)
    check(case,"capital roll",a.capital_close-a.capital_open+a.depreciation_real-a.formation_real)
    check(case,"next year capital opening",a.capital_open.values[1:]-a.capital_close.values[:-1])
    e2=read(d,"Insurance_Entries")
    signed=e2.delta.where(e2.side.eq("A"),-e2.delta)
    check(case,"paired purchase and attribution entries",signed.groupby(e2.year).sum())
    official=read(d,"Balance_Sheets")
    finbond=official.query("sector=='FIN' and instrument=='BOND'").set_index("year").close_asset
    check(case,"insurer purchases do not expand licensed bank bond assets",
          finbond.loc[2027:]-q.ins_actual.cumsum()-c.bonds_close.loc[2027:])
    split=s.query("instrument=='BOND' and sector in ['BANK','BOJ','INS_PENSION']").groupby("year").asset.sum()
    check(case,"deconsolidated bond assets",split-finbond)
    for key in it:
        if key.endswith("residual") or key=="cash_fiscal_delta":
            check(case,key,it[key],1e-12 if key=="price_identity_residual" else TOL)
    if case.endswith("P1"):
        prior=ref[ref.case.eq(case[:2]+"P0")].set_index("year")
        for name in ("real_gdp","gdp_nominal","HH_consumption","I_firm","capital_close"):
            check(case,"P1 macro exclusion "+name,a[name]-prior[name])
        check(case,"no new investment in P1",q.ins_actual)
        base=p0[p0.case.eq(case[:2]+"P0")].set_index("year")
        check(case,"fixed K3 settlement evidence",q.coupon_paid-base.paid)
    elif case=="C2P3":
        assert q.benefit_unpaid_diag.max()>0.
    a["fiscal_shortfall"]=gg.uncovered_need
    a["gg_pb"]=a.gg_pb.fillna(gg.pb)
    a["nfc_wage_paid"]=agg(l,l.item.eq("wage")&l.payer.eq("NFC"),"paid")
    u=read(d,"unpaid_lines")
    a["government_new_unpaid"]=agg(u,u.payer.eq("GOV"),"unpaid")
    a["nfc_wage_new_unpaid"]=agg(u,u.item.eq("wage")&u.payer.eq("NFC"),"unpaid")
    a["new_credit_nfc"]=c.executed_nfc
    a["bank_purchase"]=e.bank_acquired
    a["bank_recovery"]=e.bank_recovered
    a["next_capacity"]=a.capacity.shift(-1)
    cols="""real_gdp gdp_nominal HH_consumption I_firm capital_close capacity next_capacity gg_pb
            fiscal_shortfall AP_GOV DEP_HH DEP_NFC nfc_wage_paid nfc_wage_new_unpaid government_new_unpaid
            new_credit_nfc bank_purchase bank_recovery""".split()
    panel=a[cols].join(m[["offer","fin_actual","hh_actual","nfc_actual","ins_actual","unabsorbed","above_frame","unraised"]])
    panels.append(panel.join(q[["coupon_paid","benefit_unpaid_diag","custody_close","fund_liab"]]).reset_index().assign(case=case))
    ins.append(q.reset_index().assign(case=case))
    books.append(s.assign(case=case))
    grants.append(coupons.assign(case=case))
    market.append(m.reset_index().assign(case=case))
    fiscal.append(f.reset_index().assign(case=case))
    iterations.append(it.assign(case=case))
    use.append(e2.assign(case=case))
    credit.append(c.reset_index().assign(case=case))
    ext.append(e.reset_index().assign(case=case))
    unmatched.append(u.assign(case=case))
    target=D/case
    target.mkdir(exist_ok=True)
    for name in ("Balance_Sheets","Cash_Annual","ledger","Government_Bond_Entries"):
        shutil.copyfile(d/(name+".csv"),target/(name+".csv"))
    cols=read(K/"C1K3","Supply_Allocation").columns
    a.reset_index()[cols].to_csv(target/"Supply_Allocation.csv",index=False)
annual=pd.concat(panels,ignore_index=True)
annual.to_csv(D/"Annual_Comparison.csv",index=False)
for name,tables in (("Insurance_Annual",ins),("Sector_Book",books),("Sector_Coupons",grants),
                    ("Government_Market",market),("Fiscal_Scope",fiscal),("Convergence",iterations),
                    ("Insurance_Entries",use),("Domestic_Credit",credit),("External_Credit",ext),("Unpaid_Lines",unmatched)):
    pd.concat(tables,ignore_index=True).to_csv(D/(name+".csv"),index=False)
totals="""offer fin_actual hh_actual nfc_actual ins_actual unabsorbed above_frame unraised
    bank_purchase new_credit_nfc government_new_unpaid fiscal_shortfall HH_consumption I_firm coupon_paid""".split()
annual.query("year>=2027").groupby("case")[totals].sum(min_count=1).to_csv(D/"Cumulative.csv")
evidence=[]
for p in sorted((R/"C2P2").glob("*.csv")):
    assert p.read_bytes()==(R/"REPEAT"/p.name).read_bytes(),p
    evidence.append((p.name,p.stat().st_size,sha256(p.read_bytes()).hexdigest()))
pd.DataFrame(evidence,columns=["path","bytes","sha256"]).to_csv(D/"Repeat_Identity.csv",index=False)
pd.DataFrame(checks,columns=["case","check","max_abs","tolerance"]).to_csv(D/"Checks.csv",index=False)
print(annual.query("year==2055")[["case","real_gdp","gdp_nominal","HH_consumption","I_firm","gg_pb","AP_GOV",
                                 "ins_actual","benefit_unpaid_diag"]].to_string(index=False))
print(len(checks),"numerical checks;",len(evidence),"repeated CSV")
