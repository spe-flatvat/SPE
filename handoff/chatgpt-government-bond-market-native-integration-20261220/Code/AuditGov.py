from pathlib import Path
from hashlib import sha256
import shutil
import pandas as pd

OUT=Path("gov/Results")
RUN=Path("gov-runs")
PRIOR=Path("delivery/Results")
TOL=1e-8
YEARS=list(range(2026,2056))
checks=[]


def read(d,name):
    return pd.read_csv(d/(name+".csv"))


def near(case,label,values,tol=TOL):
    x=pd.Series(values).dropna().abs().max()
    assert x<=tol,(case,label,x,tol)
    checks.append((case,label,x,tol))


def annual(table,label,payer=None,payee=None,col="paid"):
    ok=table.item.eq(label) if label else pd.Series(True,index=table.index)
    if payer:
        ok &= table.payer.eq(payer)
    if payee:
        ok &= table.payee.eq(payee)
    return table[ok].groupby("year")[col].sum().reindex(YEARS,fill_value=0.)


old=read(PRIOR,"Annual_Comparison")
off=read(RUN/"OFF","Kernel_ON_Annual").set_index("year")
ref=old.query("case=='C1'").set_index("year")
for col in ("real_gdp","gdp_nominal","HH_consumption","I_firm","capital_close","gg_pb","DEP_HH","DEP_NFC"):
    near("OFF","fixed C1 "+col,off[col]-ref[col])
for name in ("ledger","Balance_Sheets","Cash_Annual","Credit_Annual","External_Annual","Bond_Sales"):
    assert (RUN/"OFF"/(name+".csv")).read_bytes()==(PRIOR/"C1"/(name+".csv")).read_bytes(), name
fixed=old[old.case.isin(["C1","C2"])].copy()
fixed["offer"]=fixed.government_net_issuance.clip(lower=0.)
fixed["fin_actual"]=fixed.offer
fixed["hh_actual"]=0.
fixed["unabsorbed"]=0.
for case in ("C1","C2"):
    src=read(PRIOR/case,"Cash_Annual").set_index("year")
    mask=fixed.case.eq(case)
    fixed.loc[mask,"government_new_unpaid"]=fixed.loc[mask,"year"].map(src.get("unpaid_GOV",pd.Series(dtype=float))).fillna(0.)
    fixed.loc[mask,"AP_GOV"]=fixed.loc[mask,"year"].map(src.get("pay_GOV",pd.Series(dtype=float))).fillna(0.)
fixed.case=fixed.case+"G0"
panels=[fixed]
market_tables, choice_tables, capacity_tables, convergence, trace_tables, finance_tables=[],[],[],[],[],[]
for case in ("C1G1","C1G2","C2G1","C2G2"):
    d=RUN/case
    k=read(d,"Kernel_ON_Annual").set_index("year")
    assert k.index.to_list()==YEARS,(case,k.index.to_list())
    m=read(d,"Government_Market").set_index("year")
    f=read(d,"Kernel_ON_Fiscal").set_index(["year","scope"])
    central=f.xs("CENTRAL",level="scope").loc[2027:]
    gg=f.xs("GENERAL_GOVERNMENT",level="scope")
    cash=read(d,"Cash_Annual").set_index("year")
    credit=read(d,"Credit_Annual").set_index("year")
    ext=read(d,"External_Annual").set_index("year")
    b=read(d,"Bond_Sales").set_index("year")
    l=read(d,"ledger")
    u=read(d,"unpaid_lines")
    oldpay=read(d,"repayments")
    bs=read(d,"Balance_Sheets")
    cap=read(d,"Capacity_Choice").set_index("year")
    decisions=read(d,"Credit_Choice")
    primary=read(d,"Government_Bond_Entries")
    cmp=read(d,"Government_Cash_Attribution")
    it=read(d,"Iterations").groupby("year").tail(1)
    assert m.index.to_list()==YEARS[1:]
    near(case,"2026 anchors",[k.real_gdp[2026]-580.,k.gdp_nominal[2026]-600.])
    near(case,"net need identity",m.net_need-m.offer-m.above_frame)
    assert (m.offer<=m.frame+TOL).all()
    near(case,"placement split",m.settled-m.fin_actual-m.hh_actual)
    near(case,"approved means paid, FIN",m.fin_actual-m.fin_approved)
    near(case,"approved means paid, HH",m.hh_actual-m.hh_approved)
    near(case,"unabsorbed",m.offer-m.settled-m.unabsorbed)
    near(case,"unraised without duplication",m.unraised-m.above_frame-m.unabsorbed)
    near(case,"issuer closure",central.net_issuance-m.settled)
    near(case,"fiscal cash identity",central.unallocated_cash-central.balance-central.net_financing-
         central.asset_drawdown+central.asset_acquisition)
    near(case,"central debt identity",central.debt_close-central.debt_open-central.net_financing)
    near(case,"government market shortfall inside fiscal gap",central.uncovered_need-m.unraised)
    near(case,"central issuance frame",central.frame_cap_nominal-m.frame)
    near(case,"no unsourced finance",m.reserves_added+m.boj_underwriting+cash.bop_ca_financed.loc[2027:]+ext.external_cash_created)
    # The actual loan/deposit/bond ledger is checked independently of the pure double entry.
    entry=primary.assign(signed=primary.delta.where(primary.side.eq("A"),-primary.delta))
    near(case,"double entry",entry.groupby("year").signed.sum())
    bonds=bs.query("instrument=='BOND'").copy()
    bonds["asset_change"]=bonds.close_asset-bonds.open_asset
    bonds["liability_change"]=bonds.close_liability-bonds.open_liability
    near(case,"GOV booked liability",bonds.query("sector=='GOV'").set_index("year").liability_change.loc[2027:]-m.settled)
    near(case,"HH booked bonds",bonds.query("sector=='HH'").set_index("year").asset_change.loc[2027:]-m.hh_actual-b.sold)
    near(case,"FIN booked bonds",bonds.query("sector=='FIN'").set_index("year").asset_change.loc[2027:]-m.fin_actual+b.sold)
    assert (m.hh_actual+m.hh_secondary<=m.hh_combined_wish+TOL).all()
    assert (m.hh_actual<=m.confirmed_hh_cash+TOL).all()
    if case.endswith("G1"):
        near(case,"no HH primary in G1",m.hh_actual)
    aggregate=decisions.groupby("year")[["liq_used","cap_used"]].sum()
    near(case,"shared pool liquidity",cap.liquidity_before-cap.liquidity_after-aggregate.liq_used)
    near(case,"shared pool capital",cap.capital_before-cap.capital_after-aggregate.cap_used)
    near(case,"FIN in shared pool",cap.gov_allocated-m.fin_actual)
    near(case,"credit principal identity",credit.incremental_loans_close-
        credit.incremental_loans_close.shift(fill_value=0.).fillna(0.)-credit.executed_total+credit.principal_repaid)
    near(case,"external balance roll",ext.bank_close-ext.bank_open-ext.bank_acquired+ext.bank_recovered)
    near(case,"incremental interest remains zero",credit.net_interest_new)
    near(case,"productive asset identity",k.capital_close-k.capital_open+k.depreciation_real-k.formation_real)
    near(case,"productive capital carry",k.capital_open.values[1:]-k.capital_close.values[:-1])
    assert it.year.tolist()==YEARS[1:]
    for col in it:
        if col.endswith("residual") or col=="cash_fiscal_delta":
            near(case,col,it[col],1e-12 if col=="price_identity_residual" else TOL)
    convergence.append(it.assign(case=case))
    m["GOV_current_payment_loss_same_trial"]=cmp.groupby("year").direct_paid_difference.sum().reindex(m.index,fill_value=0.)
    m["market_shortfall_minus_attributed_current_payments"]=m.unabsorbed-m.GOV_current_payment_loss_same_trial
    m["government_operating_paid"]=annual(l,None,"GOV").reindex(m.index)
    m["government_operating_in"]=annual(l,None,payee="GOV").reindex(m.index)
    m["government_new_unpaid"]=annual(u,None,"GOV",col="unpaid").reindex(m.index)
    m["government_payable_close"]=k.AP_GOV
    m["government_old_repaid"]=annual(oldpay,None,"GOV").reindex(m.index)
    near(case,"government outstanding carry",k.AP_GOV-k.AP_GOV.shift(fill_value=0.)-
         annual(u,None,"GOV",col="unpaid")+annual(oldpay,None,"GOV"))
    m["hh_government_coupon_paid"]=annual(l,"gg_interest_direct_holder","GOV","HH")
    m["fin_government_coupon_paid"]=annual(l,"gg_interest_paid","GOV","FIN")
    market_tables.append(m.reset_index().assign(case=case))
    trace_tables.append(cmp.assign(case=case))
    choice_tables.append(decisions.assign(case=case))
    cap=cap.rename(columns={"gov_residual_purchase":"fin_actual_recorded","gov_capacity_reabsorbed":"legacy_reference_capacity_measure"})
    capacity_tables.append(cap.reset_index().assign(case=case))
    finance_tables.append(f.reset_index().assign(case=case))
    k["nfc_wage_paid"]=annual(l,"wage","NFC","HH")
    k["nfc_wage_new_unpaid"]=annual(u,"wage","NFC","HH",col="unpaid")
    k["nfc_row_export_new_unpaid"]=annual(u,"exports","ROW","NFC",col="unpaid")
    k["government_new_unpaid"]=annual(u,None,"GOV",col="unpaid")
    k["next_capacity"]=k.capacity.shift(-1)
    k["fiscal_shortfall"]=gg.uncovered_need
    k["gg_pb"]=k.gg_pb.fillna(gg.pb)
    k["total_arrears"]=cash.payables_close
    for label,table,col in (("sold",b,"sold"),("new_credit_nfc",credit,"executed_nfc"),
        ("new_credit_hh",credit,"executed_hh"),("credit_approved",credit,"approved_total"),
        ("principal_repaid",credit,"principal_repaid"),("bank_purchase",ext,"bank_acquired"),
        ("bank_recovery",ext,"bank_recovered")):
        k[label]=table[col]
    keys="""real_gdp gdp_nominal HH_consumption I_firm capital_close capacity next_capacity
            gg_pb fiscal_shortfall total_arrears DEP_HH DEP_NFC nfc_wage_paid nfc_wage_new_unpaid
            nfc_row_export_new_unpaid government_new_unpaid AP_GOV sold new_credit_nfc new_credit_hh
            credit_approved principal_repaid bank_purchase bank_recovery""".split()
    panels.append(k[keys].reset_index().join(m[["offer","fin_actual","hh_actual","unabsorbed","unraised","above_frame"]],on="year").assign(case=case))
    # Individual original native evidence. The large transaction files are preserved as CSV.
    dest=OUT/case
    dest.mkdir(exist_ok=True)
    for name in ("ledger","Balance_Sheets","Cash_Annual","Credit_Annual","External_Annual",
                 "Bond_Sales","Government_Bond_Entries","accounting_journal","unpaid_lines","repayments"):
        shutil.copyfile(d/(name+".csv"),dest/(name+".csv"))
    k.reset_index()[read(PRIOR/"C1","Supply_Allocation").columns].to_csv(dest/"Supply_Allocation.csv",index=False)
annuals=pd.concat(panels,ignore_index=True)
for name,tables in (("Government_Market_Annual",market_tables),("Decision_Annual",choice_tables),
                    ("Shared_Capacity",capacity_tables),("Government_Cash_Attribution",trace_tables),
                    ("Convergence",convergence),("Fiscal_Scope",finance_tables)):
    pd.concat(tables,ignore_index=True).to_csv(OUT/(name+".csv"),index=False)
annuals.to_csv(OUT/"Annual_Comparison.csv",index=False)
flows="""offer fin_actual hh_actual unabsorbed unraised above_frame bank_purchase bank_recovery
         new_credit_nfc new_credit_hh principal_repaid I_firm HH_consumption government_new_unpaid fiscal_shortfall""".split()
annuals.query("year>=2027").groupby("case")[flows].sum(min_count=1).to_csv(OUT/"Cumulative.csv")
evidence=[]
for p in sorted((RUN/"C2G2").glob("*.csv")):
    q=RUN/"REPEAT"/p.name
    assert p.read_bytes()==q.read_bytes(),p
    evidence.append((p.name,p.stat().st_size,sha256(p.read_bytes()).hexdigest()))
pd.DataFrame(evidence,columns=["path","bytes","sha256"]).to_csv(OUT/"Repeat_Identity.csv",index=False)
pd.DataFrame(checks,columns=["case","check","max_abs","tolerance"]).to_csv(OUT/"Checks.csv",index=False)
print(annuals.query("year==2055")[["case","real_gdp","gdp_nominal","HH_consumption","I_firm","gg_pb","fiscal_shortfall",
    "nfc_wage_new_unpaid","government_new_unpaid","AP_GOV","offer","fin_actual","hh_actual","unabsorbed"]].to_string(index=False))
print(len(checks),"numerical checks;",len(evidence),"repeated CSV")
