"""Construct the accounting bridges directly from committed native run tables."""
import ast
import hashlib
import json
from pathlib import Path
import re
import sys

import pandas as pd

prior, runs, fixed, out = map(Path,sys.argv[1:])
refs = dict(SQ_PERSONAL="SQ_PERSONAL_retry",N3_PERSONAL="N3_PERSONAL",
            N3_BOTH="N3_BOTH_retry",N3_COEXIST="N3_COEXIST")
diagnostics = ("CF1","CF2_25","CF2_50","CF2_75","CF3")
old = pd.read_csv(fixed/"Annual.csv",float_precision="round_trip")
assert len(old)==660 and old.series.nunique()==22
indices = old.set_index(["series","year"])
base_tax = pd.read_csv(prior/"N3_PERSONAL/Personal_Tax.csv").set_index("year")
base_annual = pd.read_csv(prior/"N3_PERSONAL/Kernel_ON_Annual.csv").set_index("year")
base_review = pd.read_csv(prior/"N3_PERSONAL/Policy_Tax.csv").set_index("year")
sources, checks, rows, fiscal_rows, demand_rows, effects, case_status, reviews, scopes, price_bridges = (
    [] for _ in range(10))


def check(case,name,values,tolerance=1e-8):
    v = pd.Series(values).dropna()
    err = v.abs().max() if len(v) else float("nan")
    checks.append(dict(series=case,check=name,max_abs=err,tolerance=tolerance,passed=err<=tolerance))


def record(frame, case):
    return frame.assign(series=case).reset_index()


for case in (*refs,*diagnostics):
    root=prior/refs[case] if case in refs else runs/case
    if not (root/"Kernel_ON_Annual.csv").exists():
        case_status.append(dict(series=case,last_committed=None,status="NO_ANNUAL"))
        continue

    def read(name,index=True):
        p=root/(name+".csv")
        data=p.read_bytes()
        sources.append(dict(series=case,source=str(p.relative_to(root)),bytes=len(data),sha256=hashlib.sha256(data).hexdigest()))
        f=pd.read_csv(p)
        return f.set_index("year") if index else f

    a=read("Kernel_ON_Annual")
    t=read("Personal_Tax")
    vat=read("Policy_Tax")
    assert list(a.index)==list(range(2026,int(a.index.max())+1))
    case_status.append(dict(series=case,last_committed=a.index.max(),status="COMPLETE" if len(a)==30 else "PARTIAL"))
    if case in refs:
        for col in ("gdp_nominal","real_gdp","capacity","formation_real","HH_cash_resource","gg_pb","gg_debt"):
            check(case,"fixed Work "+col,a[col]-indices.loc[case,col],1e-9)
    check(case,"2026 anchors",[a.at[2026,"gdp_nominal"]-600.,a.at[2026,"real_gdp"]-580.],0.)
    check(case,"capital roll",a.capital_open-a.depreciation_real+a.formation_real-a.capital_close)
    check(case,"capacity ceiling",(a.real_gdp-a.capacity).clip(lower=0))
    check(case,"nominal GDP price",a.gdp_nominal-a.real_gdp*a.defl)
    check(case,"native expenditure",a.cash_delivery_gdp_expenditure-a.gdp_nominal)
    j=read("accounting_journal",False).query('year>2026 and sector!="SS"')
    cash=read("Cash_Annual")
    delta=pd.Series([cash.at[y,"dep_"+s]-cash.at[y-1,"dep_"+s] for y,s in zip(j.year,j.sector)], index=j.index)
    check(case,"cash bridge",delta-j.cash_net-j.repayment_net-j.financing_net,1e-6)
    b=read("Iterations",False).groupby("year").tail(1).set_index("year").reindex(a.index)
    check(case,"accepted convergence",b.residual_vector.dropna().map(lambda x:max(map(abs,ast.literal_eval(x)))))
    check(case,"accepted cash convergence",b.cash_fiscal_delta)
    check(case,"accepted price convergence",b.price_identity_residual,1e-12)

    f=read("Kernel_ON_Fiscal",False).query("year > 2026").copy()
    s=f[f.scope.ne("GENERAL_GOVERNMENT")].copy().set_index("year")
    s["surplus_unallocated"]=s.unallocated_cash.clip(lower=0)
    s["funding_uncovered"]=(-s.unallocated_cash).clip(lower=0)
    s["debt_change"]=s.debt_close-s.debt_open
    s["net_interest"]=s.interest_paid-s.interest_received
    s["stock_error"]=s.debt_change-s.net_issuance+s.net_redemption
    s["funding_calc"]=-s.pb+s.net_interest-s.asset_drawdown+s.asset_acquisition+s.surplus_unallocated-s.funding_uncovered
    s["funding_error"]=s.debt_change-s.funding_calc
    check(case,"debt change issuance less redemptions",s.stock_error)
    check(case,"signed fiscal cash allocation",s.funding_error)
    check(case,"uncovered definition",s.funding_uncovered-s.uncovered_need)
    fiscal=s.groupby("year").sum(numeric_only=True)
    g=f[f.scope.eq("GENERAL_GOVERNMENT")].set_index("year")
    for key in ("pb","tax","debt_close","uncovered_need"):
        check(case,"consolidation "+key,fiscal[key]-g[key])
    for key in ("primary_revenue","primary_expenditure"):
        fiscal[key]=g[key]
    check(case,"PB income less outlays",g.primary_revenue-g.primary_expenditure-g.pb)
    comp=read("Fiscal_Source_Components",False)
    comp["other_financed_receipt"]=(-comp.other_nonfinancial).clip(lower=0)
    comp["other_nonfinancial_outlay"]=comp.other_nonfinancial.clip(lower=0)
    comp=comp.groupby("year").sum(numeric_only=True)
    fields=("income_tax consumption_tax corporate_tax other_tax social_contributions other_revenue "
            "pension medical care other_benefits payroll supplies depreciation net_fixed_capital "
            "other_financed_receipt other_nonfinancial_outlay other_expense transfer_in_balanced transfer_out").split()
    fiscal=fiscal.join(comp[fields])
    cb=read("BOJ_Annual")
    fiscal["cb_treasury_receipt"]=cb.treasury_posted
    fiscal["internal_transfer_net"]=fiscal.transfer_in_balanced-fiscal.transfer_out
    fiscal["social_outlays"]=fiscal[["pension","medical","care","other_benefits"]].sum(axis=1)
    fiscal["capital_outlays_gross"]=fiscal.depreciation+fiscal.net_fixed_capital
    fiscal["current_other_outlays"]=fiscal[["payroll","supplies","other_nonfinancial_outlay","other_expense"]].sum(axis=1)
    fiscal["non_tax_receipts"]=fiscal[["social_contributions","other_revenue","cb_treasury_receipt",
                                       "other_financed_receipt","internal_transfer_net"]].sum(axis=1)
    check(case,"disjoint primary outlay components",g.primary_expenditure-fiscal.social_outlays-
          fiscal.capital_outlays_gross-fiscal.current_other_outlays)
    check(case,"non-tax receipts components",g.primary_revenue-g.tax-fiscal.non_tax_receipts)
    market=read("Government_Market")
    fiscal=fiscal.join(market[["settled","offer","unraised","above_frame","gross_refinancing"]])
    fiscal["gross_issuance_observed"]=float("nan")
    fiscal["gross_redemption_observed"]=float("nan")
    fiscal["gross_refinancing_observed"]=float("nan")
    check(case,"market settlement vs central net issue",market.settled-s[s.scope.eq("CENTRAL")].net_issuance)
    fiscal["cum_uncovered_need"]=fiscal.funding_uncovered.cumsum()
    fiscal["cum_pb"]=fiscal.pb.cumsum()
    fiscal["cum_unallocated_surplus"]=fiscal.surplus_unallocated.cumsum()
    fcols=("pb tax primary_revenue primary_expenditure income_tax consumption_tax corporate_tax other_tax "
          "social_contributions other_revenue cb_treasury_receipt other_financed_receipt internal_transfer_net "
          "non_tax_receipts pension medical care other_benefits social_outlays payroll supplies depreciation "
          "net_fixed_capital capital_outlays_gross current_other_outlays other_expense other_nonfinancial_outlay "
          "interest_paid interest_received net_interest debt_open debt_close debt_change net_issuance net_redemption "
          "net_financing asset_drawdown asset_acquisition unallocated_cash surplus_unallocated funding_uncovered "
          "cum_uncovered_need cum_pb cum_unallocated_surplus stock_error funding_error offer settled unraised "
          "above_frame gross_refinancing gross_issuance_observed gross_redemption_observed gross_refinancing_observed").split()
    fiscal_rows.append(record(fiscal[fcols],case))
    scopes.append(record(s[["scope","pb","interest_paid","interest_received","net_issuance","net_redemption",
                            "debt_open","debt_close","debt_change","unallocated_cash","surplus_unallocated",
                            "funding_uncovered","asset_drawdown","asset_acquisition","funding_error"]],case))

    trade=read("Trade_Invoices",False)
    check(case,"order split",trade.order-trade.cash-trade.credit-trade.undelivered)
    capex=trade[trade.item.str.startswith("capex_purchase")].copy()
    capex["cut"]=capex.identified_unfulfilled+capex.supply_short
    public_capex_cut=capex[capex.payer.eq("GOV")].groupby("year").cut.sum().reindex(a.index,fill_value=0.)
    d=a[["gdp_nominal","real_gdp","capacity","desired_real","defl","capital_open","capital_close","formation_real","depreciation_real",
         "HH_cash_resource","HH_disposable","DEP_HH","LOAN_L_HH","AP_HH","HH_native_unmet",
         "D_nfc_investment_budget","HH_native_draw_investable","HH_native_draw_precaution",
         "HH_native_draw_living","HH_native_draw_bond","cash_delivery_unpaid_domestic_orders"]].copy()
    d["hh_deposits_change"]=d.DEP_HH.diff()
    d["hh_loans_change"]=d.LOAN_L_HH.diff()
    d["branch"]=b.branch
    d["supply_slack"]=a.capacity-a.real_gdp
    d["hh_consumption_nominal"]=a.cash_delivery_household_consumption
    d["npish_consumption_nominal"]=a.C_npish
    d["government_consumption_nominal"]=a.G_cash+a.G_noncash_cfc
    d["public_investment_nominal"]=a.I_gg-public_capex_cut
    d["investment_nominal"]=(a.HH_housing_inv+a.I_firm+a.I_gg+a.I_npish)-a.cash_delivery_unpaid_capital_orders
    d["private_investment_nominal"]=d.investment_nominal-d.public_investment_nominal
    firm_cut=capex[capex.payer.isin(["NFC","FIN"])].groupby("year").cut.sum()
    d["firm_delivered_nominal"]=a.I_firm-firm_cut.reindex(a.index,fill_value=0.)
    d["exports_nominal"],d["imports_nominal"]=a.X,a.M
    d["net_exports_nominal"]=a.X-a.M
    d["inventories_nominal"]=float("nan")
    d["inventory_real"]=float("nan")
    d["consumer_price_index"]=float("nan")
    d["producer_investment_price_index"]=float("nan")
    for name in ("hh_consumption","npish_consumption","government_consumption","public_investment","private_investment","net_exports","firm_delivered"):
        d[name+"_real_gdp_price_proxy"]=d[name+"_nominal"]/a.defl
    d["hh_cash_real_gdp_price_proxy"]=a.HH_cash_resource/a.defl
    d["capital_conversion_price"]=a.defl
    d["expenditure_delivery_adjustment"]=-(a.cash_delivery_unpaid_domestic_orders-
        a.cash_delivery_unpaid_household_orders-a.cash_delivery_unpaid_capital_orders)
    pieces=["hh_consumption_nominal","npish_consumption_nominal","government_consumption_nominal","investment_nominal",
            "net_exports_nominal","expenditure_delivery_adjustment"]
    check(case,"expenditure components",d[pieces].sum(axis=1,min_count=len(pieces))-a.cash_delivery_gdp_expenditure)
    source_tax=read("Tax_Sources",False)
    f_tax=source_tax.groupby(["year","source"]).accrued.sum().unstack()
    d["production_taxes_less_subsidies"]=f_tax.consumption_tax+f_tax.other_production_tax-f_tax.production_subsidies
    d["gdp_income_side"]=a.comp_total+a.os_total+a.cfc_model_nominal+d.production_taxes_less_subsidies
    check(case,"native income identity",(d.gdp_income_side-a.gdp_nominal).iloc[1:])
    cf=read("Transmission_Diagnostic") if case in diagnostics else None
    if cf is not None:
        d["capital_conversion_price"]=cf.investment_price
        d["capital_valuation_difference"]=cf.capital_valuation_difference
        check(case,"CF delivered nominal invariant",cf.investment_nominal-d.investment_nominal)
    check(case,"nominal delivered / capital conversion",d.investment_nominal/d.capital_conversion_price-d.formation_real)
    if case=="CF1":
        check(case,"CF1 fixed investment price",cf.investment_price-base_annual.defl)
    if case=="CF3":
        for col in ("rate_standard","rate_food"):
            check(case,"CF3 fixed "+col,vat[col]-base_review[col],0.)
        assert vat.n3_queue.eq(base_review.n3_queue).all()
    d["vat_merchant_factor"]=vat.price_factor
    d["personal_tax_accrued"]=t.accrued
    d["personal_tax_cash"]=t.cash
    d["personal_tax_unpaid"]=t.unpaid
    if case.startswith("N3") or case in diagnostics:
        addback=1. if case=="N3_COEXIST" else (float(cf.addback.iloc[0]) if cf is not None else 0.)
        if case!="N3_PERSONAL":
            static=(.30*base_tax.base_WAGE+.20*base_tax.base_FIN-(1-addback)*
                    (base_tax.base_WAGE+base_tax.base_FIN)*base_tax.effective)*t.transition
            d["static_personal_tax_delta"]=static
            d["endogenous_base_feedback"]=t.accrued-base_tax.accrued-static
            check(case,"no double count personal tax",t.accrued-(t.common-t.displaced+t.n3_WAGE+t.n3_BUSINESS+t.n3_FIN))
    real_cash = base_annual.HH_cash_resource/base_annual.defl if case=="CF3" else a.HH_cash_resource/a.defl
    review=vat[["rate_standard","rate_food","n3_planned","n3_reason","n3_prior_growth","n3_queue"]].copy()
    review["actual_input_year_minus_1"]=real_cash.shift(1)
    review["actual_input_year_minus_3"]=real_cash.shift(3)
    review["actual_input_deflator_year_minus_1"]=(base_annual.defl if case=="CF3" else a.defl).shift(1)
    review["actual_input_deflator_year_minus_3"]=(base_annual.defl if case=="CF3" else a.defl).shift(3)
    if cf is not None:
        review["local_review_growth"]=cf.local_review_growth
        review["local_review_reason"]=cf.local_review_reason
    if case!="SQ_PERSONAL":
        implied=(review.actual_input_year_minus_1/review.actual_input_year_minus_3)**.5-1
        check(case,"VAT prior confirmed cash income review",review.n3_prior_growth-implied,1e-12)
    reviews.append(record(review,case))
    demand_rows.append(record(d,case))
    v=d.join(fiscal[["funding_uncovered","net_interest","debt_change","cum_uncovered_need","social_outlays",
                    "capital_outlays_gross","current_other_outlays","net_issuance","surplus_unallocated"]])
    v["comparator"]="N3_BOTH" if case in diagnostics else "N3_PERSONAL"
    v["origin"]="COUNTERFACTUAL" if case in diagnostics else "RETAINED_NATIVE"
    if case in diagnostics:
        v["income_tax_accrued"]=t.accrued
        v["income_tax_cash"]=t.cash
        v["income_tax_unpaid"]=t.unpaid
        v["income_tax_old_cash"]=t.old_cash
        v["uncovered_need"]=fiscal.funding_uncovered
        for key in ("gg_pb","gg_debt","HH_disposable","entrepreneurial_profit","I_firm","nominal_tax"):
            v[key]=a[key] if key in a else read("enterprise_profit",False).groupby("year").entrepreneurial_profit.sum()
        for key in ("rate_standard","rate_food"):
            v[key]=vat[key]
        v["cash_delivery_household_consumption"]=d.hh_consumption_nominal
    rows.append(record(v,case))

frames=pd.concat(rows,ignore_index=True)
extra=[k for k in frames.columns if k not in old and k not in ("origin",)]
extra_old=frames[frames.origin.eq("RETAINED_NATIVE")][["series","year",*extra]]
old=old.merge(extra_old,on=["series","year"],how="left",validate="one_to_one")
new=frames[frames.origin.eq("COUNTERFACTUAL")]
data=pd.concat([old,new],ignore_index=True)
assert not data.duplicated(["series","year"]).any()
data.to_csv(out/"Annual.csv",index=False)
fiscal=pd.concat(fiscal_rows,ignore_index=True)
fiscal.to_csv(out/"Fiscal_Bridge.csv",index=False)
pd.concat(scopes,ignore_index=True).to_csv(out/"Fiscal_Scopes.csv",index=False)
pd.concat(demand_rows,ignore_index=True).to_csv(out/"Demand_Supply.csv",index=False)
pd.concat(reviews,ignore_index=True).to_csv(out/"VAT_Review.csv",index=False)
pd.DataFrame(case_status).to_csv(out/"Completion.csv",index=False)
pd.DataFrame(sources).to_csv(out/"Native_Source_Receipts.csv",index=False)

fi=fiscal.set_index(["series","year"])
base=fi.loc["N3_PERSONAL"]
diff=(fi.loc["N3_BOTH"]-base).reset_index()
for col in ("pb","net_interest","funding_uncovered","surplus_unallocated","debt_change"):
    diff["cumulative_delta_"+col]=diff[col].cumsum()
diff.to_csv(out/"Fiscal_N3_BOTH_minus_PERSONAL.csv",index=False)
table=frames.set_index(["series","year"])
metrics=["real_gdp","gdp_nominal","hh_consumption_nominal","hh_consumption_real_gdp_price_proxy","HH_cash_resource",
         "DEP_HH","LOAN_L_HH","formation_real","capital_close","investment_nominal","capital_conversion_price",
         "personal_tax_accrued","personal_tax_cash","static_personal_tax_delta","endogenous_base_feedback",
         "funding_uncovered","net_interest","debt_change","net_issuance","surplus_unallocated","supply_slack"]
for case in table.index.get_level_values(0).unique():
    if case=="N3_PERSONAL":
        continue
    compare="N3_BOTH" if case in diagnostics else "N3_PERSONAL"
    f=table.loc[case,metrics]-table.loc[compare,metrics]
    effects.append(f.assign(series=case,comparator=compare).reset_index())
    p1=table.loc[case,"defl"]
    p0=table.loc[compare,"defl"]
    for nominal, volume in (("gdp_nominal","real_gdp"),
                            ("hh_consumption_nominal","hh_consumption_real_gdp_price_proxy")):
        y1,y0=table.loc[case,volume],table.loc[compare,volume]
        delta=table.loc[case,nominal]-table.loc[compare,nominal]
        price_bridge=pd.DataFrame(dict(nominal_delta=delta,volume_at_base_price=p0*(y1-y0),
             price_at_base_volume=y0*(p1-p0),interaction=(p1-p0)*(y1-y0)))
        price_bridge["residual"]=delta-price_bridge.iloc[:,1:].sum(axis=1,min_count=3)
        price_bridges.append(price_bridge.assign(series=case,comparator=compare,measure=nominal).reset_index())
pd.concat(effects,ignore_index=True).to_csv(out/"Effects_Annual.csv",index=False)
price_data=pd.concat(price_bridges,ignore_index=True)
price_data.to_csv(out/"Price_Volume.csv",index=False)
for case,sub in price_data.groupby("series"):
    check(case,"nominal price/volume decomposition",sub.residual)
branches=[]
for name in ("N3_BOTH","CF2_25","CF2_50","CF2_75","N3_COEXIST"):
    if name not in table.index.get_level_values(0):
        continue
    sample=table.loc[name]
    demand=sample.index[sample.branch.eq("DEMAND")].tolist()
    branches.append(dict(series=name,first_demand_year=demand[0] if demand else None,demand_years=len(demand),
                         year_last=sample.index.max()))
pd.DataFrame(branches).to_csv(out/"Branch_Transitions.csv",index=False)

# Preserve all prior visual fields, add numeric diagnostics, and compare the
# embedded rows to the actual published CSV, including NaN/null positions.
html=(fixed/"Comparison_Standalone.html").read_text()
show=list(dict.fromkeys([*json.loads(re.search(r"const data=(.*?);\n",html)[1])[0],
                         *metrics,"branch","defl","public_investment_nominal","government_consumption_nominal",
                         "net_exports_nominal","cum_uncovered_need","social_outlays",
                         "capital_outlays_gross","current_other_outlays","hh_deposits_change","origin"]))
payload=data[show].to_json(orient="records",double_precision=15,force_ascii=False)
html,n=re.subn(r"const data=.*?;\n",lambda _: "const data="+payload+";\n",html,count=1)
assert n==1
html,n=re.subn(r"<header>.*?</header>", """<header><h1>SPE 経済・財政の伝達経路</h1>
<p>2026–2055年、C−0.5%平時、C1。固定22系列と限定反実仮想。CF1は資本換算価格、CF3は消費税判定、CF2は併存追加比率を変更。</p>
<p>金額は兆円。家計消費・政府需要・純輸出の実質値はGDPデフレータでの代理換算。欠損は「—」。Android実機未確認。</p></header>""",html,count=1,flags=re.DOTALL)
assert n==1
html=html.replace("data.find(r=>r.origin.startsWith('NATIVE'))","data.find(r=>r.origin==='COUNTERFACTUAL')")
html=html.replace("data.find(r=>r.series===p).origin.startsWith('FIXED')",
                  "data.find(r=>r.series===p).origin!=='COUNTERFACTUAL'")
html=html.replace("const names={","const names={branch:'需要・供給枝',defl:'GDPデフレータ',capital_conversion_price:'資本形成換算価格',funding_uncovered:'未カバー資金需要',cum_uncovered_need:'累積未カバー資金需要',net_interest:'純利払い',net_issuance:'純発行',surplus_unallocated:'未配分余剰',hh_consumption_real_gdp_price_proxy:'家計消費・実質代理',government_consumption_nominal:'名目政府最終消費',DEP_HH:'家計預金残高',LOAN_L_HH:'家計借入残高',")
assert not re.search(r'<(?:script|img)[^>]+src=|<link\b',html)
readback=pd.read_csv(out/"Annual.csv",float_precision="round_trip")
embedded=pd.DataFrame(json.loads(payload)).fillna(float("nan"))
pd.testing.assert_frame_equal(embedded,readback[show],check_dtype=False,atol=1e-12,rtol=1e-12)
pd.testing.assert_frame_equal(readback.iloc[:660][indices.reset_index().columns],indices.reset_index(),
                              check_dtype=False,check_exact=True)
(out/"Comparison_Standalone.html").write_text(html)
print("HTML/CSV",len(data),"rows; prior 660 rows unchanged")
pd.DataFrame(checks).to_csv(out/"Checks.csv",index=False)
print("Checks",sum(c["passed"] for c in checks),"/",len(checks))
