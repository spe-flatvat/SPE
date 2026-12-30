"""Read accepted cases, close accounting identities, and build the comparison."""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

import pandas as pd

parser = argparse.ArgumentParser(description=__doc__)
for name in ("work", "baseline", "runtime", "timing", "output"):
    parser.add_argument(name, type=Path)
args = parser.parse_args()
sys.path.insert(0, str(args.work / "Code"))
from Results import check, enrich, table

dest = args.output
original = pd.read_csv(args.baseline / "Annual.csv")
keep = ("V1_", "V1EXT_", "SAFE_", "CLAUDE_", "JOIN_")
original = original.loc[original.case.str.startswith(keep)]
actual, audits, raw, periods = {}, [], [], []
keys = ("SQ", "F", "N3")

def write(df, name):
    df.to_csv(dest / name, index=False, float_format="%.12g")

def measure(path):
    a = enrich(path).copy()
    row = table(path, "ROW_Funding")
    credit = table(path, "Credit_Annual")
    for key in ("fx_face","fx_converted","row_fx_cash_close","row_fx_import_received","row_fx_imports_paid",
                "row_fx_cash_paid","coupon_paid","principal_paid","fin_issue","hh_issue","nfc_issue"):
        a[key] = row.get(key)
    for key in ("research_bank_issue", "research_writeoff_nfc"):
        a[key] = credit.get(key)
    result = check(path)
    e = table(path, "External_Finance_Annual")
    result["export_claim_roll_gap_max"] = (e.closing_export_claim-e.opening_export_claim-e.export_new_unpaid
                                        +e.export_old_recovery+e.export_assigned_face+row.issue+row.fx_converted_exports).abs().max()
    result["fx_cash_gap_max"] = (row.row_fx_cash_open-row.row_fx_cash_paid+row.row_fx_import_received-row.row_fx_cash_close).abs().max()
    result["fx_carry_gap_max"] = (row.row_fx_cash_close-row.row_fx_cash_open.shift(-1)).abs().max()
    fx = table(path, "ROW_Bonds").query("currency == 'FX'")
    result["fx_asset_gap_max"] = (fx.closing-fx.opening-fx.issue+fx.principal_paid).abs().max()
    result["fx_stock_gap_max"] = (fx.closing.groupby(level=0).sum()-row.fx_face).abs().max()
    result["issue_above_order_max"] = max((row[k+"_issue"]-row[k+"_bid"]).clip(lower=0).max() for k in ("hh","nfc","fin"))
    risk = table(path, "Risk_Events")
    k = table(path, "Kernel_ON_Annual")
    result["capital_roll_gap_max"] = (k.capital_close-k.capital_open+k.depreciation_real-k.formation_real
                                     +risk.applied_damage_real-risk.applied_repair_real).abs().max()
    result["accounting_pass"] = all(pd.notna(v) and abs(v)<=1e-8 for key,v in result.items() if key.endswith("_gap_max"))
    result["solver_pass"] = result["accepted_residual_max"]<=1e-8
    result["evaluations_total"] = len(table(path, "Iterations"))
    return a, result

for name, root, last in [("RC30",args.runtime,2055),("RC50",args.runtime,2075),("RCTIMING",args.timing,2075)]:
    for policy in (("N3",) if name=="RCTIMING" else keys):
        tag=name+"_"+policy
        path=root/"runs"/("X_"+tag)
        for file in sorted(path.glob("*.csv")):
            b=file.read_bytes()
            raw.append(dict(root=root.name,path=file.relative_to(root).as_posix(),bytes=len(b),sha256=hashlib.sha256(b).hexdigest()))
        if not (path/"Kernel_ON_Annual.csv").is_file():
            continue
        frame, audit = measure(path)
        actual[tag]=frame
        audits.append(dict(case=tag, coverage_pass=audit["last_year"]==last and audit["accepted_years"]==last-2026, **audit))

for policy in keys:
    for name in ("Kernel_ON_Annual","Credit_Annual","ROW_Funding","ROW_Bonds","Government_Market"):
        left = table(args.runtime/"runs"/f"X_RC30_{policy}",name)
        right = table(args.runtime/"runs"/f"X_RC50_{policy}",name)
        match=False
        if not left.empty and not right.empty:
            right=right.loc[:2055]
            common=left.columns.intersection(right.columns)
            extras_left=left.columns.difference(right.columns)
            extras_right=right.columns.difference(left.columns)
            try:
                pd.testing.assert_frame_equal(left[common],right[common],check_dtype=False,check_exact=True)
                match=left[extras_left].isna().all().all() and right[extras_right].isna().all().all()
            except AssertionError:
                pass
        periods.append(dict(policy=policy,table=name,common_values_exact=match))
write(pd.DataFrame(audits),"Checks.csv")
write(pd.DataFrame(raw),"Raw_Index.csv")
write(pd.DataFrame(periods),"Period_Check.csv")
metrics={
    "real_gdp":"実質GDP", "nominal_gdp":"名目GDP", "household_income":"家計発生可処分所得",
    "real_market_hh_consumption":"実質市場消費","real_firm_formation":"実質企業投資",
    "real_capital_close":"実質資本ストック","real_capacity":"生産能力","government_unpaid":"政府未払",
    "export_claim_close":"輸出未収","row_fx_cash_close":"海外部門の外貨現金",
    "fx_converted":"外貨換金","row_fx_import_received":"輸入経由の外貨現金還流",
    "nfc_loan_arrears":"企業延滞","nfc_credit_demand":"企業信用需要",
    "nfc_credit_approval":"企業信用承認","nfc_credit_execution":"企業信用実行",
    "nfc_refinanced":"企業借換","bank_equity":"銀行自己資本","bank_gov_bonds_open":"銀行国債期首残高",
}
names={"V1":"正式V1","V1EXT":"旧V1研究延長","SAFE":"先行SAFE","CLAUDE":"先行Claude","JOIN":"前回統合",
       "RC30":"今回30年","RC50":"今回50年","RCTIMING":"還流順序感度"}
for case, frame in list(actual.items()):
    actual[case]=frame.select_dtypes("number")
if actual:
    annual=pd.concat([original,pd.concat(actual,names=["case","year"]).reset_index()],ignore_index=True)
else:
    annual=original.copy()
annual=annual.sort_values(["case","year"]).copy()
annual["credit_stopped"]=(annual.nfc_credit_demand>1e-8)&(annual.nfc_credit_approval<=1e-8)
annual["credit_restarted"]=annual.groupby("case").credit_stopped.shift(fill_value=False)&annual.nfc_credit_approval.gt(1e-8)
write(annual,"Annual.csv")
deltas=[]
ix=annual.set_index(["case","year"])
for name in ("RC30","RC50","RCTIMING"):
    for policy in keys:
        tag=name+"_"+policy
        ref=("RC50_" if name=="RCTIMING" else "JOIN_")+policy
        if tag not in ix.index or ref not in ix.index: continue
        a,b=ix.loc[tag].reindex(columns=list(metrics)).align(ix.loc[ref].reindex(columns=list(metrics)),join="inner",axis=0)
        deltas.append(a.sub(b).reset_index().assign(case=tag,reference=ref))
write(pd.concat(deltas,ignore_index=True) if deltas else pd.DataFrame(columns=["case","reference","year",*metrics]),"Annual_Differences.csv")

decomp=pd.read_csv(dest/"Capacity_Decomposition.csv")
for key,label in [
    ("base_population","能力寄与・人口"),("base_working_age_share","能力寄与・年齢構成"),
    ("base_workers_to_working_age","能力寄与・就業等"),("base_technology","能力寄与・非労働成長率"),
    ("base_opening_capital","能力寄与・期首資本"),("base_disruption","能力寄与・操業ショック"),
    ("base_current_damage","能力寄与・当年毀損"),("base_endogenous_skill","能力寄与・技能"),
]:
    metrics[key]=label
    annual=annual.merge(decomp[["case","year",key]],on=["case","year"],how="left",validate="one_to_one")
chart=annual.reindex(columns=["case","year",*metrics]).round(7)
template=(args.work/"Code/Chart.html").read_text()
template=re.sub(r"const names=.*?;",f"const names={json.dumps(names,ensure_ascii=False)};",template)
template=template.replace("points=__POINTS__;",'fields=["case","year",...Object.keys(metrics)];\nconst points=__POINTS__.map(row=>Object.fromEntries(fields.map((field,i)=>[field,row[i]])));')
template=template.replace('s.key==="JOIN50"','s.key==="RC50"')
template=template.replace("SPE 金融循環の比較","SPE 生産能力の原因分解と金融循環の比較")
(dest/"Comparison.html").write_text(template.replace("__METRICS__",json.dumps(metrics,ensure_ascii=False))
                                  .replace("__POINTS__",chart.to_json(orient="values",force_ascii=False)))
