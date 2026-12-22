"""Reconcile and collect the accepted financial intermediation runs."""
from ast import literal_eval
from pathlib import Path
import hashlib
import json
import re
import sys

import pandas as pd

runs,fixed,out=map(Path,sys.argv[1:])
cases={f"FR_{p}_{b}":f"UW_{p}_{b}" for p in ("SQ","F","N3","N3_BOTH") for b in ("ANCHOR","BS")}
checks,series_status,add,books=[],[],[],{}


def read(folder,name):
    return pd.read_csv(folder/(name+".csv"),float_precision="round_trip")


def store(name,frame,case):
    books.setdefault(name,[]).append(frame.assign(series=case))


def check(case,test,residual,limit=1e-8):
    v=pd.Series(residual,dtype=float).abs()
    checks.append(dict(series=case,test=test,maximum=v.max(),limit=limit,
                       passed=bool(len(v) and v.notna().all() and v.max()<=limit)))


def diff_roll(s,open_,close):
    return s[open_].iloc[1:].to_numpy()-s[close].iloc[:-1].to_numpy()


old=read(fixed,"Annual")
assert len(old)==1770 and old.groupby("series").size().eq(30).all()
prior_bank=read(fixed,"Bank_Annual").set_index(["series","year"])
prior_candidates=read(fixed,"Candidate_Liquidity").set_index(["series","year","id"])
prior_ins=read(fixed,"Insurance_Annual").set_index(["series","year"])
for case,base in cases.items():
    folder=runs/case
    if not (folder/"Kernel_ON_Annual.csv").is_file():
        series_status.append(dict(series=case,years=0,last_year=None,status="NO_ANNUAL"))
        continue
    a=read(folder,"Kernel_ON_Annual").set_index("year")
    assert a.index.tolist()==list(range(2026,2026+len(a)))
    series_status.append(dict(series=case,years=len(a),last_year=int(a.index.max()),
                              status="COMPLETE" if len(a)==30 else "PARTIAL"))
    last=read(folder,"Iterations").groupby("year").tail(1).copy()
    assert last.year.tolist()==a.index[1:].tolist()
    last["max_residual"]=last.residual_vector.map(lambda v: max(map(abs,literal_eval(v))))
    check(case,"converged residual",last.max_residual)
    check(case,"converged expenditure",last.expenditure_residual)
    check(case,"converged cash fiscal",last.cash_fiscal_delta)
    check(case,"converged price",last.price_identity_residual,1e-12)
    store("Convergence",last[["year","iteration","branch","max_residual","expenditure_residual",
                              "cash_fiscal_delta","price_identity_residual"]],case)
    check(case,"2026 anchor",a.loc[2026,["real_gdp","gdp_nominal"]]-[580.,600.],0.)
    f=read(folder,"Financial_Reproduction").set_index("year")
    assert f.index.tolist()==a.index[1:].tolist()
    check(case,"loan repayment cannot fund reserves",f.repayment_reserve_effect,0)
    check(case,"year one commit",f.commits-1,0)
    check(case,"reserve roll",f.reserve_roll_residual)
    check(case,"deposit roll",f.deposit_roll_residual)
    check(case,"capital roll",f.equity_close-f.equity_open-f.retention-f.net_interest_new+f.provision)
    check(case,"custody roll",f.insurer_custody_close-f.insurer_custody_open-f.insurer_coupon+f.insurer_purchase)
    check(case,"new interest disabled in native credit",f.net_interest_new,0)
    assert f[["insurer_premium_cash","insurer_benefit_cash","insurer_maturity_cash","disaggregated_bank_profit"]].isna().all().all()
    for k in ("reserves","deposits","equity","insurer_custody"):
        check(case,"year continuity "+k,diff_roll(f,k+"_open",k+"_close"))
    cb=read(folder,"BOJ_Annual").set_index("year")
    check(case,"no new reserves",cb.new_reserves,0)
    check(case,"no automatic underwriting",cb.automatic_underwriting,0)
    native_b=read(folder,"Credit_Annual").set_index("year")
    store("Credit_Annual",native_b.reset_index(),case)
    check(case,"no BOJ facility",native_b.facility_draw.dropna(),0)
    g=read(folder,"Underwriting_Accepted").set_index("year")
    check(case,"placement total",g.settled-g[["fin_actual","hh_actual","nfc_actual","ins_actual"]].sum(axis=1))
    check(case,"allocation within frame",g.settled.clip(lower=0)-g.settled.where(g.settled<=g.offer,g.offer))
    b=read(folder,"Government_Bond_Entries")
    b=b[b.instrument.eq("BOND")].copy()
    b["signed"]=b.delta.where(b.side.eq("A"),-b.delta)
    check(case,"counterparty issue stock",b.groupby("year").signed.sum())
    ca=read(folder,"Underwriting_Candidates").set_index(["year","id"])
    assert ca.groupby(level=0).size().eq(4).all()
    check(case,"retained candidate order",ca.reset_index().groupby("year").apply(
        lambda q: float(tuple(q.id)!=("HH","NFC","GOV","ROW")),include_groups=False),0)
    check(case,"candidate capacity liquidity before and after",ca.free_liquidity_before-ca.liq_used-ca.free_liquidity_after)
    gov_candidate=ca.xs("GOV",level="id")
    check(case,"bank placement follows constrained request",gov_candidate.approved-g.fin_actual)
    cash=read(folder,"Bank_Reserve_Entries")
    check(case,"pre-leak proxy from accepted source flow",
          cash.query("phase!='DIAGNOSTIC'").groupby("year").signed_proxy_flow.sum()-f.bank_cash_flow)
    check(case,"no BOP residual financing",read(folder,"Cash_Annual").set_index("year").bop_ca_financed,0)
    bal=read(folder,"Balance_Sheets")
    for instrument in ("DEP","LOAN","BOND","FUND"):
        acc=bal[bal.instrument.eq(instrument)].groupby("year")[["close_asset","close_liability"]].sum()
        check(case,"bilateral stock "+instrument,acc.close_asset-acc.close_liability)
    insurance=read(folder,"Insurance_Annual").set_index("year")
    check(case,"matched insurer household entitlement",insurance.fund_liab-insurance.hh_entitlement)
    check(case,"insurer purchase bounded", (insurance.ins_actual-insurance[["custody_open","willing","investable"]].min(axis=1)).clip(lower=0))
    col=["approved","requested","screened","free_liquidity_before","free_liquidity_after"]
    compare=ca[col].join(prior_candidates.loc[base,col],rsuffix="_off").reset_index()
    for k in col:
        compare[k+"_delta"]=compare[k]-compare[k+"_off"]
    compare["comparison"]=base
    store("Candidate_Comparison",compare,case)
    ab=prior_bank.loc[base]
    for key,previous in {"reserves_close":"reserves_close","deposits_close":"deposits_close",
                          "equity_close":"equity_close","retention":"retention_for_equity",
                          "approved_nfc":"approved_nfc","executed_nfc":"executed_nfc","executed_hh":"executed_hh"}.items():
        f[key+"_delta"]=f[key]-ab[previous]
    f["insurer_custody_close_delta"]=f.insurer_custody_close-prior_ins.loc[base,"custody_close"]
    store("Financial_Reproduction_Annual",f.reset_index(),case)
    store("Reserve_Cash_Ledger",cash,case)
    cf=read(folder,"Kernel_ON_Fiscal")
    latest=cf[cf.scope.eq("GENERAL_GOVERNMENT")].set_index("year")
    store("Fiscal_Market_Annual",g.join(latest[["pb","debt_close","uncovered_need"]]).reset_index(),case)
    store("Insurance_Pool",insurance.assign(premium_cash_identified=None,benefit_cash_identified=None,
               maturity_cash_identified=None).reset_index(),case)
    up=read(folder,"enterprise_profit")
    store("Consolidated_FIN_Profit",up[up.sector.eq("FIN")],case)

    cols="""real_gdp gdp_nominal capacity HH_cash_resource HH_disposable cash_delivery_household_consumption formation_real
        I_firm capital_open capital_close depreciation_real defl gg_pb gg_debt nominal_tax""".split()
    v=a[cols].copy()
    v["hh_consumption_nominal"]=v.cash_delivery_household_consumption
    v["hh_consumption_real_gdp_price_proxy"]=v.hh_consumption_nominal/v.defl
    inv=read(folder,"Investment_Price_Annual").set_index("year")
    v["investment_price"]=inv.investment_price
    v["investment_nominal"]=inv.nominal_formation
    v["capital_conversion_price"]=inv.investment_price
    v.loc[2026,"capital_conversion_price"]=600/580
    v["uncovered_need"]=latest.uncovered_need
    v["bank_free_liquidity"]=gov_candidate.free_liquidity_before
    v["bank_liquidity_needed"]=gov_candidate.required_liquidity
    v["bank_liquidity_margin"]=gov_candidate.liquidity_margin
    for col,field in {"bank_placement":"fin_actual","insurance_placement":"ins_actual",
                     "frame_excess":"above_frame","market_unabsorbed":"unabsorbed","central_unraised":"unraised"}.items():
        v[col]=g[field]
    for key in ("approved_hh","approved_nfc","executed_hh","executed_nfc","demand_hh","demand_nfc","reserves_close",
                "deposits_close","equity_close","retention","provision","insurer_custody_close","bank_cash_flow",
                "current_interest_in_fin_cash","current_interest_out_fin_cash","principal"):
        v["reproduction_"+key]=f[key]
    v["series"],v["comparator"],v["origin"]=case,base,"FIN_REPRODUCTION_NATIVE"
    add.append(v.reset_index())

pd.DataFrame(series_status).to_csv(out/"Completion.csv",index=False)
for name,frames in books.items():
    pd.concat(frames,ignore_index=True).to_csv(out/(name+".csv"),index=False)

all_data=pd.concat([old,*add],ignore_index=True)
assert not all_data.duplicated(["series","year"]).any()
all_data.to_csv(out/"Annual.csv",index=False)
back=read(out,"Annual")
pd.testing.assert_frame_equal(old,back.iloc[:1770][old.columns],check_exact=True,check_dtype=False)
x=all_data.set_index(["series","year"])
metrics=["real_gdp","gdp_nominal","cash_delivery_household_consumption","I_firm","formation_real","HH_disposable",
         "nominal_tax","gg_pb","gg_debt","uncovered_need","bank_placement","insurance_placement","central_unraised"]
results,cums=[],[]
for case,base in cases.items():
    if case not in x.index.get_level_values(0):
        continue
    d=x.loc[case,metrics]-x.loc[base,metrics]
    results.append(d.reset_index().assign(series=case,comparator=base))
    cums.append(dict(series=case,comparator=base,**d.loc[2027:].drop(columns="gg_debt").sum(min_count=29).to_dict()))
pd.concat(results).to_csv(out/"Effects_Annual.csv",index=False)
pd.DataFrame(cums).to_csv(out/"Effects_Cumulative.csv",index=False)
focus=read(out,"Candidate_Comparison")
focus=focus[((focus.series.str.startswith("FR_SQ") & focus.year.between(2044,2048)) |
             (focus.series.isin(["FR_N3_ANCHOR","FR_N3_BS"]) & focus.year.eq(2044)))]
focus.to_csv(out/"Candidate_Competition_2044_2048.csv",index=False)
identity=[]
for label,first,second in [
 ("OFF",runs/"FR_OFF",None),("REPEAT",runs/"FR_N3_BOTH_ANCHOR",runs/"FR_REPEAT")]:
    names={p.name for p in first.glob("*.csv")}
    known={}
    if second:
        names|={p.name for p in second.glob("*.csv")}
    else:
        known=read(fixed,"Byte_Identity").query("check=='UW_SQ_BS_BASE_BYTES'").set_index("file").second.to_dict()
        names &= set(known)
    for name in sorted(names):
        def digest(p):
            return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None
        a,b=digest(first/name),digest(second/name) if second else known[name]
        identity.append(dict(test=label,path=name,first_sha256=a,other_sha256=b,match=bool(a) and a==b))
identity=pd.DataFrame(identity)
identity.to_csv(out/"Byte_Identity.csv",index=False)

html=(fixed/"Comparison_Standalone.html").read_text()
fields=json.loads(re.search(r"Object\.fromEntries\((\[.*?\])\.map",html)[1])
ui=all_data.set_index(["series","year"]).copy()
for key in ("approved_hh","approved_nfc","executed_hh","executed_nfc","demand_hh","demand_nfc",
            "reserves_close","deposits_close","equity_close","retention","provision","bank_cash_flow","principal"):
    previous={"retention":"retention_for_equity","principal":"principal_repaid"}.get(key,key)
    ui["reproduction_"+key]=ui["reproduction_"+key].combine_first(prior_bank[previous].reindex(ui.index))
ui["reproduction_insurer_custody_close"]=ui.reproduction_insurer_custody_close.combine_first(
        prior_ins.custody_close.reindex(ui.index))
ui=ui.reset_index()
for key in [c for c in ui if c.startswith("reproduction_")]:
    all_data[key]=ui[key]
all_data.to_csv(out/"Annual.csv",index=False)
back=read(out,"Annual")
fields=list(dict.fromkeys([*fields,*[c for c in all_data if c.startswith("reproduction_")]]))
payload=all_data[fields].to_json(orient="values",double_precision=15,force_ascii=False)
inline="const data="+payload+".map(row=>Object.fromEntries("+json.dumps(fields,ensure_ascii=False)+".map((key,i)=>[key,row[i]])));\n"
html,n=re.subn(r"const data=.*?;\n",lambda _:inline,html,count=1)
assert n==1
html=re.sub(r"<header>.*?</header>", """<header><h1>SPE 金融仲介・資金再生産</h1>
<p>2026–2055年、C−0.5%平時。固定59系列と金融再生産診断。金額は兆円。</p>
<p>準備はモデル代理、保険料・給付・償還の未同定は欠損表示。</p></header>""",html,count=1,flags=re.S)
html=html.replace("data.find(r=>r.series===p).origin!=='COUNTERFACTUAL'?'固定｜':'新規｜'",
                  "data.find(r=>r.series===p).origin==='FIN_REPRODUCTION_NATIVE'?'新規｜':'固定｜'")
html=html.replace("let cum=0;", "let cum=0;const stock=/_close$/.test(k)||k==='gg_debt'||k==='capital_open';")
html=html.replace("d===null?null:cum","d===null||stock?null:cum")
html=html.replace("r.origin==='NATIVE_UNDERWRITING_AUDIT'","r.origin==='FIN_REPRODUCTION_NATIVE'")
labels={"reproduction_reserves_close":"準備代理期末","reproduction_deposits_close":"預金負債期末",
        "reproduction_equity_close":"資本期末","reproduction_retention":"留保",
        "reproduction_insurer_custody_close":"保険年金預かり期末","reproduction_approved_nfc":"企業貸出承認",
        "reproduction_executed_nfc":"企業貸出実現","reproduction_executed_hh":"家計貸出実現"}
html=html.replace("const names={","const names="+json.dumps(labels,ensure_ascii=False)[:-1]+",")
assert not re.search(r'<(?:script|img)[^>]+src=|<link\b',html)
pd.testing.assert_frame_equal(pd.DataFrame(json.loads(payload),columns=fields).fillna(float("nan")),back[fields],
                              check_dtype=False,atol=1e-12,rtol=1e-12)
(out/"Comparison_Standalone.html").write_text(html)
c=pd.DataFrame(checks)
c.to_csv(out/"Checks.csv",index=False)
print("HTML/CSV",len(all_data),"rows;",int(c.passed.sum()),"/",len(c),"checks")
print(c[~c.passed].to_string(index=False))
print(identity.groupby("test").match.agg(["sum","count"]).to_string())
