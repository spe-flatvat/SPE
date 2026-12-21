"""Collect accepted years, check native ledgers, and refresh the fixed standalone UI."""
from pathlib import Path
import ast
import hashlib
import json
import re
import sys

import pandas as pd

runs, fixed, out, baseline = map(Path,sys.argv[1:])
out.mkdir(exist_ok=True)
refs = dict(SQ_PERSONAL="SQ_COMMON",F_PERSONAL="F_COMMON",N3_PERSONAL="N3_COMMON",
            N3_LABOR="N3_PERSONAL",N3_FIN="N3_PERSONAL",N3_BOTH="N3_PERSONAL",
            N3_HALF="N3_PERSONAL",N3_COEXIST="N3_PERSONAL")
cols = ("real_gdp gdp_nominal capacity HH_cash_resource HH_disposable "
        "cash_delivery_household_consumption formation_real I_firm entrepreneurial_profit "
        "nominal_tax income_tax_accrued income_tax_cash income_tax_unpaid income_tax_old_cash "
        "corporate_tax_accrued corporate_tax_cash consumption_tax_accrued gg_pb gg_debt "
        "uncovered_need reserves_close confirmed_reserves rate_standard rate_food "
        "capital_close D_nfc_investment_budget D_nfc_operating_cash_raw F_room cash_delivery_formation_real "
        "corporate_tax_unpaid corporate_tax_old_cash tax_close retention_accrual standard_balance "
        "accelerated_balance surcharge hyper_tax_change carry_out eligible_proxy identified_vat cash "
        "unpaid reserve_proxy_minus_boj").split()
checks, annual, sources, taxes, cash, convergence, statuses, decisions, holdings = ([] for _ in range(9))

def source(case):
    retry=runs/(case+"_retry")
    return retry if retry.exists() else runs/case

def test(case,metric,error,tolerance):
    checks.append(dict(series=case,check=metric,max_abs=error,tolerance=tolerance,
                       passed=bool(pd.notna(error) and error<=tolerance)))

for case,ref in refs.items():
    root=source(case)
    if not (root/"Kernel_ON_Annual.csv").exists():
        statuses.append(dict(series=case,last=None,status="NO_COMMITTED_ANNUAL"))
        continue
    def read(name):
        return pd.read_csv(root/(name+".csv"))
    a=read("Kernel_ON_Annual").set_index("year")
    assert list(a.index)==list(range(2026,int(a.index.max())+1))
    statuses.append(dict(series=case,last=a.index.max(),status="COMPLETE" if len(a)==30 else "PARTIAL"))
    tax=read("Personal_Tax").set_index("year")
    income=read("Personal_Income").set_index("year")
    ledger=read("Tax_Sources")
    actual=ledger[ledger.source.eq("income_tax")].groupby("year")[["accrued","cash","unpaid","old_cash"]].sum()
    test(case,"personal source equals native tax ledger",(tax[actual.columns]-actual).abs().max().max(),1e-8)
    test(case,"personal accrued cash / unpaid",(tax.accrued-tax.cash-tax.unpaid).abs().max(),1e-8)
    tax["arrears_close"]=(tax.unpaid-tax.old_cash).cumsum()
    stock=read("Claim_Roll")
    hh=stock[(stock.debtor=="HH")&(stock.holder=="GOV")&(stock.item=="income_tax")].groupby("year").close.sum()
    test(case,"personal arrears against claim stock",
         (tax.arrears_close-hh.reindex(tax.index,fill_value=0.)).abs().max(),1e-8)
    test(case,"personal fixed-point accrual",(tax.accrued-tax.target).iloc[1:].abs().max(),1e-8)
    f=read("Kernel_ON_Fiscal")
    gg=f[f.scope.eq("GENERAL_GOVERNMENT")].set_index("year")
    test(case,"consolidated PB",(gg.primary_revenue-gg.primary_expenditure-gg.pb).abs().max(),1e-8)
    test(case,"fixed anchor",max(abs(a.at[2026,"real_gdp"]-580),abs(a.at[2026,"gdp_nominal"]-600)),0.)
    test(case,"capacity ceiling",(a.real_gdp-a.capacity).clip(lower=0).max(),1e-8)
    c=read("Cash_Annual").set_index("year")
    j=read("accounting_journal").query('year > 2026 and sector != "SS"').copy()
    j["current_deposit_change"]=[c.at[y,"dep_"+s]-c.at[y-1,"dep_"+s] for y,s in zip(j.year,j.sector)]
    j["residual"]=j.current_deposit_change-j.cash_net-j.repayment_net-j.financing_net
    test(case,"cash deposit conservation",j.residual.abs().max(),1e-6)
    inv=read("Trade_Invoices")
    test(case,"fulfilment conservation",(inv.order-inv.cash-inv.credit-inv.undelivered).abs().max(),1e-8)
    test(case,"bilateral claim roll",stock.residual.abs().max(),1e-8)
    e=read("Iterations").groupby("year").tail(1)
    e=e[e.year.isin(a.index)].copy()
    e["max_abs_vector"]=e.residual_vector.map(lambda x:max(map(abs,ast.literal_eval(x))))
    test(case,"accepted full residual vector",e.max_abs_vector.max(),1e-8)
    test(case,"accepted expenditure",e.expenditure_residual.abs().max(),1e-8)
    rp=read("Policy_Tax").set_index("year")
    if case.startswith("N3"):
        real_income=a.HH_cash_resource/a.defl
        two_year=(real_income.shift(1)/real_income.shift(3))**.5-1
        test(case,"N3 decision confirmed y-1/y-3",
             (rp.n3_prior_growth-two_year.reindex(rp.index)).dropna().abs().max(),1e-12)
    a["uncovered_need"]=gg.uncovered_need
    ecorp=read("enterprise_profit").groupby("year")[["entrepreneurial_profit","tax_close","retention_accrual"]].sum()
    a=a.join(ecorp)
    ckeys=["standard_balance","accelerated_balance","surcharge","hyper_tax_change","carry_out","eligible_proxy"]
    a=a.join(read("Corporate_Tax_Diagnostic").groupby("year")[ckeys].sum())
    a["reserves_close"]=read("Credit_Annual").set_index("year").reserves_close
    a["confirmed_reserves"]=read("BOJ_Annual").set_index("year").confirmed_reserves
    a["reserve_proxy_minus_boj"]=a.reserves_close-a.confirmed_reserves
    for label in ("rate_standard","rate_food","identified_vat","cash","unpaid"):
        a[label]=rp[label]
    for item,prefix in (("income_tax","income_tax"),("corporate_tax","corporate_tax"),("consumption_tax","consumption_tax")):
        z=ledger[ledger.source.eq(item)].groupby("year")[["accrued","cash","unpaid","old_cash"]].sum()
        a=a.join(z.add_prefix(prefix+"_"))
    def record(frame,target):
        target.append(frame.assign(series=case))
    record(a.reindex(columns=cols).assign(comparator=ref,origin="NATIVE_20261221").reset_index(),annual)
    # Separate unidentified full lines from observed or identified-subtotal zeroes.
    native_detail=read("ledger")
    income_claim=native_detail[(native_detail.payer=="HH")&(native_detail.payee=="GOV")&
                               (native_detail.item=="income_tax")]
    test(case,"one native HH to GOV current claim per year",
         (income_claim.groupby("year").size().reindex(a.index,fill_value=0)-1).abs().max(),0.)
    tax.loc[income.mixed_income.isna(),["base_BUSINESS","n3_BUSINESS"]]=float("nan")
    record(tax.reset_index(),taxes)
    hh_receipts=native_detail[native_detail.payee.eq("HH")]
    for key,labels in {
        "unidentified_property_receipt": ["property_income_received"],
        "combined_mixed_and_housing_cash": ["gross_os_hh_mixed_and_imputed_rent"],
    }.items():
        income[key]=hh_receipts[hh_receipts.item.isin(labels)].groupby("year").accrued.sum()
    record(income.reset_index(),sources)
    record(j,cash)
    record(e[["year","iteration","branch","max_abs_vector","expenditure_residual","cash_fiscal_delta","residual_vector"]],convergence)
    record(rp.reset_index(),decisions)
    record(stock[(stock.debtor=="HH")&(stock.holder=="GOV")&(stock.item=="income_tax")],holdings)

old=pd.read_csv(fixed/"Annual.csv")
assert len(old)==420 and old.series.nunique()==14
old=old.reindex(columns=["series","year","comparator",*cols]).assign(origin="FIXED_4960804")
data=pd.concat([old,*annual],ignore_index=True)
assert not data.duplicated(["series","year"]).any()
data.to_csv(out/"Annual.csv",index=False)
by=data.set_index(["series","year"])
diffs=[]
for case,ref in refs.items():
    if case in by.index.get_level_values(0):
        a=by.loc[case,cols]
        b=by.loc[ref,cols] if ref in by.index.get_level_values(0) else pd.DataFrame(columns=cols,dtype=float)
        d=a-b.reindex(a.index)
        diffs.append(d.assign(series=case,comparator=ref).reset_index())
for name,frames in dict(Personal_Income=sources,Personal_Tax=taxes,Cash_Reconciliation=cash,
                        Convergence=convergence,Policy_Decisions=decisions,
                        Personal_Arrears=holdings,Effects_Annual=diffs).items():
    if frames:
        pd.concat(frames,ignore_index=True).to_csv(out/(name+".csv"),index=False)
pd.DataFrame(statuses).to_csv(out/"Completion.csv",index=False)

for label,left,right in [("OFF",source("SQ_OFF"),baseline),("REPEAT",source("SQ_PERSONAL"),source("SQ_REPEAT"))]:
    l={p.name:p for p in left.glob("*.csv")}
    r={p.name:p for p in right.glob("*.csv")}
    results=[]
    for k in sorted(l.keys()|r.keys()):
        x=l[k].read_bytes() if k in l else None
        y=r[k].read_bytes() if k in r else None
        results.append(dict(file=k, left_sha256=hashlib.sha256(x).hexdigest() if x is not None else "",
                            right_sha256=hashlib.sha256(y).hexdigest() if y is not None else "", identical=x==y))
    pd.DataFrame(results,columns=["file","left_sha256","right_sha256","identical"]).to_csv(out/(label+"_Identity.csv"),index=False)
    print(label,sum(row["identical"] for row in results),"/",len(results))
pd.DataFrame(checks).to_csv(out/"Checks.csv",index=False)

html=(fixed/"Comparison_Standalone.html").read_text()
show=["series","year","comparator","origin",*cols]
payload=data[show].to_json(orient="records",double_precision=15,force_ascii=False)
html,n=re.subn(r'const data=.*?;\n',lambda _: "const data="+payload+";\n",html,count=1)
assert n==1
html,n=re.subn(r'<header>.*?</header>',"""<header><h1>SPE 限定政策比較</h1>
<p>2026–2055年、C−0.5%平時、C1。固定14系列と新規の共通個人税・N3診断を掲載。</p>
<p>N3は2027–2032年の線形移行、対象100%・50%、置換と併存を表示。付加税・償却等のF固有診断は既存系列。相続・贈与、実現益、未識別所得は未接続。</p>
<p>金額は兆円。欠損値は「—」。Android実機未確認。</p></header>""",html,count=1)
assert n==1
html=html.replace("['series','year','comparator']","['series','year','comparator','origin']")
html=html.replace("new Option(p,p)","new Option((data.find(r=>r.series===p).origin.startsWith('FIXED')?'固定｜':'新規｜')+p,p)")
html=html.replace("select{padding:", "select{max-width:100%;padding:")
html=html.replace("const names={","const names={income_tax_accrued:'個人税発生',income_tax_cash:'個人税当年収納',income_tax_unpaid:'個人税当年未払',income_tax_old_cash:'個人税旧債回収',HH_disposable:'家計可処分所得',I_firm:'企業投資',nominal_tax:'名目税収',rate_standard:'標準消費税率',rate_food:'食品消費税率',")
html=html.replace("met.value='real_gdp'","sel.value=data.find(r=>r.origin.startsWith('NATIVE'))?.series||data[0].series;met.value='real_gdp'")
assert not re.search(r'<(?:script|img)[^>]+src=|<link\b',html)
decoded=pd.DataFrame(json.loads(re.search(r'const data=(.*?);\n',html)[1]))
pd.testing.assert_frame_equal(decoded,pd.read_csv(out/"Annual.csv")[show],check_dtype=False,atol=1e-12,rtol=1e-12)
(out/"Comparison_Standalone.html").write_text(html)
print("HTML/CSV rows",len(data),"series",data.series.nunique())
