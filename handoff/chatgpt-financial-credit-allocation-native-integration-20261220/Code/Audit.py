"""Write annual, transaction, stock and cash evidence for C0–C4."""
from pathlib import Path
from hashlib import sha256
import shutil

import pandas as pd

OUT = Path("delivery/Results")
RUN = Path("runs")
FIXED = Path("source/handoff/chatgpt-financial-asset-liquidity-native-integration-20261220/Results/L3")
TOL = 1e-8
PRICE = 1e-12
YEARS = list(range(2026,2056))
checks = []


def rd(folder, name):
    return pd.read_csv(folder/(name+".csv"))


def near(case, label, values, tol=TOL):
    v = pd.Series(values).dropna().abs().max()
    assert v <= tol, (case,label,v,tol)
    checks.append((case,label,v,tol))


def sum_when(frame,predicate,field):
    return frame[predicate].groupby("year")[field].sum().reindex(YEARS,fill_value=0.)


panels, choices, caps, history = [], [], [], []
for mode in ("OFF","C1","C2","C3","C4"):
    d = RUN/mode
    k = rd(d,"Kernel_ON_Annual").set_index("year")
    assert list(k.index)==YEARS, (mode,list(k.index))
    l = rd(d,"ledger")
    a = rd(d,"unpaid_lines")
    b = rd(d,"Bond_Sales").set_index("year")
    e = rd(d,"External_Annual").set_index("year")
    cc = rd(d,"Credit_Annual").set_index("year")
    cash = rd(d,"Cash_Annual").set_index("year")
    fin = rd(d,"Kernel_ON_Fiscal").set_index(["year","scope"])
    movement = rd(d,"Financial_Movements")
    near(mode,"2026 real and nominal anchor",[k.real_gdp[2026]-580.,k.gdp_nominal[2026]-600.])
    near(mode,"no BOP financing",cash.bop_ca_financed)
    near(mode,"no foreign cash creation",e.external_cash_created)
    near(mode,"external bank claim roll",e.bank_open+e.bank_acquired-e.bank_recovered-e.bank_close)
    near(mode,"external liability holder shift",e.pure_foreign_liability_shift)
    near(mode,"capital carry",k.capital_open.values[1:]-k.capital_close.values[:-1])
    near(mode,"capital identity",k.capital_close-k.capital_open+k.depreciation_real-k.formation_real)
    near(mode,"sale changes only holder",b.hh_bond_change+b.fin_bond_change)
    near(mode,"bond sale cash counterpart",b.hh_deposit_change-b.fin_deposit_liability_change)
    near(mode,"sale adds no reserve",b.reserve_change)
    near(mode,"contract increments carry",cc.incremental_loans_close-cc.incremental_loans_close.shift(fill_value=0.).fillna(0.)
         -cc.executed_total+cc.principal_repaid)
    near(mode,"no incremental net interest charge",cc.net_interest_new)
    near(mode,"wage settled plus unpaid",sum_when(l,l.item.eq("wage"),"accrued")
         -sum_when(l,l.item.eq("wage"),"paid")-sum_when(a,a.item.eq("wage"),"unpaid"))
    assert (cc.approved_total + TOL >= cc.executed_total).dropna().loc[2027:].all()
    assert (b.sold <= b.hh_purchase_willing + TOL).all()
    assert (b.sold <= b.fin_bonds_before + TOL).all()
    if mode!="C4":
        assert (b.sold <= .02*cc.bonds_open.reindex(b.index)+TOL).all()
    it = rd(d,"Iterations").groupby("year").tail(1)
    assert it.year.tolist()==YEARS[1:]
    for col in it:
        if col.endswith("residual") or col=="cash_fiscal_delta":
            near(mode,col,it[col],PRICE if col=="price_identity_residual" else TOL)
    history.append(it.assign(case=mode))
    if mode=="OFF":
        for name,var in (("Annual_State",k),("Credit_Annual",cc),("External_Annual",e),("Bond_Sales",b)):
            fixed=rd(FIXED,name).set_index("year")
            for col in fixed.select_dtypes(include="number"):
                if col in var and not fixed[col].isna().all():
                    near(mode,"fixed L3 "+name+" "+col,var[col]-fixed[col])
    else:
        selector = rd(d,"Credit_Choice")
        capacity = rd(d,"Capacity_Choice").set_index("year")
        assert sorted(capacity.index)==YEARS[1:]
        optional=selector[selector.id.ne("GOV")].groupby("year")[["liq_used","cap_used"]].sum()
        near(mode,"single liquidity pool",capacity.liquidity_before-capacity.liquidity_after-optional.liq_used)
        near(mode,"single capital pool",capacity.capital_before-capacity.capital_after-optional.cap_used)
        q = selector.query("id=='ROW'").set_index("year")
        near(mode,"external authorized to executed",e.bank_acquired-q.approved)
        near(mode,"existing GOV bond residual purchase",capacity.gov_residual_purchase-
             fin.xs("CENTRAL",level="scope").net_issuance.clip(lower=0.))
        choices.append(selector.assign(case=mode))
        caps.append(capacity.reset_index().assign(case=mode))
    k["nfc_wage_accrued"]=sum_when(l,l.item.eq("wage") & l.payer.eq("NFC"),"accrued")
    k["nfc_wage_paid"]=sum_when(l,l.item.eq("wage") & l.payer.eq("NFC"),"paid")
    k["nfc_wage_new_unpaid"]=sum_when(a,a.item.eq("wage") & a.payer.eq("NFC"),"unpaid")
    k["nfc_row_export_new_unpaid"]=sum_when(a,a.item.eq("exports") & a.payer.eq("ROW") & a.payee.eq("NFC"),"unpaid")
    k["hh_coupon_paid"]=sum_when(l,l.payee.eq("HH") & l.item.eq("gg_interest_direct_holder"),"paid")
    k["hh_deposit_interest_paid"]=sum_when(l,l.payee.eq("HH") & l.item.eq("direct_deposit_interest"),"paid")
    k["fin_existing_loan_interest_paid"]=sum_when(l,l.payee.eq("FIN") & l.item.eq("direct_loan_interest"),"paid")
    stock = rd(d,"Balance_Sheets")
    k["hh_securities"]=stock.query("sector=='HH' and instrument=='BOND'").set_index("year").close_asset
    k["fin_cashturn"]=cc.cash_net_before_reserve_memo
    k["fin_retention"]=rd(d,"enterprise_profit").query("sector=='FIN'").set_index("year").retention_accrual
    k["fiscal_shortfall"]=fin.xs("GENERAL_GOVERNMENT",level="scope").uncovered_need
    k["gg_pb"]=k.gg_pb.fillna(fin.xs("GENERAL_GOVERNMENT",level="scope").pb)
    k["government_net_issuance"]=fin.xs("CENTRAL",level="scope").net_issuance
    k["next_capacity"]=k.capacity.shift(-1)
    k["total_arrears"]=cash.payables_close
    k["bank_purchase"]=e.bank_acquired
    k["bank_recovery"]=e.bank_recovered
    k["external_retained_at_nfc"]=e.nfc_eligible_retained
    k["sold"]=b.sold
    k["coupon_reassigned"]=b.coupon_transferred
    k["new_credit_nfc"]=cc.executed_nfc
    k["new_credit_hh"]=cc.executed_hh
    k["principal_repaid"]=cc.principal_repaid
    k["credit_approved"]=cc.approved_total
    cols="""real_gdp gdp_nominal HH_consumption I_firm capital_close capacity next_capacity
            gg_pb fiscal_shortfall total_arrears DEP_HH DEP_NFC hh_securities nfc_wage_accrued nfc_wage_paid
            nfc_wage_new_unpaid nfc_row_export_new_unpaid hh_coupon_paid hh_deposit_interest_paid
            fin_existing_loan_interest_paid fin_cashturn fin_retention bank_purchase bank_recovery external_retained_at_nfc
            new_credit_nfc new_credit_hh credit_approved principal_repaid sold coupon_reassigned government_net_issuance
         """.split()
    panels.append(k[cols].reset_index().assign(case=mode))
    if mode!="OFF":
        # Keep the settled line-by-line data and full balance sheets for each
        # integrated case, plus the detailed flows in compact native tables.
        dest = OUT/mode
        dest.mkdir(exist_ok=True)
        for name in ("ledger","Balance_Sheets","Cash_Annual","Credit_Annual","External_Annual","Bond_Sales",
                     "Credit_Cohorts","External_Acquisitions","External_Entries","External_Books","repayments",
                     "noncash","Financial_Movements","accounting_journal","unpaid_lines"):
            f = d/(name+".csv")
            if f.stat().st_size>1:
                shutil.copyfile(f,dest/f.name)
        supply=rd(FIXED,"Supply_Allocation").columns
        k.reset_index()[supply].to_csv(dest/"Supply_Allocation.csv",index=False)
annual = pd.concat(panels,ignore_index=True)
annual.to_csv(OUT/"Annual_Comparison.csv",index=False)
pd.concat(choices).to_csv(OUT/"Allocation_Decisions.csv",index=False)
pd.concat(caps).to_csv(OUT/"Capacity_and_Government.csv",index=False)
pd.concat(history).to_csv(OUT/"Convergence.csv",index=False)
totals = """new_credit_nfc new_credit_hh credit_approved principal_repaid bank_purchase bank_recovery sold
            nfc_wage_new_unpaid nfc_row_export_new_unpaid HH_consumption I_firm fiscal_shortfall""".split()
annual.groupby("case")[totals].sum().to_csv(OUT/"Cumulative.csv")
evidence = []
for p in sorted((RUN/"C2").glob("*.csv")):
    replica = RUN/"REPEAT"/p.name
    assert p.read_bytes()==replica.read_bytes(),p
    evidence.append((p.name,p.stat().st_size,sha256(p.read_bytes()).hexdigest()))
pd.DataFrame(evidence,columns=["path","bytes","sha256"]).to_csv(OUT/"Repeat_Identity.csv",index=False)
pd.DataFrame(checks,columns=["case","check","maximum","tolerance"]).to_csv(OUT/"Checks.csv",index=False)
print(annual.query("year==2055")[["case","real_gdp","gdp_nominal","HH_consumption","I_firm","capacity","gg_pb",
                                   "nfc_wage_new_unpaid","DEP_NFC","total_arrears"]].to_string(index=False))
print(f"{len(checks)} numeric checks; {len(evidence)} CSV byte matches")
