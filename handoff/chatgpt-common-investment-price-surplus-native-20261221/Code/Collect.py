"""Collect settled native runs and preserve the previous comparison rows."""
import hashlib
import json
import re
import sys
from pathlib import Path

import pandas as pd

from invest_surplus import SurplusFund, debt_identity_residual, formation_effects

runs, fixed, personal, out = map(Path, sys.argv[1:])
cases = {"SQ_INV":"SQ_PERSONAL", "F_INV":"F_PERSONAL", "N3_INV":"N3_PERSONAL", "N3_BOTH_INV":"N3_BOTH"}
checks, new, decisions, scopes, cash, completion = [], [], [], [], [], []


def check(case, test, residual, tol=1e-8):
    values = pd.Series(residual, dtype=float).abs()
    error = values.max() if len(values) else float("nan")
    passed = bool(len(values) and values.notna().all() and error <= tol)
    checks.append(dict(series=case, test=test, max_abs=error, tolerance=tol, passed=passed))


def read(case, filename):
    return pd.read_csv(runs/case/(filename+".csv"))


def label(frame, case):
    return frame.assign(series=case)


def attribution(fiscal, annual, case):
    s = fiscal.query("year > 2026 and scope != 'GENERAL_GOVERNMENT'").copy()
    s["surplus_unallocated"] = s.unallocated_cash.clip(lower=0)
    s["uncovered_need"] = (-s.unallocated_cash).clip(lower=0)
    s["debt_change"] = s.debt_close-s.debt_open
    s["net_interest"] = s.interest_paid-s.interest_received
    s["identity"] = debt_identity_residual(s.debt_change,s.pb,s.net_interest,s.asset_drawdown,
                                          s.asset_acquisition,s.uncovered_need,s.surplus_unallocated)
    check(case,"fiscal debt identity by scope",s.identity)
    check(case,"net issuance and redemptions",s.debt_change-s.net_issuance+s.net_redemption)
    check(case,"assets opening to closing",s.assets_close-s.assets_open+s.asset_drawdown-s.asset_acquisition)
    check(case,"primary balance by scope",s.primary_revenue-s.primary_expenditure-s.pb)
    government = fiscal.query("year > 2026 and scope == 'GENERAL_GOVERNMENT'").set_index("year")
    for key in ("pb","tax","debt_close","uncovered_need"):
        check(case,"fiscal consolidation "+key,s.groupby("year")[key].sum()-government[key])
    fund = SurplusFund()
    balances = []
    for year, group in s.groupby("year"):
        trial = fund.trial()
        for row in group.itertuples():
            trial.accrue(year,row.scope,row.surplus_unallocated,"FISCAL_UNALLOCATED_MEMO")
        opening = dict(fund.stock)
        for scope, ending in trial.commit(year).items():
            balances.append(dict(year=year,scope=scope,surplus_memo_open=opening[scope],surplus_memo_close=ending))
    s = s.merge(pd.DataFrame(balances),on=["year","scope"],validate="one_to_one")
    check(case,"surplus memo roll forward",s.surplus_memo_close-s.surplus_memo_open-s.surplus_unallocated)
    s["identified_deposit_asset"] = float("nan")
    s["identified_counterparty_liability"] = float("nan")
    s["asset_form"] = "UNIDENTIFIED_MEMO_ONLY"
    for name in ("cash_receipts", "cash_disbursements", "old_debt_cash_net", "cash_financing_net"):
        s[name] = float("nan")
    return s


for case, reference in cases.items():
    p = runs/case/"Kernel_ON_Annual.csv"
    if not p.exists():
        completion.append(dict(series=case, years=0, last_year=None, status="NO_ANNUAL"))
        continue
    a = read(case,"Kernel_ON_Annual")
    assert list(a.year) == list(range(2026,2026+len(a)))
    completion.append(dict(series=case, years=len(a),last_year=int(a.year.max()),status="COMPLETE" if len(a)==30 else "PARTIAL"))
    i = read(case,"Investment_Price_Annual")
    assert list(i.year)==list(a.year[1:])
    check(case,"2026 real and nominal GDP anchor",a.loc[0,["real_gdp","gdp_nominal"]]-[580.,600.],0.)
    check(case,"supply capacity",(a.real_gdp-a.capacity).clip(lower=0))
    check(case,"capital roll forward",i.capital_close-i.capital_open-i.realised_formation+i.depreciation)
    check(case,"opening capital from previous close",i.capital_open.reset_index(drop=True)-a.capital_close.iloc[:-1].reset_index(drop=True))
    check(case,"investment converted once",i.realised_formation-i.nominal_formation/i.investment_price)
    check(case,"aggregate replacement and expansion",i.replacement+i.expansion-i.realised_formation)
    check(case,"aggregate replacement shortfall",i.replacement+i.shortfall-i.depreciation)
    check(case,"firm price and finance ceiling",(i.firm_real_financed-i.firm_funds_nfc/i.firm_nfc_share/i.investment_price).clip(lower=0))
    check(case,"firm B12 authorised ceiling",(i.firm_real_financed-i.b12_real_authorized).clip(lower=0))
    check(case,"firm delivery does not exceed financed orders",(i.firm_real_formation-i.firm_real_financed).clip(lower=0))
    check(case,"firm realised invoice bridge",i.firm_nominal_after_supply-i.firm_nominal_identified_undelivered-i.firm_nominal_recognised)
    check(case,"fixed GDP price is separate",(i.gdp_deflator.to_numpy()-a.defl.iloc[1:].to_numpy()))
    inv = read(case,"Trade_Invoices")
    assert inv.invoice_id.is_unique
    check(case,"bilateral fulfillment",inv.order-inv.cash-inv.credit-inv.undelivered)
    claim = read(case,"Claim_Roll")
    check(case,"bilateral claim roll",claim.residual)

    j = read(case,"accounting_journal").query("year > 2026 and sector != 'SS'").copy()
    ca = read(case,"Cash_Annual").set_index("year")
    j["deposit_open"] = [ca.at[y-1,"dep_"+s] for y,s in zip(j.year,j.sector)]
    j["deposit_close"] = [ca.at[y,"dep_"+s] for y,s in zip(j.year,j.sector)]
    j["residual"] = j.deposit_close-j.deposit_open-j.cash_net-j.repayment_net-j.financing_net
    check(case,"subject cash bridge",j.residual,1e-6)
    g = j[j.sector.eq("GOV")].set_index("year")
    actual = pd.DataFrame(dict(gov_cash_current_in=ca.cash_in_GOV, gov_cash_current_out=ca.cash_out_GOV,
                      gov_old_cash_net=g.repayment_net,gov_cash_financing_net=g.financing_net,
                      gov_deposit_open=g.deposit_open,gov_deposit_close=g.deposit_close))
    gov_check = actual.loc[g.index]
    check(case,"GOV cash receipts and outlays",gov_check.gov_cash_current_in-gov_check.gov_cash_current_out-g.cash_net)
    ss_account = ("SS_LTC","SS_MED","SS_OTH","SS_PEN")
    ss_journal = j[j.sector.isin(ss_account)].groupby("year")[["repayment_net","financing_net"]].sum()
    ss_cash = pd.DataFrame(dict(cash_receipts=ca[["cash_in_"+k for k in ss_account]].sum(axis=1),
                               cash_disbursements=ca[["cash_out_"+k for k in ss_account]].sum(axis=1),
                               old_debt_cash_net=ss_journal.repayment_net,
                               cash_financing_net=ss_journal.financing_net,
                               observed_cash_deposit_close=ca[["dep_"+k for k in ss_account]].sum(axis=1)))
    ss_cash["observed_cash_deposit_open"]=ss_cash.observed_cash_deposit_close.shift(1)
    s = attribution(read(case,"Kernel_ON_Fiscal"),a,case)
    ss_mask = s.scope.eq("SOCIAL_SECURITY")
    for key in ss_cash:
        s.loc[ss_mask,key] = s.loc[ss_mask,"year"].map(ss_cash[key])
    scopes.append(label(s,case))
    cash.append(label(actual.reset_index(),case))
    decisions.append(label(i,case))

    fields = """real_gdp gdp_nominal capacity HH_cash_resource HH_disposable cash_delivery_household_consumption
        formation_real I_firm nominal_tax gg_pb gg_debt capital_open capital_close depreciation_real defl
        desired_real DEP_HH LOAN_L_HH AP_HH D_nfc_investment_budget""".split()
    v = a.set_index("year")[fields].copy()
    v["hh_consumption_nominal"] = v.cash_delivery_household_consumption
    v["hh_consumption_real_gdp_price_proxy"] = v.hh_consumption_nominal/v.defl
    v["branch"] = (v.desired_real.ge(v.capacity)).map({True:"CAPACITY",False:"DEMAND"})
    m = s.groupby("year")[["uncovered_need","surplus_unallocated","surplus_memo_close","net_interest"]].sum()
    v = v.join(m).join(i.set_index("year")[["investment_price","nominal_formation","firm_real_formation",
                       "firm_real_financed","replacement","expansion","shortfall"]]).join(actual)
    v["capital_conversion_price"] = v.investment_price
    v.loc[2026,"capital_conversion_price"] = 600/580
    v["investment_nominal"] = v.nominal_formation
    v["local_surplus_memo"] = s[s.scope.eq("LOCAL")].set_index("year").surplus_memo_close
    tax = read(case,"Tax_Sources")
    for key in ["income_tax","corporate_tax","consumption_tax"]:
        z=tax[tax.source.eq(key)].groupby("year")[["accrued","cash","unpaid","old_cash"]].sum()
        v=v.join(z.add_prefix(key+"_"))
    v["comparator"] = "N3_INV" if case=="N3_BOTH_INV" else reference
    v["origin"] = "INVESTMENT_PRICE_PROXY"
    new.append(label(v.reset_index(),case))

prior = pd.read_csv(fixed/"Annual.csv",float_precision="round_trip")
assert len(prior)==810 and prior.groupby("series").size().eq(30).all()
annual = pd.concat([prior,*new],ignore_index=True)
annual=annual[["series","year",*[k for k in annual if k not in ("series","year")]]]
annual.to_csv(out/"Annual.csv",index=False)
back = pd.read_csv(out/"Annual.csv",float_precision="round_trip")
pd.testing.assert_frame_equal(prior,back.iloc[:810][prior.columns],check_dtype=False,check_exact=True)
pd.DataFrame(completion).to_csv(out/"Completion.csv",index=False)
pd.concat(decisions,ignore_index=True).to_csv(out/"Investment_Decisions.csv",index=False)
pd.concat(scopes,ignore_index=True).to_csv(out/"Fiscal_Scopes.csv",index=False)
pd.concat(cash,ignore_index=True).to_csv(out/"Fiscal_Cash_GOV.csv",index=False)

fixed_scope = pd.read_csv(fixed/"Fiscal_Scopes.csv")
fixed_cash = pd.read_csv(personal/"Cash_Reconciliation.csv")
def difference(rows, lhs, rhs, fields, keys):
    indexed=rows.set_index(["series",*keys])
    return indexed.loc[lhs,fields]-indexed.loc[rhs,fields]

def bridge(name, s, c, lhs, rhs):
    scopes = difference(s, lhs, rhs, ["surplus_unallocated","pb","asset_acquisition","asset_drawdown",
                                     "debt_change"], ["year","scope"])
    cash_delta = difference(c, lhs, rhs, ["current_deposit_change"], ["year"])
    yearly = scopes.surplus_unallocated.unstack("scope")
    yearly.columns = ["central_memo_flow_delta","local_memo_flow_delta","ss_memo_flow_delta"]
    yearly["gov_scope_memo_flow_delta"] = yearly.central_memo_flow_delta+yearly.local_memo_flow_delta
    yearly = yearly.join(cash_delta.rename(columns={"current_deposit_change":"gov_deposit_change_delta"}))
    yearly["gov_scope_unmatched_flow_delta"] = yearly.gov_scope_memo_flow_delta-yearly.gov_deposit_change_delta
    yearly["all_scopes_minus_gov_different_boundary"] = yearly.gov_scope_unmatched_flow_delta+yearly.ss_memo_flow_delta
    for col in list(yearly):
        yearly["cumulative_"+col] = yearly[col].cumsum()
    yearly["cash_ownership_match"] = "UNIDENTIFIED_GOV_ACCOUNT_COMBINES_CENTRAL_AND_LOCAL"
    return label(yearly.reset_index(),name), label(scopes.reset_index(),name)

baseline, baseline_s = bridge("FIXED_BOTH_MINUS_PERSONAL",fixed_scope,fixed_cash.query("sector=='GOV'"),
                              "N3_BOTH","N3_PERSONAL")
current_cash = pd.concat(cash)
current_cash["current_deposit_change"] = current_cash.gov_deposit_close-current_cash.gov_deposit_open
active, active_s = bridge("INV_BOTH_MINUS_PERSONAL",pd.concat(scopes),current_cash,
                          "N3_BOTH_INV","N3_INV")
pd.concat([baseline,active]).to_csv(out/"Surplus_Attribution.csv",index=False)
pd.concat([baseline_s,active_s]).to_csv(out/"Fiscal_Effect_By_Scope.csv",index=False)

# Derive missing fixed comparators only for the effect table, using the
# fixed GDP-price convention and the retained nominal consumption field.
x=annual.set_index(["series","year"]).copy()
legacy_rows = x.origin.ne("INVESTMENT_PRICE_PROXY")
core_price = x.gdp_nominal/x.real_gdp
x.loc[legacy_rows,"capital_conversion_price"] = x.capital_conversion_price.fillna(core_price)
x.loc[legacy_rows,"hh_consumption_nominal"] = x.hh_consumption_nominal.fillna(x.cash_delivery_household_consumption)
x.loc[legacy_rows,"hh_consumption_real_gdp_price_proxy"] = x.hh_consumption_real_gdp_price_proxy.fillna(
    x.hh_consumption_nominal/core_price)
x.loc[legacy_rows,"investment_nominal"] = x.investment_nominal.fillna(x.formation_real*x.capital_conversion_price)
comparisons = {**cases,"N3_BOTH_INV minus N3_INV":"N3_INV"}
measures = """real_gdp gdp_nominal capital_conversion_price formation_real capital_close
  hh_consumption_nominal hh_consumption_real_gdp_price_proxy nominal_tax gg_pb gg_debt uncovered_need
  surplus_unallocated local_surplus_memo investment_nominal""".split()
effects, cumulative, price_effects = [], [], []
for label_name, reference in comparisons.items():
    case = label_name.split(" minus ")[0]
    if case not in x.index.get_level_values(0):
        continue
    diff = (x.loc[case,measures]-x.loc[reference,measures]).reset_index()
    effects.append(diff.assign(series=label_name,comparator=reference))
    flows=[k for k in measures if k not in ("capital_conversion_price","capital_close","gg_debt","local_surplus_memo")]
    cumulative.append(dict(series=label_name,comparator=reference,
                           **diff.loc[diff.year.gt(2026),flows].sum(min_count=29).to_dict()))
    for year, a in x.loc[case].iterrows():
        b=x.loc[(reference,year)]
        decomposition=formation_effects(a.investment_nominal,a.capital_conversion_price,
                                        b.investment_nominal,b.capital_conversion_price)
        if decomposition:
            price_effects.append(dict(series=label_name,comparator=reference,year=year,**decomposition))
pd.concat(effects).to_csv(out/"Effects_Annual.csv",index=False)
pd.DataFrame(cumulative).to_csv(out/"Effects_Cumulative.csv",index=False)
pd.DataFrame(price_effects).to_csv(out/"Price_Volume.csv",index=False)

html=(fixed/"Comparison_Standalone.html").read_text()
old_fields=json.loads(re.search(r"const data=(.*?);\n",html)[1])[0]
fields=list(dict.fromkeys([*old_fields,"investment_price","firm_real_formation","firm_real_financed",
                            "replacement","expansion","shortfall","local_surplus_memo","gov_deposit_close"]))
payload=annual[fields].to_json(orient="values",double_precision=15,force_ascii=False)
keys=json.dumps(fields,ensure_ascii=False)
inline="const data="+payload+".map(row=>Object.fromEntries("+keys+".map((key,i)=>[key,row[i]])));\n"
html,n=re.subn(r"const data=.*?;\n",lambda _:inline,html,count=1)
assert n==1
html=re.sub(r"<header>.*?</header>", """<header><h1>SPE 投資財価格・投資判断・財政余剰</h1>
<p>2026–2055年、C−0.5%平時。固定27系列と投資財価格診断。経済全体のSNA投資財価格を代理に使用し、余剰は用途変更なしのメモ残高として表示。</p>
<p>金額は兆円。消費の実質値はGDPデフレーターによる代理換算。欠損は「—」。</p></header>""",html,count=1,flags=re.DOTALL)
html=html.replace("data.find(r=>r.origin==='COUNTERFACTUAL')","data.find(r=>r.origin==='INVESTMENT_PRICE_PROXY')")
html=html.replace("const names={","const names={investment_price:'投資財価格・SNA代理',firm_real_formation:'企業の実質形成',firm_real_financed:'企業の資金制約後の実質注文',replacement:'総形成の更新充足',expansion:'総形成の拡張',shortfall:'更新不足',local_surplus_memo:'地方余剰メモ累計',gov_deposit_close:'政府預金期末残高',")
assert not re.search(r'<(?:script|img)[^>]+src=|<link\b',html)
pd.testing.assert_frame_equal(pd.DataFrame(json.loads(payload),columns=fields).fillna(float("nan")),back[fields],
                              check_dtype=False,atol=1e-12,rtol=1e-12)
(out/"Comparison_Standalone.html").write_text(html)

left = runs/"N3_BOTH_INV"
right = runs/"N3_BOTH_REPEAT"
report=[]
for name in sorted({p.name for p in left.glob("*.csv")}|{p.name for p in right.glob("*.csv")}):
    hashes=[hashlib.sha256((path/name).read_bytes()).hexdigest() if (path/name).exists() else None
            for path in (left,right)]
    report.append(dict(file=name,original_sha256=hashes[0],repeat_sha256=hashes[1],match=hashes[0]==hashes[1]))
pd.DataFrame(report).to_csv(out/"Repeat_Identity.csv",index=False)
receipts = pd.read_csv(fixed/"Native_Source_Receipts.csv").query("series=='SQ_PERSONAL'")
off_bytes=[]
for row in receipts.itertuples():
    native=(runs/"SQ_OFF"/row.source).read_bytes()
    digest=hashlib.sha256(native).hexdigest()
    off_bytes.append(dict(file=row.source,fixed_bytes=row.bytes,actual_bytes=len(native),
                          fixed_sha256=row.sha256,actual_sha256=digest,
                          match=len(native)==row.bytes and digest==row.sha256))
pd.DataFrame(off_bytes).to_csv(out/"OFF_Identity.csv",index=False)
print("OFF exact",sum(row["match"] for row in off_bytes),"/",len(off_bytes))
off=read("SQ_OFF","Kernel_ON_Annual").set_index("year")
off_ref=x.loc["SQ_PERSONAL"]
for column in ("real_gdp","gdp_nominal","capacity","formation_real","capital_close","HH_cash_resource","gg_pb","gg_debt"):
    agreed=off_ref[column].dropna()
    check("SQ_OFF","fixed annual "+column,off.loc[agreed.index,column]-agreed)
result=pd.DataFrame(checks)
result.to_csv(out/"Checks.csv",index=False)
print("HTML/CSV",len(annual),"rows.","Annual tests",int(result.passed.sum()),"/",len(result))
print(result[~result.passed].to_string(index=False))
print("Repeat exact",sum(x["match"] for x in report),"/",len(report))
