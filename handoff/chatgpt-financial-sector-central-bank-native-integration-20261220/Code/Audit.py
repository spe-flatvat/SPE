from pathlib import Path
import shutil
from hashlib import sha256
import pandas as pd

R=Path("k-runs")
OUT=Path("k/Results")
G=Path("gov/Results")
YEARS=list(range(2026,2056))
TOL=1e-8
checks=[]


def rd(d,n):
    return pd.read_csv(d/(n+".csv"))


def near(case,name,delta,tol=TOL):
    maximum=pd.Series(delta).dropna().abs().max()
    assert maximum<=tol,(case,name,maximum,tol)
    checks.append((case,name,maximum,tol))


def flows(l,item,payer,field="paid",payee=None):
    ok=l.item.eq(item)&l.payer.eq(payer)
    if payee:
        ok &= l.payee.eq(payee)
    return l[ok].groupby("year")[field].sum().reindex(YEARS,fill_value=0.)


for n in ("ledger","Balance_Sheets","Cash_Annual","Credit_Annual","External_Annual","Bond_Sales"):
    assert (R/"OFF"/(n+".csv")).read_bytes()==(G/"C1G1"/(n+".csv")).read_bytes(),n

reference=rd(G,"Annual_Comparison").query("case in ['C1G1','C2G1','C1G2','C2G2']").copy()
reference["case"]=reference.case.replace({"C1G1":"C1K0","C2G1":"C2K0"})
panels=[reference]
markets,books,coupons,iterations,decisions,capacities,fiscal,trace=[],[],[],[],[],[],[],[]
for case in ("C1K1","C1K2","C1K3","C2K1","C2K2","C2K3"):
    d=R/case
    a=rd(d,"Kernel_ON_Annual").set_index("year")
    m=rd(d,"Government_Market").set_index("year")
    c=rd(d,"Credit_Annual").set_index("year")
    e=rd(d,"External_Annual").set_index("year")
    b=rd(d,"Bond_Sales").set_index("year")
    cash=rd(d,"Cash_Annual").set_index("year")
    f=rd(d,"Kernel_ON_Fiscal").set_index(["year","scope"])
    central=f.xs("CENTRAL",level="scope").loc[2027:]
    gg=f.xs("GENERAL_GOVERNMENT",level="scope")
    ledger=rd(d,"ledger")
    unpaid=rd(d,"unpaid_lines")
    repaid=rd(d,"repayments")
    stock=rd(d,"Balance_Sheets")
    bonds=stock.query("instrument=='BOND'").copy()
    bonds["asset_flow"]=bonds.close_asset-bonds.open_asset
    bonds["liab_flow"]=bonds.close_liability-bonds.open_liability
    dc=rd(d,"Credit_Choice")
    capacity=rd(d,"Capacity_Choice").set_index("year")
    it=rd(d,"Iterations").groupby("year").tail(1)
    assert a.index.tolist()==YEARS and m.index.tolist()==YEARS[1:] and it.year.tolist()==YEARS[1:],case
    near(case,"anchor",[a.gdp_nominal[2026]-600.,a.real_gdp[2026]-580.])
    near(case,"market clears to placement",m.fin_actual+m.hh_actual+m.nfc_actual-m.settled)
    near(case,"HH approval and execution",m.hh_actual-m.hh_approved)
    near(case,"NFC approval and execution",m.nfc_actual-m.nfc_approved)
    near(case,"FIN approval and execution",m.fin_actual-m.fin_approved)
    near(case,"market unabsorbed",m.offer-m.settled-m.unabsorbed)
    near(case,"frame vs unabsorbed",m.above_frame+m.unabsorbed-m.unraised)
    near(case,"existing central financing",central.net_issuance-m.settled)
    near(case,"existing central frame",central.frame_cap_nominal-m.frame)
    near(case,"fiscal shortfall",central.uncovered_need-m.unraised)
    near(case,"no automatic funds",cash.bop_ca_financed.loc[2027:]+m.reserves_added+m.boj_underwriting+e.external_cash_created)
    near(case,"opening capital carry",a.capital_open.values[1:]-a.capital_close.values[:-1])
    near(case,"productive capital identity",a.capital_close-a.capital_open+a.depreciation_real-a.formation_real)
    near(case,"agreed FIN pool",capacity.gov_allocated-m.fin_actual)
    pools=dc.groupby("year")[["liq_used","cap_used"]].sum()
    near(case,"shared liquidity",capacity.liquidity_before-capacity.liquidity_after-pools.liq_used)
    near(case,"shared capital",capacity.capital_before-capacity.capital_after-pools.cap_used)
    near(case,"GOV booked debt",bonds.query("sector=='GOV'").set_index("year").liab_flow.loc[2027:]-m.settled)
    near(case,"HH holder",bonds.query("sector=='HH'").set_index("year").asset_flow.loc[2027:]-m.hh_actual-b.sold)
    near(case,"NFC holder",bonds.query("sector=='NFC'").set_index("year").asset_flow.loc[2027:]-m.nfc_actual)
    near(case,"FIN holder",bonds.query("sector=='FIN'").set_index("year").asset_flow.loc[2027:]-m.fin_actual+b.sold)
    assert (m.hh_actual+m.hh_secondary<=m.hh_combined_wish+TOL).all(),case
    if case.endswith(("K2","K3")):
        hh_open=a.DEP_HH.shift().loc[2027:]
        nfc_open=a.DEP_NFC.shift().loc[2027:]
        assert (m.hh_actual+m.hh_secondary<=.05*hh_open.clip(lower=0.)+TOL).all(),case
        assert (m.nfc_actual<=.05*nfc_open.clip(lower=0.)+TOL).all(),case
        assert (m.nfc_actual<=1.91*a.gdp_nominal.loc[2027:]/600+TOL).all(),case
    else:
        near(case,"no new household or NFC purchase in K1",m.hh_actual+m.nfc_actual)
    entries=rd(d,"Government_Bond_Entries")
    signed=entries.delta.where(entries.side.eq("A"),-entries.delta)
    near(case,"primary double entry",signed.groupby(entries.year).sum())
    near(case,"government arrears roll",a.AP_GOV-a.AP_GOV.shift(fill_value=0.)-
         unpaid[unpaid.payer.eq("GOV")].groupby("year").unpaid.sum().reindex(YEARS,fill_value=0.)+
         repaid[repaid.payer.eq("GOV")].groupby("year").paid.sum().reindex(YEARS,fill_value=0.))
    for name in it:
        if name.endswith("residual") or name=="cash_fiscal_delta":
            near(case,name,it[name],1e-12 if name=="price_identity_residual" else TOL)
    if case.endswith(("K1","K3")):
        s=rd(d,"Sector_Book")
        co=rd(d,"Sector_Coupon")
        finance=s[s.sector.isin(["BANK","BOJ","INS_PENSION","OTHER_FIN"])]
        hold=finance.query("instrument=='BOND'").groupby("year").asset.sum()
        near(case,"deconsolidated bonds",hold-bonds.query("sector=='FIN'").set_index("year").close_asset)
        reserve=finance.query("instrument=='RESERVES'").groupby("year")[["asset","liability"]].sum()
        near(case,"reserve consolidation",reserve.asset-reserve.liability)
        near(case,"reserve flow zero",reserve.asset.diff().dropna())
        covered=finance.query("instrument=='COUPON_CUSTODY'").groupby("year")[["asset","liability"]].sum()
        near(case,"coupon custody pair",covered.asset-covered.liability)
        near(case,"restricted receipts carry",covered.asset-co.groupby("year").paid.sum().cumsum())
        assert (co.groupby("year").paid.sum()<=flows(ledger,"gg_interest_paid","GOV",payee="FIN").loc[2027:]+TOL).all()
        books.append(s.assign(case=case))
        coupons.append(co.assign(case=case))
    a["fiscal_shortfall"]=gg.uncovered_need
    a["gg_pb"]=a.gg_pb.fillna(gg.pb)
    a["total_arrears"]=cash.payables_close
    a["government_new_unpaid"]=unpaid[unpaid.payer.eq("GOV")].groupby("year").unpaid.sum().reindex(YEARS,fill_value=0.)
    a["new_credit_nfc"]=c.executed_nfc
    a["credit_approved"]=c.approved_total
    a["principal_repaid"]=c.principal_repaid
    a["bank_purchase"]=e.bank_acquired
    a["bank_recovery"]=e.bank_recovered
    a["nfc_wage_new_unpaid"]=flows(unpaid,"wage","NFC",field="unpaid")
    a["nfc_wage_paid"]=flows(ledger,"wage","NFC")
    a["hh_coupon_paid"]=flows(ledger,"gg_interest_direct_holder","GOV",payee="HH")
    a["nfc_coupon_paid"]=flows(ledger,"gg_interest_direct_holder","GOV",payee="NFC")
    a["fin_coupon_paid"]=flows(ledger,"gg_interest_paid","GOV",payee="FIN")
    a["next_capacity"]=a.capacity.shift(-1)
    a["hh_securities"]=bonds.query("sector=='HH'").set_index("year").close_asset
    a["nfc_securities"]=bonds.query("sector=='NFC'").set_index("year").close_asset
    a["sold"]=b.sold
    cols="""real_gdp gdp_nominal HH_consumption I_firm capital_close capacity next_capacity
        gg_pb fiscal_shortfall total_arrears government_new_unpaid AP_GOV DEP_HH DEP_NFC hh_securities nfc_securities
        hh_coupon_paid nfc_coupon_paid fin_coupon_paid new_credit_nfc principal_repaid credit_approved
        nfc_wage_paid nfc_wage_new_unpaid bank_purchase bank_recovery sold""".split()
    panels.append(a[cols].join(m[["offer","fin_actual","hh_actual","nfc_actual","unabsorbed","above_frame","unraised"]]).reset_index().assign(case=case))
    markets.append(m.reset_index().assign(case=case))
    capacities.append(capacity.reset_index().assign(case=case))
    decisions.append(dc.assign(case=case))
    iterations.append(it.assign(case=case))
    fiscal.append(f.reset_index().assign(case=case))
    trace.append(rd(d,"Government_Cash_Attribution").assign(case=case))
    dest=OUT/case
    dest.mkdir(exist_ok=True)
    for name in ("ledger","Balance_Sheets","Cash_Annual","Government_Bond_Entries","Credit_Annual","External_Annual"):
        shutil.copyfile(d/(name+".csv"),dest/(name+".csv"))
    a.reset_index()[rd(G/"C1G1","Supply_Allocation").columns].to_csv(dest/"Supply_Allocation.csv",index=False)

f=rd(Path("k/Data"),"Observed_Holder_Reconciliation_FY2025")
v=f.set_index("item").iloc[:,0]
members=["financial institutions","non-financial corporations","central government","local governments","social security funds",
         "households","NPISH","overseas (long-term bonds)"]
issue=v.iloc[0]
near("FoF","long-term holders close",[sum(v["holder: "+n] for n in members)-issue],1e-6)
near("FoF","issuer scopes close",[v.loc[v.index.str.startswith("liability:")].sum()-issue],1e-6)
annual=pd.concat(panels,ignore_index=True)
annual.to_csv(OUT/"Annual_Comparison.csv",index=False)
for name,table in (("Government_Market_Annual",markets),("Sector_Book",books),("Sector_Coupon",coupons),
                   ("Convergence",iterations),("Shared_Capacity",capacities),("Allocation_Decisions",decisions),
                   ("Fiscal_Scope",fiscal),("Government_Cash_Attribution",trace)):
    pd.concat(table,ignore_index=True).to_csv(OUT/(name+".csv"),index=False)
annual.query("year>=2027").groupby("case")["offer fin_actual hh_actual nfc_actual unabsorbed above_frame unraised new_credit_nfc bank_purchase HH_consumption I_firm fiscal_shortfall".split()].sum(min_count=1).to_csv(OUT/"Cumulative.csv")
evidence=[]
for p in sorted((R/"C2K3").glob("*.csv")):
    clone=R/"REPEAT"/p.name
    assert p.read_bytes()==clone.read_bytes(),p
    evidence.append((p.name,p.stat().st_size,sha256(p.read_bytes()).hexdigest()))
pd.DataFrame(evidence,columns=["path","bytes","sha256"]).to_csv(OUT/"Repeat_Identity.csv",index=False)
pd.DataFrame(checks,columns=["case","check","max_abs","tolerance"]).to_csv(OUT/"Checks.csv",index=False)
print(annual.query("year==2055")[["case","real_gdp","gdp_nominal","HH_consumption","I_firm","gg_pb","AP_GOV","nfc_wage_new_unpaid","nfc_actual","hh_actual"]].to_string(index=False))
print(len(checks),"numeric tests;",len(evidence),"repeated CSV")
