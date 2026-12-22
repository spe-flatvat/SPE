"""Verify current-rule replay, decompose loan servicing, build a single-file comparison."""
from ast import literal_eval
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

import numpy as np
import pandas as pd

fixed, runs, previous, out = (Path(v) for v in sys.argv[1:5])
out.mkdir(exist_ok=True,parents=True)
def read(path):
    return pd.read_csv(path,float_precision="round_trip",low_memory=False)

annual=read(fixed/"Annual.csv")
assert len(annual)==2850 and annual.series.nunique()==95
checks=[]
replays=[]
debt_rows=[]
all_policies=[]
cohort_rows=[]
histories=[]
solver=[]
candidates=[]
claim_rows=[]
def check(label, name, residual, tol=1e-8):
    x=np.abs(np.asarray(residual,dtype=float))
    checks.append(dict(case=label,check=name,n=x.size,maximum=x.max() if x.size else None,
                       tolerance=tol,passed=bool(x.size and np.isfinite(x).all() and x.max()<=tol)))

def cohort_decompose(folder, label):
    a=read(folder/"Credit_Cohorts.csv")
    a=a[a.borrower.eq("NFC")].sort_values(["origin","year"]).copy()
    g=a.groupby("origin")
    a["prior_overdue"]=g.overdue.shift().fillna(0.)
    a["current_instalment"]=g.scheduled_to_date.diff().fillna(a.scheduled_to_date)
    a["paid"]=g.paid_to_date.diff().fillna(a.paid_to_date)
    a["at_final_instalment"]=a.year.eq(a.maturity_year)
    a["final_instalment"]=a.current_instalment.where(a.at_final_instalment,0.)
    a["old_arrears_paid"]=np.minimum(a.prior_overdue,a.paid)
    a["current_instalment_paid"]=a.paid-a.old_arrears_paid
    a["counterparty"]="FIN"
    cohort_rows.append(a.assign(series=label))
    return a.groupby("year")[["prior_overdue","current_instalment","final_instalment",
            "old_arrears_paid","current_instalment_paid","overdue","paid"]].sum()

for tag in ("SQ","F","N3","N3_BOTH"):
    label=f"CAP_ON1_{tag}_ANCHOR"
    folder=runs/f"DEBT_{tag}"
    old=previous/label
    a=read(folder/"Kernel_ON_Annual.csv").set_index("year")
    check(label,"GDP anchor",a.loc[2026,["real_gdp","gdp_nominal"]].to_numpy(float)-[580,600],0)
    assert a.index.tolist()==list(range(2026,2056))
    extras={"Debt_Solver_2041.csv"}
    files=({p.name for p in folder.glob("*.csv")}|{p.name for p in old.glob("*.csv")})-extras
    for name in sorted(files):
        digests=[sha256((where/name).read_bytes()).hexdigest() if (where/name).is_file() else None for where in (folder,old)]
        replays.append(dict(series=label,path=name,sha256=digests[0],reference=digests[1],
                            exact=digests[0] is not None and digests[0]==digests[1]))
    c=read(folder/"Credit_Annual.csv").set_index("year").loc[2027:]
    scope=read(folder/"Native_Government_Scopes.csv")
    fiscal=scope.groupby("year")[["debt_open","debt_close","net_issuance","net_redemption",
        "funding_uncovered","interest_paid","interest_received"]].sum(min_count=3)
    b=read(folder/"Balance_Sheets.csv")
    counterparts=b.groupby(["year","instrument"])[["close_asset","close_liability"]].sum()
    for instrument in ("DEP","LOAN","BOND","FUND"):
        bal=counterparts.xs(instrument,level="instrument")
        check(label,"counterpart "+instrument,bal.close_asset-bal.close_liability)
    nfc=b[(b.sector=="NFC") & (b.instrument=="DEP")].set_index("year")
    loan=b[(b.sector=="NFC") & (b.instrument=="LOAN")].set_index("year")
    fin=b[b.sector.eq("FIN") & b.instrument.eq("LOAN")].set_index("year")
    book=read(folder/"Claim_Roll.csv")
    loans=book[book.debtor.eq("NFC") & book.holder.eq("FIN") & book.item.isin(["legacy_loan_principal","loan_principal"])]
    claim_rows.append(loans.assign(series=label))
    legacy=loans[loans.item.eq("legacy_loan_principal")].groupby("year").repaid.sum().reindex(c.index,fill_value=0.)
    incremental=loans[loans.item.eq("loan_principal")].groupby("year")[["open","accrued","acquired","transferred","repaid","extinguished","close"]].sum().reindex(c.index,fill_value=0.)
    f=read(folder/"Financial_Movements.csv")
    m=f[f.sector.eq("NFC")].set_index("year")
    co=cohort_decompose(folder,label).reindex(c.index,fill_value=0.)
    r=read(folder/"Financial_Reproduction.csv").set_index("year")
    k=read(folder/"Underwriting_Accepted.csv").set_index("year")
    cand=read(folder/"Underwriting_Candidates.csv")
    candidates.append(cand.assign(series=label))
    iterations=read(folder/"Iterations.csv")
    histories.append(iterations.query("2038<=year<=2045").assign(series=label))
    last=iterations.groupby("year").tail(1).set_index("year")
    assert last.index.tolist()==list(range(2027,2056))
    t=read(folder/"Debt_Solver_2041.csv")
    assert t.committed.sum()==1 and bool(t.committed.iloc[-1])
    solver.append(t.assign(case="EXISTING",series=label))
    check(label,"fixed point",last.residual_vector.map(lambda v:max(map(abs,literal_eval(v)))))
    check(label,"GDP/price",last.price_identity_residual,1e-12)
    check(label,"debt carry",loan.close_liability.iloc[:-1].to_numpy()-loan.open_liability.iloc[1:].to_numpy())
    check(label,"FIN counterpart on incremental claims",incremental.repaid-c.principal_nfc)
    check(label,"loan event paid once",m.loan_repay.reindex(c.index)-c.principal_nfc-legacy)
    check(label,"loan roll forward",incremental.open+incremental.accrued+incremental.acquired+incremental.transferred-incremental.repaid-incremental.extinguished-incremental.close)
    check(label,"cohort paid",co.paid-c.principal_nfc)
    check(label,"cohort current due",co.current_instalment-c.scheduled_nfc)
    check(label,"cohort opening arrears",co.prior_overdue-c.opening_due_nfc)
    check(label,"arrears roll",c.opening_due_nfc+c.scheduled_nfc-c.principal_nfc-c.arrears_nfc_close)
    check(label,"opening debt equality",loan.open_liability.reindex(c.index)-c.loans_open_nfc)
    check(label,"closing debt equality",loan.close_liability.reindex(c.index)-c.loans_nfc_close)
    check(label,"repayment control",a.D_principal.reindex(c.index)-c.principal_nfc)
    check(label,"no matching credit roundtrip",a.credit_draw_nfc.reindex(c.index)-c.executed_nfc)
    check(label,"bank deposit roll",r.deposit_roll_residual)
    check(label,"bank reserve roll",r.reserve_roll_residual)
    check(label,"government loan stock",fiscal.debt_close-fiscal.debt_open-fiscal.net_issuance+fiscal.net_redemption)
    check(label,"BOJ constraints",read(folder/"BOJ_Annual.csv")[["new_reserves","automatic_underwriting"]].values,0.)
    check(label,"NFC prepayment cash budget",a.D_nfc_investment_budget.reindex(c.index)
          -a.D_nfc_cash_before_credit.reindex(c.index)-a.D_legacy_credit_room.reindex(c.index)-c.approved_nfc,2e-8)

    o=pd.DataFrame(index=c.index)
    for col,values in {
        "nfc_deposit_open":nfc.open_asset,"nfc_deposit_close":nfc.close_asset,"nfc_loan_open":loan.open_liability,
        "nfc_loan_close":loan.close_liability,"legacy_principal_paid":legacy,
        "inc_principal_open":incremental.open,"inc_principal_close":incremental.close,
        "inc_due_current":c.scheduled_nfc,"inc_due_old":c.opening_due_nfc,
        "inc_due_final_instalments":co.final_instalment,"inc_old_paid":co.old_arrears_paid,
        "inc_current_paid":co.current_instalment_paid,"inc_principal_paid":c.principal_nfc,
        "inc_unpaid_close":c.arrears_nfc_close,"inc_funds_r2":c.repayment_funds_nfc,
        "operating_cash_raw":a.D_nfc_operating_cash_raw,"investment_deposit_draw":a.D_nfc_deposit_draw,
        "cash_before_credit":a.D_nfc_cash_before_credit,"legacy_credit_room":a.D_legacy_credit_room,
        "firm_investment_budget":a.D_nfc_investment_budget,"credit_request":c.demand_nfc,
        "credit_approval":c.approved_nfc,"credit_draw":c.executed_nfc,
        "bank_reserves_open_proxy":c.reserves_open_proxy,"bank_reserves_screen_proxy":c.proxy_at_screen,
        "bank_deposits_open":c.deposits_open,"bank_deposits_screen":c.deposits_at_screen,
        "bank_encumbrance":c.proxy_encumbered,"bank_free_liquidity_signed":c.signed_liquidity_at_screen,
        "bank_credit_cap_liquidity":c.cap_liquidity,"bank_credit_cap_capital":c.cap_capital,
        "bank_credit_cap_borrower":c.cap_borrower_nfc,"nfc_hh_private_provision":c.loss_private_provision,
        "bank_provision_change":c.provision,"market_bond_settled":k.settled,"market_bond_offer":k.offer,
        "repayment_funds_minus_opening_deposits":c.repayment_funds_nfc-nfc.open_asset,
        "funding_uncovered":fiscal.funding_uncovered,
    }.items():
        o[col]=values
    o["inc_due_total"]=o.inc_due_current+o.inc_due_old
    o["inc_refinance_identified"]=np.nan
    o["loan_debtor"]="NFC"
    o["loan_holder"]="FIN"
    o["case_status"]="NATIVE_EXISTING_RULES"
    debt_rows.append(o.reset_index().assign(series=label))
    selected=["real_gdp","gdp_nominal","desired_real","capacity","capital_open","capital_close","formation_real",
               "I_firm","capital_firm_replacement_real","capital_firm_expansion_real","HH_disposable",
               "cash_delivery_household_consumption","nominal_tax","gg_pb","gg_debt"]
    core=a[selected].copy()
    core["hh_disposable_real_2026"]=a.HH_disposable/a.defl*(600/580)
    core["hh_cash_consumption_real_2026"]=a.cash_delivery_household_consumption/a.defl*(600/580)
    core["gdp_constraint"]=np.where(a.desired_real.notna(),np.where(a.desired_real>=a.capacity,"CAPACITY","DEMAND"),None)
    all_policies.append(core.join(o).reset_index().assign(series=label))

reference=read(runs/"DEBT_N3_BOTH"/"Kernel_ON_Annual.csv").set_index("year")
sensitivity=[]
retained=[]
for mode in ("LOW_SEED","LOW_DAMPING"):
    folder=runs/f"DEBT_{mode}"
    trial=read(folder/"Debt_Solver_2041.csv")
    solver.append(trial.assign(case=mode,series="CAP_ON1_N3_BOTH_ANCHOR"))
    output=folder/"Kernel_ON_Annual.csv"
    if output.is_file():
        a=read(output).set_index("year")
    else:
        a=pd.DataFrame()
    status="COMPLETE" if len(a)==30 else "NONCONVERGED_OR_PARTIAL"
    fields=["real_gdp","gdp_nominal","desired_real","capacity","I_firm","D_principal","gg_pb","gg_debt","capital_close"]
    if not a.empty:
        pd.testing.assert_frame_equal(a.loc[:2040],reference.loc[:2040],check_exact=True)
        credit_test=read(folder/"Credit_Annual.csv").set_index("year").loc[2027:]
        rolled=read(folder/"Financial_Reproduction.csv")
        check(mode,"deposit roll",rolled.deposit_roll_residual)
        check(mode,"reserve roll",rolled.reserve_roll_residual)
        check(mode,"arrears roll",credit_test.opening_due_nfc+credit_test.scheduled_nfc-credit_test.principal_nfc-credit_test.arrears_nfc_close)
        check(mode,"equity roll",credit_test.equity_open+credit_test.retention_for_equity-credit_test.provision-credit_test.equity_close)
        balances=read(folder/"Balance_Sheets.csv").groupby(["year","instrument"])[["close_asset","close_liability"]].sum()
        for inst in ("DEP","LOAN","BOND","FUND"):
            counterpart=balances.xs(inst,level="instrument")
            check(mode,"counterpart "+inst,counterpart.close_asset-counterpart.close_liability)
        check(mode,"year convergence",read(folder/"Iterations.csv").groupby("year").tail(1).residual_vector.map(lambda v:max(map(abs,literal_eval(v)))))
        check(mode,"BOJ constraints",read(folder/"BOJ_Annual.csv")[["new_reserves","automatic_underwriting"]].values,0.)
        delta=a[fields]-reference[fields]
        active=max(delta.abs().max().dropna())
        if status=="COMPLETE" and active>1e-6:
            original=annual[annual.series.eq("CAP_ON1_N3_BOTH_ANCHOR")]
            frame=a[[k for k in original if k in a]].reset_index()
            frame=frame.assign(series=f"DEBT_{mode}_N3_BOTH",comparator="CAP_ON1_N3_BOTH_ANCHOR",origin="SOLVER_SENSITIVITY")
            frame["hh_disposable_real_2026"]=a.HH_disposable.to_numpy()/a.defl.to_numpy()*(600/580)
            frame["hh_cash_consumption_real_2026"]=a.cash_delivery_household_consumption.to_numpy()/a.defl.to_numpy()*(600/580)
            frame["gdp_constraint"]=np.where(a.desired_real.notna(),np.where(a.desired_real>=a.capacity,"CAPACITY","DEMAND"),None)
            frame["demand_excess_real"]=(a.desired_real-a.capacity).clip(lower=0).to_numpy()
            frame["capacity_slack_real"]=(a.capacity-a.desired_real).clip(lower=0).to_numpy()
            credit=read(folder/"Credit_Annual.csv").set_index("year")
            for target, source in {"inc_due_current":"scheduled_nfc","inc_due_old":"opening_due_nfc",
                "inc_principal_paid":"principal_nfc","inc_unpaid_close":"arrears_nfc_close","inc_funds_r2":"repayment_funds_nfc",
                "credit_request":"demand_nfc","credit_approval":"approved_nfc","credit_draw":"executed_nfc",
                "bank_credit_cap_liquidity":"cap_liquidity","bank_free_liquidity_signed":"signed_liquidity_at_screen",
                "bank_reserves_screen_proxy":"proxy_at_screen","bank_deposits_screen":"deposits_at_screen",
                "bank_provision_change":"provision"}.items():
                frame[f"debt_{target}"]=frame.year.map(credit[source])
            frame["debt_operating_cash_raw"]=a.D_nfc_operating_cash_raw.to_numpy()
            frame["debt_cash_before_credit"]=a.D_nfc_cash_before_credit.to_numpy()
            frame["debt_firm_investment_budget"]=a.D_nfc_investment_budget.to_numpy()
            budget=read(folder/"Native_Government_Scopes.csv").groupby("year").funding_uncovered.sum(min_count=3)
            frame["fiscal_uncovered_need"]=frame.year.map(budget)
            placed=read(folder/"Underwriting_Accepted.csv").set_index("year")
            frame["debt_market_bond_settled"]=frame.year.map(placed.settled)
            frame["debt_market_bond_offer"]=frame.year.map(placed.offer)
            retained.append(frame)
        sensitivity.append(delta.reset_index().assign(case=mode,status=status,max_abs_any_year=active,
                         finished_2041=bool(trial.committed.iloc[-1]),iterations_2041=len(trial)))
    else:
        sensitivity.append(pd.DataFrame([dict(year=2041,case=mode,status=status,
                         finished_2041=bool(trial.committed.iloc[-1]),iterations_2041=len(trial))]))

repeat=runs/"DEBT_LOW_SEED_REPEAT"
anchor=runs/"DEBT_LOW_SEED"
if (repeat/"Kernel_ON_Annual.csv").is_file():
    for name in sorted({p.name for d in (repeat,anchor) for p in d.glob("*.csv")}):
        hashes=[sha256((d/name).read_bytes()).hexdigest() if (d/name).is_file() else None for d in (repeat,anchor)]
        replays.append(dict(series="LOW_SEED_REPEAT",path=name,sha256=hashes[0],reference=hashes[1],
                            exact=hashes[0] is not None and hashes[0]==hashes[1]))

debt=pd.concat(debt_rows,ignore_index=True)
pd.concat(all_policies,ignore_index=True).to_csv(out/"Native_Annual.csv",index=False)
debt.to_csv(out/"Debt_Annual.csv",index=False)
debt.query("2038<=year<=2045").to_csv(out/"Debt_Key_Window.csv",index=False)
pd.concat(cohort_rows).to_csv(out/"Cohort_Annual.csv",index=False)
pd.concat(claim_rows).to_csv(out/"NFC_FIN_Claims.csv",index=False)
pd.concat(candidates).query("2038<=year<=2045").to_csv(out/"Credit_Priority.csv",index=False)
pd.concat(histories).to_csv(out/"Iterations_Key_Window.csv",index=False)
pd.concat(solver).to_csv(out/"Solver_2041.csv",index=False)
pd.concat(sensitivity).to_csv(out/"Solver_Comparison.csv",index=False)
verify=pd.DataFrame(checks)
verify.to_csv(out/"Checks.csv",index=False)
replay=pd.DataFrame(replays)
replay.to_csv(out/"Replay_Identity.csv",index=False)

fields=["real_gdp","gdp_nominal","desired_real","capacity","I_firm","capital_close","HH_disposable",
        "cash_delivery_household_consumption","hh_disposable_real_2026","hh_cash_consumption_real_2026",
        "nominal_tax","gg_pb","gg_debt","fiscal_uncovered_need"]
look=annual.set_index(["series","year"])
policy=[]
for tag in ("SQ","F","N3","N3_BOTH"):
    for scope in ("BI_R0","CAP_ON1","CAP_ON2"):
        name=f"{scope}_{tag}_ANCHOR"
        q=look.loc[name,fields]
        same=look.loc[f"{scope}_SQ_ANCHOR",fields]
        off=look.loc[f"BI_R0_{tag}_ANCHOR",fields]
        policy.append(q.join((q-same).add_prefix("sq_delta_")).join((q-off).add_prefix("r0_delta_")).reset_index().assign(series=name))
pd.concat(policy).to_csv(out/"Policy_Comparison.csv",index=False)

base=pd.concat([annual,*retained],ignore_index=True)
cols=debt.select_dtypes(include="number").columns.drop("year")
extra=debt[["series","year",*cols]].rename(columns={c:f"debt_{c}" for c in cols})
merged=base.merge(extra,on=["series","year"],how="left",validate="one_to_one",suffixes=("_sensitivity",""))
for key in [v for v in merged if v.endswith("_sensitivity")]:
    target=key.removesuffix("_sensitivity")
    merged[target]=merged[target].combine_first(merged.pop(key))
merged.to_csv(out/"Annual.csv",index=False)
back=read(out/"Annual.csv")
pd.testing.assert_frame_equal(back.iloc[:len(annual)][annual.columns],annual,check_dtype=False,check_exact=True)
html=(fixed/"Comparison_Standalone.html").read_text()
encoded=re.search(r"const data=(.*?)\.map\(row=>Object\.fromEntries\((\[.*?\])\.map",html)
original_data, old_fields=map(json.loads,encoded.groups())
names={f"debt_{k}":v for k,v in {
 "nfc_deposit_open":"NFC期首預金","nfc_deposit_close":"NFC期末預金","nfc_loan_open":"NFC期首貸出債務",
 "nfc_loan_close":"NFC期末貸出債務","legacy_principal_paid":"既存貸出元本返済",
 "inc_due_current":"増分コホート当年割賦","inc_due_old":"過年度延滞繰越",
 "inc_due_final_instalments":"最終年割賦（当年割賦の内数）","inc_old_paid":"過年度延滞の支払",
 "inc_current_paid":"当年割賦の支払","inc_principal_paid":"増分貸出元本実返済",
 "inc_unpaid_close":"増分貸出期末延滞","inc_funds_r2":"返済上限・R2再構成資金",
 "operating_cash_raw":"NFC営業現金","cash_before_credit":"返済後・信用前資金",
 "firm_investment_budget":"企業投資予算","credit_request":"企業信用要求","credit_approval":"企業信用承認",
 "credit_draw":"企業信用実行","bank_free_liquidity_signed":"銀行自由流動性・符号付き",
 "bank_credit_cap_liquidity":"企業信用の流動性上限","bank_provision_change":"銀行引当変化",
 "bank_reserves_screen_proxy":"審査時準備代理","bank_deposits_screen":"審査時預金",
 "market_bond_settled":"国債市場引受実現","inc_refinance_identified":"契約借換・未同定"}.items()}
for j,key in enumerate(old_fields):
    if key not in back:
        back[key]=np.nan
    if key.startswith(("OFF_delta_", "SAME_SCOPE_SQ_delta_")):
        back.loc[:len(original_data)-1,key]=np.asarray([row[j] for row in original_data],dtype=float)
back.to_csv(out/"Annual.csv",index=False)
back=read(out/"Annual.csv")
pd.testing.assert_frame_equal(back.iloc[:len(annual)][annual.columns],annual,check_dtype=False,check_exact=True)
fields=list(dict.fromkeys([*old_fields,*names]))
payload=[[None if pd.isna(v) else v for v in row] for row in back[fields].itertuples(index=False,name=None)]
serial=json.dumps(payload,ensure_ascii=False,allow_nan=False,separators=(",",":")).replace("<",r"\u003c")
assert json.loads(serial)==payload
combined=back[fields]
pd.testing.assert_frame_equal(pd.DataFrame(json.loads(serial),columns=fields),combined,check_dtype=False,check_exact=True)
html,n=re.subn(r"const data=.*?;\n",lambda _:f"const data={serial}.map(row=>Object.fromEntries({json.dumps(fields)}.map((key,i)=>[key,row[i]])));\n",html,count=1)
assert n==1
html=re.sub(r"<header>.*?</header>",f"<header><h1>SPE 企業債務償還・延滞と投資</h1><p>{back.series.nunique()}系列・{len(back):,}年次。債務追跡の追加列は現行規則を再実行したON-1の4系列。家計実質値はGDPデフレータ代理。金額は兆円。</p></header>",html,count=1,flags=re.S)
html=html.replace("const names={","const names="+json.dumps(names,ensure_ascii=False)[:-1]+",")
(out/"Comparison_Standalone.html").write_text(html)

assert replay.exact.all(),replay[~replay.exact].to_string(index=False)
assert verify.passed.all(),verify[~verify.passed].to_string(index=False)
print(f"{back.series.nunique()} series {len(back)} years {len(replay)} byte identities {len(verify)} checks")
