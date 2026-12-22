"""Collect accepted native results, reconcile each stock, and extend the fixed UI."""
from ast import literal_eval
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

import numpy as np
import pandas as pd

fixed, runs, prior, claude, out = map(Path, sys.argv[1:])
def read(path):
    return pd.read_csv(path, float_precision="round_trip", low_memory=False)

legacy=read(fixed/"Annual.csv")
assert len(legacy)==2610 and legacy.series.nunique()==87
keys=["series","year"]
frames=[legacy]
scope_frames=[]
checks=[]
completion=[]


def check(label, item, residual, tol=1e-8):
    x=np.abs(np.asarray(residual, dtype=float))
    checks.append(dict(series=label,check=item,count=x.size,maximum=x.max() if x.size else None,
                       tolerance=tol,passed=bool(x.size and np.isfinite(x).all() and x.max()<=tol)))


for mode in ("ON1","ON2"):
    for policy in ("SQ","F","N3","N3_BOTH"):
        label=f"CAP_{mode}_{policy}_ANCHOR"
        control=f"BI_R0_{policy}_ANCHOR"
        folder=runs/label
        if not (folder/"Kernel_ON_Annual.csv").is_file():
            completion.append(dict(series=label,years=0,status="STOP"))
            continue
        a=read(folder/"Kernel_ON_Annual.csv").set_index("year")
        completion.append(dict(series=label,years=len(a),status="COMPLETE" if len(a)==30 else "PARTIAL"))
        if not a.index.tolist()==list(range(2026,2056)):
            continue
        x=a.loc[2027:]
        book=read(folder/"Native_Government_Scopes.csv").groupby("year")
        fields=["debt_open","debt_close","net_issuance","net_redemption","pb","interest_paid","interest_received",
                "primary_expenditure","primary_revenue","asset_drawdown","asset_acquisition","funding_uncovered","surplus_unallocated"]
        assert book.scope.nunique().eq(3).all()
        budget=book[fields].sum(min_count=3).rename(columns={"funding_uncovered":"uncovered_need",
                                                           "surplus_unallocated":"unallocated_cash"})
        check(label,"debt stock bridge",budget.debt_close-budget.debt_open-budget.net_issuance+budget.net_redemption)
        funding=(budget.debt_close-budget.debt_open+budget.pb-budget.interest_paid+budget.interest_received
                 +budget.asset_drawdown-budget.asset_acquisition+budget.uncovered_need-budget.unallocated_cash)
        check(label,"debt funding bridge",funding)
        check(label,"debt published",budget.debt_close-x.gg_debt)
        check(label,"2026 GDP anchor",a.loc[2026,["real_gdp","gdp_nominal"]].to_numpy(float)-[580.,600.],0.)
        check(label,"K0 anchor",a.at[2026,"capital_close"]-x.capital_scope_opening_reference)
        check(label,"K carry",a.capital_open.iloc[1:].to_numpy()-a.capital_close.iloc[:-1].to_numpy())
        check(label,"K stock transition",x.capital_close-x.capital_open+x.depreciation_real-x.formation_real+x.b10_damage-x.b10_repair)
        check(label,"depreciation matching",x.depreciation_real-x.capital_scope_depreciation_rate*x.capital_open)
        check(label,"same price component sum",x.capital_formation_gross_real-x[
            ["capital_housing_real","capital_firm_real","capital_government_real","capital_npish_real"]].sum(axis=1))
        check(label,"firm replacement plus expansion",x.capital_firm_real-x.capital_firm_replacement_real-x.capital_firm_expansion_real)
        check(label,"physical formation boundary",x.formation_real-x.capital_formation_gross_real
              +(x.capital_housing_real if mode=="ON2" else 0))
        check(label,"same native price",x.capital_price-read(folder/"Investment_Price_Annual.csv").set_index("year").investment_price)
        capacity=580*x.b10_technology*x.b10_disruption*((x.capital_open-x.b10_damage)/x.capital_scope_opening_reference)**.35*x.b10_labor_index**.65
        check(label,"capacity identity",capacity-x.capacity)
        check(label,"GDP min identity",np.minimum(x.capacity,x.desired_real)-x.real_gdp)
        iterations=read(folder/"Iterations.csv").groupby("year").tail(1)
        check(label,"fixed point convergence",iterations.residual_vector.map(lambda z:max(map(abs,literal_eval(z)))))
        check(label,"price identity",iterations.price_identity_residual,1e-12)
        check(label,"cash financing iteration",iterations.cash_fiscal_delta)
        rep=read(folder/"Financial_Reproduction.csv")
        check(label,"deposit conservation",rep.deposit_roll_residual)
        check(label,"reserve conservation",rep.reserve_roll_residual)
        for key in ("deposits","reserves","equity","insurer_custody"):
            check(label,key+" carry",rep[key+"_open"].iloc[1:].to_numpy()-rep[key+"_close"].iloc[:-1].to_numpy())
        credit=read(folder/"Credit_Annual.csv").query("year > 2026")
        check(label,"equity conservation",credit.equity_open+credit.retention_for_equity-credit.provision-credit.equity_close)
        bs=read(folder/"Balance_Sheets.csv")
        for inst in ("DEP","LOAN","BOND","FUND"):
            total=bs[bs.instrument.eq(inst)].groupby("year")[["close_asset","close_liability"]].sum()
            check(label,"counterpart "+inst,total.close_asset-total.close_liability)
        boj=read(folder/"BOJ_Annual.csv")
        check(label,"BOJ reserves and underwriting",boj[["new_reserves","automatic_underwriting"]].values,0.)
        cash=read(folder/"Native_Government_Cash.csv")
        cash=cash[cash.account.isin(["GOV_CENTRAL_LOCAL_POOL","SOCIAL_SECURITY"])]
        g=cash.groupby("year")
        check(label,"government cash identity",cash.cash_identity)
        market=read(folder/"Underwriting_Accepted.csv").set_index("year")
        check(label,"market placement",market.settled-market[["fin_actual","hh_actual","nfc_actual","ins_actual"]].sum(axis=1))
        trade=read(folder/"Trade_Invoices.csv")
        assert not trade.invoice_id.duplicated().any(), label
        check(label,"invoices settlement split",trade.order-trade.cash-trade.credit-trade.undelivered)
        check(label,"potential demand identity",x.desired_real-(x.cash_delivery_gdp_expenditure
             +(1-x.capital_import_share)*x[["capital_unrealised_hh_consumption",
               "capital_unrealised_hh_investment","capital_unrealised_firm_investment"]].sum(axis=1))/x.defl)

        columns=[k for k in a if k in legacy or k.startswith("capital_")]
        row=a[columns].copy()
        row["public_cash_current_out"]=g.current_disbursements.sum(min_count=2)
        row["public_payables_close"]=g.payables_close.sum(min_count=2)
        row["government_consumption_nominal"]=(a.G_cash+a.G_noncash_cfc).where(a.index>2026)
        row["service_output_cost_nominal"]=a.gov_output_cost.where(a.index>2026)
        row["public_investment_nominal"]=a.capital_government_real*a.capital_price
        row["public_investment_order_nominal"]=a.I_gg.where(a.index>2026)
        row["hh_disposable_real_2026"]=a.HH_disposable/a.defl*(600/580)
        row["hh_cash_consumption_real_2026"]=a.cash_delivery_household_consumption/a.defl*(600/580)
        row["gdp_price_index_2026_100"]=100*a.defl/(600/580)
        row["purchasing_power_index_2026_100"]=100*(600/580)/a.defl
        row["market_settled"]=market.settled
        row["market_unraised"]=market.unraised
        row["market_offer"]=market.offer
        row["market_frame"]=market.frame
        row["market_net_need"]=market.net_need
        row["market_above_frame"]=market.above_frame
        row["gdp_constraint"]=pd.Series(np.where(x.desired_real>=x.capacity,"CAPACITY","DEMAND"),index=x.index)
        row["demand_excess_real"]=(x.desired_real-x.capacity).clip(lower=0)
        row["capacity_slack_real"]=(x.capacity-x.desired_real).clip(lower=0)
        row["debt_bridge_residual"]=budget.debt_close-budget.debt_open-budget.net_issuance+budget.net_redemption
        row["debt_funding_bridge_residual"]=funding
        row["uncovered_need"]=budget.uncovered_need
        row=row.join(budget.add_prefix("fiscal_"))
        row["capital_scope"]=mode
        row["capital_npish_nonhousing_identified"]=np.nan
        row["capital_housing_scope_rule"]="ALL_ASSETS" if mode=="ON1" else "EXCLUDE_HH_DWELLINGS_RETAIN_UNCLASSIFIED_NPISH"
        rows=row.reset_index().assign(series=label,comparator=control,origin="CAPITAL_SCOPE_NATIVE")
        frames.append(rows)
        scope_frames.append(rows)

out.mkdir(exist_ok=True,parents=True)
pd.DataFrame(completion).to_csv(out/"Completion.csv",index=False)
assert len(scope_frames), "No full native ON run"
new=pd.concat(scope_frames,ignore_index=True)
new.to_csv(out/"Native_Annual.csv",index=False)
annual=pd.concat(frames,ignore_index=True)
assert annual.groupby("series").size().eq(30).all() and not annual.duplicated(keys).any()
annual.to_csv(out/"Annual.csv",index=False)
back=read(out/"Annual.csv")
pd.testing.assert_frame_equal(back.iloc[:len(legacy)][legacy.columns],legacy,check_exact=True,check_dtype=False)
pd.testing.assert_frame_equal(back,annual,check_exact=True,check_dtype=False)

fields=["real_gdp","gdp_nominal","capacity","desired_real","formation_real","capital_close",
        "HH_disposable","cash_delivery_household_consumption","hh_disposable_real_2026","hh_cash_consumption_real_2026",
        "I_firm","nominal_tax","gg_pb","gg_debt","fiscal_uncovered_need","public_cash_current_out","public_payables_close",
        "government_consumption_nominal","public_investment_nominal"]
index=back.set_index(keys)
comparison=[]
for label in new.series.unique():
    row=index.loc[label]
    bases={"OFF":row.comparator.iloc[0],"SAME_SCOPE_SQ":f"CAP_{label.split('_')[1]}_SQ_ANCHOR"}
    for kind, base in bases.items():
        if base in back.series.unique():
            compared=(row[fields]-index.loc[base,fields]).reset_index()
            compared=compared.assign(series=label,comparator=base,comparison=kind)
            comparison.append(compared)
delta=pd.concat(comparison,ignore_index=True)
delta.to_csv(out/"Differences_Annual.csv",index=False)
delta[delta.year.isin([2026,2035,2045,2055])].to_csv(out/"Differences_Key_Years.csv",index=False)
static=read(claude/"Capital_Scope_Rederivation.csv").set_index(keys)
static_rows=[]
for label in new.series.unique():
    a=index.loc[label].loc[2027:]
    base=a.comparator.iloc[0]
    expected=static.loc[base]
    column="dlnC_all_vs_run" if "_ON1_" in label else "dlnC_flowonly_vs_run"
    of=index.loc[base]
    actual=np.log(a.capacity/of.loc[a.index,"capacity"])
    static_rows.append(pd.DataFrame(dict(year=a.index,series=label,off=base,actual_log_capacity_ratio=actual,
                         static_log_capacity_ratio=expected[column],difference=actual-expected[column])).reset_index(drop=True))
pd.concat(static_rows).to_csv(out/"Static_vs_Native.csv",index=False)

replays=[]
for label, aa, bb in (("OFF",runs/"CAP_OFF_REPEAT",prior/"BI_R0_SQ_ANCHOR"),
                       ("ON1",runs/"CAP_ON1_REPEAT",runs/"CAP_ON1_SQ_ANCHOR"),
                       ("ON1_2041",runs/"CAP_ON1_N3_BOTH_REPEAT",runs/"CAP_ON1_N3_BOTH_ANCHOR")):
    if not (aa/"Kernel_ON_Annual.csv").is_file() or not (bb/"Kernel_ON_Annual.csv").is_file():
        continue
    for name in sorted({p.name for directory in (aa,bb) for p in directory.glob("*.csv")}):
        h=[sha256((directory/name).read_bytes()).hexdigest() if (directory/name).is_file() else None for directory in (aa,bb)]
        replays.append(dict(case=label,file=name,replay_sha256=h[0],reference_sha256=h[1],match=h[0] is not None and h[0]==h[1]))
pd.DataFrame(replays).to_csv(out/"Replay_Identity.csv",index=False)
pd.DataFrame(checks).to_csv(out/"Checks.csv",index=False)
html=(fixed/"Comparison_Standalone.html").read_text()
original_fields=json.loads(re.search(r"Object\.fromEntries\((\[.*?\])\.map",html)[1])
extra={"capital_scope":"資本対象範囲","capital_formation_gross_real":"総実現形成","capital_housing_real":"住宅実現形成",
       "capital_government_real":"政府実現形成","capital_npish_real":"NPISH実現形成・資産内訳未同定",
       "capital_firm_real":"企業実現形成","capital_firm_replacement_real":"企業維持更新・優先配分代理",
       "capital_firm_expansion_real":"企業拡張・優先配分代理","formation_real":"供給能力用資本に算入した形成",
       "capital_open":"供給能力用期首K","capital_close":"供給能力用期末K","depreciation_real":"供給能力用減耗",
       "capital_unrealised_hh_consumption":"家計消費未実現注文","capital_unrealised_hh_investment":"家計投資未実現注文",
       "capital_unrealised_firm_investment":"企業投資未実現注文","capital_import_share":"輸入比率",
       "b10_skill_factor":"技能係数"}
for name in fields:
    for kind in ("OFF","SAME_SCOPE_SQ"):
        c=kind+"_delta_"+name
        extra[c]=("固定R0差｜" if kind=="OFF" else "同範囲SQ差｜")+name
        selected=delta[delta.comparison.eq(kind)].set_index(keys)
        back[c]=selected[name].reindex(pd.MultiIndex.from_frame(back[keys])).to_numpy()
html_fields=list(dict.fromkeys(original_fields+list(extra)))
payload=json.dumps([[None if pd.isna(v) else v for v in row] for row in
                   back[html_fields].itertuples(index=False,name=None)],ensure_ascii=False,allow_nan=False,separators=(",",":")).replace("<",r"\u003c")
pd.testing.assert_frame_equal(pd.DataFrame(json.loads(payload),columns=html_fields),back[html_fields],check_exact=True,check_dtype=False)
html,n=re.subn(r"const data=.*?;\n",lambda _:f"const data={payload}.map(row=>Object.fromEntries({json.dumps(html_fields)}.map((key,i)=>[key,row[i]])));\n",html,count=1)
assert n==1
html=re.sub(r"<header>.*?</header>",f"<header><h1>SPE 資本ストックと実現資本形成の対象範囲</h1><p>{back.series.nunique()}系列・{len(back):,}年次。ON1は全資産、ON2は住宅形成を除外し、資産内訳が不明のNPISH総額を暫定保持する代理条件。家計実質値はGDPデフレータ代理。金額は兆円。</p></header>",html,count=1,flags=re.S)
html=html.replace("==='R0_NATIVE'","==='CAPITAL_SCOPE_NATIVE'")
html=html.replace("const names={","const names="+json.dumps(extra,ensure_ascii=False)[:-1]+",")
(out/"Comparison_Standalone.html").write_text(html)
assert all(x["passed"] for x in checks), [x for x in checks if not x["passed"]]
assert {x["case"] for x in replays}=={"OFF","ON1","ON1_2041"} and all(x["match"] for x in replays), [x for x in replays if not x["match"]]
print(f"{back.series.nunique()} series / {len(back)} annual rows; {len(checks)} quantitative checks; {len(replays)} byte identities")
