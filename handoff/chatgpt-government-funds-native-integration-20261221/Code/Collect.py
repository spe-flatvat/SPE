"""Check accepted scope and cash records and assemble standalone comparison."""
import hashlib
import json
import re
import sys
from pathlib import Path

import pandas as pd

runs, fixed, prior_runs, out = map(Path,sys.argv[1:])
cases = {"SQ_GOV":"SQ_INV","F_GOV":"F_INV","N3_GOV":"N3_INV","N3_BOTH_GOV":"N3_BOTH_INV"}
tests,frames,scopes,cashes,series_status,identity,opening = [],[],[],[],[],[],[]


def check(case, test, error, limit=1e-8):
    values = pd.Series(error,dtype=float).abs()
    worst = values.max() if len(values) else float("nan")
    passed = bool(values.notna().all() and len(values) and worst <= limit)
    tests.append(dict(series=case,test=test,max_abs=worst,tol=limit,passed=passed))


def read(case,name):
    return pd.read_csv(runs/case/(name+".csv"),float_precision="round_trip")


def match(label,left,right,skip=()):
    def files(root):
        return {p.name for p in root.glob("*.csv")} - set(skip)
    for filename in sorted(files(left) | files(right)):
        digests = [hashlib.sha256((base/filename).read_bytes()).hexdigest()
                   if (base/filename).is_file() else None for base in (left,right)]
        identity.append(dict(comparison=label,path=filename,left_sha256=digests[0],right_sha256=digests[1],
                             match=bool(digests[0]) and digests[0]==digests[1]))


for case,base in cases.items():
    if not (runs/case/"Kernel_ON_Annual.csv").exists():
        series_status.append(dict(series=case,years=0,last_year=None,status="NO_ANNUAL"))
        continue
    annual = read(case,"Kernel_ON_Annual").set_index("year")
    assert list(annual.index)==list(range(2026,2026+len(annual)))
    s = read(case,"Native_Government_Scopes")
    c = read(case,"Native_Government_Cash")
    years = annual.index[1:]
    assert len(s)==len(years)*3 and len(c)==len(years)*2
    assert not s.duplicated(["year","scope"]).any() and not c.duplicated(["year","account"]).any()
    series_status.append(dict(series=case,years=len(annual),last_year=int(annual.index.max()),
                              status="COMPLETE" if len(annual)==30 else "PARTIAL"))
    check(case,"2026 anchor",annual.loc[2026,["real_gdp","gdp_nominal"]]-[580,600],0)
    check(case,"capital roll",annual.capital_close-annual.capital_open-annual.formation_real+annual.depreciation_real)
    check(case,"annual scope commit",s.committed-1,0.)
    check(case,"scope cash funding",s.unallocated_cash-s.balance-s.net_financing)
    check(case,"scoped assets stock flow",s.assets_close-s.assets_open+s.asset_drawdown-s.asset_acquisition)
    check(case,"scoped debt stock flow",s.debt_close-s.debt_open-s.net_issuance+s.net_redemption)
    check(case,"memo stock flow",s.memo_close-s.memo_open-s.surplus_unallocated)
    check(case,"financing split",s.unallocated_cash-s.surplus_unallocated+s.funding_uncovered)
    check(case,"internal accrual transfers",(s.transfer_in_accrued-s.transfer_out_accrued).groupby(s.year).sum())
    check(case,"cash account closure",c.cash_identity)
    check(case,"FIN counter liability aggregate",c.fin_deposit_counterparty_residual)
    check(case,"no new deposit postings",c.gross_new_deposit_posting,0)
    check(case,"cash stock nonnegative",c.deposits_close.clip(upper=0))
    check(case,"payables nonnegative",c.payables_close.clip(upper=0))
    slices = s.set_index(["year","scope"])
    for account,sub in c.groupby("account"):
        check(case,account+" opening roll",sub.account_open.iloc[1:].to_numpy()-sub.deposits_close.iloc[:-1].to_numpy())
    unknown = s.scope.isin(["CENTRAL","LOCAL"])
    assert s.loc[unknown,["realized_deposits_open","realized_deposits_close","realized_cash_in","realized_cash_out",
                           "cash_payables_close","scope_tax_cash"]].isna().all().all()
    assert s.bilateral_transfer_mapping.isna().all() and s.surplus_asset_form.isna().all()
    prior = pd.read_csv(fixed/"Fiscal_Scopes.csv").query("series==@base").set_index(["year","scope"])
    for column,previous in [("memo_close","surplus_memo_close"),("pb","pb"),
                            ("assets_close","assets_close"),("funding_uncovered","uncovered_need")]:
        check(case,"fixed scope "+column,slices[column]-prior[previous].reindex(slices.index))

    c_gov = c[c.account.eq("GOV_CENTRAL_LOCAL_POOL")].set_index("year")
    c_ss = c[c.account.eq("SOCIAL_SECURITY")].set_index("year")
    for name,data in [("GOV_CENTRAL_LOCAL_POOL",c_gov),("SOCIAL_SECURITY",c_ss)]:
        opening.append(dict(series=case,year=2027,scope=name,amount_trn=data.account_open.iloc[0],
                            source="NATIVE_PREVIOUS_CLOSING",observation_added=0.,split_status="AS_BOOKED"))
    for name in ("CENTRAL","LOCAL"):
        opening.append(dict(series=case,year=2027,scope=name,amount_trn=None,source="UNIDENTIFIED_OWNERSHIP",
                            observation_added=0.,split_status="NO_SPLIT"))
    public_ss=read(case,"Public_SS_Annual")
    reserve=public_ss.groupby("year")[["identified_reserve","usable_reserve","reserve_draw"]].sum()
    check(case,"restricted SS reserves unused",reserve.reserve_draw,0.)

    cols="""real_gdp gdp_nominal capacity HH_cash_resource HH_disposable I_firm cash_delivery_household_consumption
            formation_real capital_open capital_close depreciation_real defl gg_pb gg_debt nominal_tax""".split()
    v = annual[cols].copy()
    v["hh_consumption_nominal"] = v.cash_delivery_household_consumption
    v["hh_consumption_real_gdp_price_proxy"] = v.hh_consumption_nominal/v.defl
    i=read(case,"Investment_Price_Annual").set_index("year")
    v=v.join(i[["investment_price","nominal_formation","firm_real_financed","firm_real_formation","replacement","expansion","shortfall"]])
    v["capital_conversion_price"]=v.investment_price
    v.loc[2026,"capital_conversion_price"]=600/580
    v["investment_nominal"]=v.nominal_formation
    for key,data in [("gov",c_gov),("ss",c_ss)]:
        v[key+"_deposit_close"]=data.deposits_close
        v[key+"_payables_close"]=data.payables_close
        v[key+"_cash_receipts"]=data.current_receipts
        v[key+"_cash_paid"]=data.current_disbursements
    v["fin_deposit_liability_close"]=c_gov.fin_deposit_liability_close
    v["local_surplus_memo"]=slices.xs("LOCAL",level="scope").memo_close
    v["surplus_unallocated"]=s.groupby("year").surplus_unallocated.sum()
    v["uncovered_need"]=s.groupby("year").funding_uncovered.sum()
    v["fiscal_assets_close"]=s.groupby("year").assets_close.sum()
    v=v.join(reserve[["identified_reserve","reserve_draw"]].add_prefix("ss_"))
    tax=read(case,"Tax_Sources")
    for key in ("income_tax","corporate_tax","consumption_tax"):
        t=tax[tax.source.eq(key)].groupby("year")[["accrued","cash","unpaid","old_cash"]].sum()
        v=v.join(t.add_prefix(key+"_"))
    gtax=tax[tax.payee.eq("GOV") & tax.source.isin(("income_tax","corporate_tax","consumption_tax","other_production_tax"))]
    v["gov_identified_current_tax_cash"]=gtax.groupby("year").cash.sum()
    v["gov_identified_old_tax_cash"]=gtax.groupby("year").old_cash.sum()
    v["origin"]="GOV_FUNDS_NATIVE"
    v["comparator"]=base
    frames.append(v.reset_index().assign(series=case))
    scopes.append(s.assign(series=case))
    cashes.append(c.assign(series=case))
    match(case+" vs fixed native", runs/case,prior_runs/base,
          ("Native_Government_Scopes.csv","Native_Government_Cash.csv"))

if (runs/"SQ_OFF").exists():
    match("OFF",runs/"SQ_OFF",prior_runs/"SQ_INV")
if (runs/"N3_BOTH_REPEAT").exists():
    match("REPRESENTATIVE_REPEAT",runs/"N3_BOTH_GOV",runs/"N3_BOTH_REPEAT")
pd.DataFrame(identity).to_csv(out/"Byte_Identity.csv",index=False)
pd.DataFrame(series_status).to_csv(out/"Completion.csv",index=False)
pd.DataFrame(opening).to_csv(out/"Model_Opening_Boundary.csv",index=False)
scope = pd.concat(scopes,ignore_index=True)
scope.to_csv(out/"Government_Scopes.csv",index=False)
cash = pd.concat(cashes,ignore_index=True)
cash.to_csv(out/"Cash_and_Counterparty.csv",index=False)
old = pd.read_csv(fixed/"Annual.csv",float_precision="round_trip")
assert len(old)==930 and old.groupby("series").size().eq(30).all()
data = pd.concat([old,*frames],ignore_index=True)
data.to_csv(out/"Annual.csv",index=False)
back = pd.read_csv(out/"Annual.csv",float_precision="round_trip")
pd.testing.assert_frame_equal(old,back.iloc[:930][old.columns],check_exact=True,check_dtype=False)
assert not data.duplicated(["series","year"]).any()
fields=["real_gdp","gdp_nominal","formation_real","hh_consumption_nominal","nominal_tax","gg_pb","gg_debt",
        "uncovered_need","local_surplus_memo","gov_deposit_close","investment_price","capital_close"]
index=data.set_index(["series","year"])
effects,aggregate=[],[]
for case,base in [*cases.items(),("N3_BOTH_GOV","N3_GOV")]:
    if case not in index.index.get_level_values(0) or base not in index.index.get_level_values(0):
        continue
    delta=index.loc[case,fields]-index.loc[base,fields]
    flows=[k for k in fields if k not in ("gg_debt","local_surplus_memo","gov_deposit_close","investment_price","capital_close")]
    effects.append(delta.reset_index().assign(series=case,comparator=base))
    aggregate.append(dict(series=case,comparator=base,**delta.loc[2027:,flows].sum(min_count=29).to_dict()))
pd.concat(effects).to_csv(out/"Effects_Annual.csv",index=False)
pd.DataFrame(aggregate).to_csv(out/"Effects_Cumulative.csv",index=False)

if {"N3_BOTH_GOV","N3_GOV"}<=set(scope.series):
    sk=scope.set_index(["series","year","scope"])
    ck=cash.set_index(["series","year","account"])
    g="GOV_CENTRAL_LOCAL_POOL"
    s=sk.select_dtypes("number")
    s=s.loc["N3_BOTH_GOV"]-s.loc["N3_GOV"]
    c=ck.select_dtypes("number")
    c=c.xs(("N3_BOTH_GOV",g),level=("series","account"))-c.xs(("N3_GOV",g),level=("series","account"))
    central=s.xs("CENTRAL",level="scope")
    local=s.xs("LOCAL",level="scope")
    year=pd.DataFrame(dict(local_memo=local.surplus_unallocated,
        gov_deposit_change=c.account_delta,
        accrual_less_cash=central.balance+local.balance-c.current_receipts+c.current_disbursements,
        central_balance_plus_net_issuance=central.balance+central.net_issuance-central.net_redemption,
        gov_financing_less_central_net_issuance=c.financing_net-central.net_issuance+central.net_redemption,
        old_cash_net=c.old_cash_net))
    year["unmatched"]=year.local_memo-year.gov_deposit_change
    year["closure"]=year.unmatched-(year.accrual_less_cash-year.central_balance_plus_net_issuance
                                   -year.gov_financing_less_central_net_issuance-year.old_cash_net)
    check("N3_BOTH_GOV minus N3_GOV","funding discrepancy decomposition",year.closure)
    year.join(year.cumsum().add_prefix("cumulative_")).to_csv(out/"Gap_Decomposition.csv")

html=(fixed/"Comparison_Standalone.html").read_text()
selected=json.loads(re.search(r"Object\.fromEntries\((\[.*?\])\.map",html)[1])
cols=list(dict.fromkeys([*selected,"fiscal_assets_close","fin_deposit_liability_close","gov_payables_close",
                         "ss_payables_close","ss_deposit_close","ss_identified_reserve","ss_reserve_draw",
                         "gov_cash_receipts","gov_cash_paid","ss_cash_receipts","ss_cash_paid",
                         "gov_identified_current_tax_cash","gov_identified_old_tax_cash"]))
payload=data[cols].to_json(orient="values",double_precision=15,force_ascii=False)
embed="const data="+payload+".map(row=>Object.fromEntries("+json.dumps(cols,ensure_ascii=False)+".map((key,i)=>[key,row[i]])));\n"
html,n=re.subn(r"const data=.*?;\n",lambda _:embed,html,count=1)
assert n==1
html=re.sub(r"<header>.*?</header>", """<header><h1>SPE 政府資金循環・地方余剰</h1>
<p>2026–2055年、C−0.5%平時。固定31系列と政府資金循環の診断。GOV口座は中央・地方を分割せず、地方余剰は保有形態未同定のメモです。</p>
<p>金額は兆円。観測金融資産は開始貸借に追加していません。家計消費の実質値はGDP価格代理。欠損は「—」。</p></header>""",html,count=1,flags=re.DOTALL)
html=html.replace("data.find(r=>r.origin==='INVESTMENT_PRICE_PROXY')","data.find(r=>r.origin==='GOV_FUNDS_NATIVE')")
html=html.replace("const names={","const names={fiscal_assets_close:'財政上の資産残高',fin_deposit_liability_close:'FIN全体の預金負債',gov_payables_close:'GOV未払残高',ss_payables_close:'社保未払残高',ss_deposit_close:'社保決済預金',ss_identified_reserve:'社保識別済み積立',ss_reserve_draw:'社保積立取崩',gov_cash_receipts:'GOV当年現金収入',gov_cash_paid:'GOV当年現金支出',gov_identified_current_tax_cash:'GOV識別税目の当年収納',gov_identified_old_tax_cash:'GOV識別税目の旧債収納',")
assert not re.search(r'<(?:script|img)[^>]+src=|<link\b',html)
pd.testing.assert_frame_equal(pd.DataFrame(json.loads(payload),columns=cols).fillna(float("nan")),back[cols],
                              check_dtype=False,atol=1e-12,rtol=1e-12)
(out/"Comparison_Standalone.html").write_text(html)
result=pd.DataFrame(tests)
result.to_csv(out/"Checks.csv",index=False)
for key,sub in pd.DataFrame(identity).groupby("comparison"):
    print(key,int(sub.match.sum()),"/",len(sub))
print("HTML/CSV",len(data),"rows;",int(result.passed.sum()),"/",len(result),"checks")
print(result[~result.passed].to_string(index=False))
