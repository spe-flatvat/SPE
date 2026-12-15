"""Build auditable B9 year, paired-series, recovery and browser outputs."""
import argparse
import csv
import hashlib
import io
import json
import math
import re
from collections import defaultdict
from pathlib import Path

from Run import blob

REQUEST="5b25531af56fb041376edad24d52ca45ab55721a"
B3="a2a1e5956041482a1c015b6623b063c78bd98061"
B8="754637a40389c55b383647100efda3cd79848ad5"
B3_DIR="handoff/rp024-b3-integration-20261215"
B8_DIR="handoff/rp024-b8-economic-fiscal-resilience-20261215"
KEY=("condition","path","risk_case","policy","year")
GDP="real_gdp_trn"
D="implicit_gdp_deflator"
MODELS=tuple(f"b{i}" for i in range(3,10))
METRICS=(GDP,"nominal_gdp_trn",D,"consumption_real_trn","investment_real_trn",
 "household_resource_nominal_trn","desired_real_trn","supply_potential_real_trn","unmet_demand_real_trn",
 "tax_revenue_trn","social_contributions","gg_pb","central_debt","central_uncovered_need","backlog_real_trn",
 "public_reconstruction_nominal_trn","reconstruction_net_demand_real_trn","central_interest_paid","central_assets")
RECOVERY=("capital_open_real_trn","capital_close_real_trn","capital_service_real_trn","depreciation_real_trn",
 "normal_capital_formation","damage_tw_real_trn","damage_na_real_trn","repairs_real_trn","repairs_tw_real_trn",
 "repairs_na_real_trn","backlog_open_real_trn","mobilization_pending_real_trn","work_units","need_work",
 "physical_limit","workforce_limit_b8","materials_limit_b8","funding_limit_work","material_access",
 "prior_supply_headroom_proxy","regime_prior_backlog","fixed_prior_backlog","resource_room_nominal_trn",
 "public_reconstruction_real_trn","private_reconstruction_real_trn","imported_real_trn","displaced_real_trn",
 "direct_core_multiplier","direct_price_shock_pp","convergence_work_residual","convergence_work_tolerance",
 "convergence_iteration_limit","final_iteration_numerical_allowance_real_trn","funding_over_nominal_trn")
EVENT={"TAIWAN":2027,"NANKAI":2031,"COMPOUND":2031}


def key(r):
    return tuple(r[k] for k in KEY)


def read(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def fixed(repo,pin,path):
    return list(csv.DictReader(io.StringIO(blob(repo,pin,path).decode())))


def index(rows):
    result={key(r):r for r in rows}
    assert len(result)==len(rows),"duplicate year key"
    return result


def write(path,rows):
    with path.open("w",newline="") as f:
        writer=csv.DictWriter(f,list(dict.fromkeys(k for r in rows for k in r)),lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def num(row,name):
    v=row.get(name)
    return None if v in (None,"","N/A") else float(v)


def near(a,b,label,tol=1e-7):
    if not math.isclose(a,b,rel_tol=0.,abs_tol=tol):
        raise ValueError((label,a,b))


def fiscal(inputs):
    out={}
    for root in inputs:
        for r in read(root/"Fiscal_BASE.csv"):
            k=(*key(r),r["scope"])
            assert k not in out,k
            near(num(r,"primary_revenue")-num(r,"primary_expenditure"),num(r,"pb"),(k,"PB"))
            near(num(r,"debt_open")+num(r,"net_financing"),num(r,"debt_close"),(k,"debt"))
            near(num(r,"assets_open")+num(r,"asset_acquisition")-num(r,"asset_drawdown"),num(r,"assets_close"),(k,"assets"))
            out[k]=r
    return out


def quintiles(inputs):
    out=defaultdict(lambda:[0.,0.])
    seen=set()
    for root in inputs:
        for file in root.glob("Cells_BASE_*.csv"):
            for r in read(file):
                ck=(*key(r),r["cell"])
                assert ck not in seen,ck
                seen.add(ck)
                bucket=out[key(r),r["quintile"]]
                bucket[0]+=float(r["households"])
                bucket[1]+=float(r["disposable_cash_proxy_trn"])
    return {k:amount*1e12/count for k,(count,amount) in out.items()}


def check_native(row,prior,k,converged):
    f=lambda name:float(row[name])
    def ck(a,b,name,tol=1e-7):
        near(a,b,(k,name),tol)
    assert min(f(GDP),f("nominal_gdp_trn"),f(D),f("consumption_real_trn"))>0,k
    ck(f("nominal_gdp_trn"),f(GDP)*f(D),"nominal GDP")
    ck(f(GDP),min(f("desired_real_trn"),f("supply_potential_real_trn")),"GDP cap")
    ck(f("unmet_demand_real_trn"),max(0.,f("desired_real_trn")-f("supply_potential_real_trn")),"unmet")
    ck(f("b5_wage_bill")*f("b5_contribution_rate"),f("b5_book_common_contribution"),"income contribution")
    ck(sum(f("b5_"+name+"_contribution") for name in ("household","employer","imputed")),
       f("b5_book_common_contribution"),"contribution allocation")
    ck(f("b5_cash_adjustment"),(f("b5_pension_real_delta")-f("b5_household_contribution_real_delta"))*
       f("b5_native_core_deflator"),"pension and household contributions once")
    if k[3]=="SQ":
        ck(f("social_contributions"),f("b5_book_common_contribution"),"GFS receipts")
    if prior:
        ck(math.log(f(D)/num(prior,D)),f("b5_b7_log_inflation"),"price chain")
        ck(f("b5_b7_signed_gap_lag"),num(prior,"b5_b7_signed_gap_current"),"price demand lag")
        ck(f("b5_b7_cost_growth_lag"),num(prior,"b5_b7_unit_cost_log_growth"),"price cost lag")
        ck(f("b5_b6_lagged_shortfall_rate"),num(prior,"b5_b6_current_shortfall_rate"),"labor lag")
    else:
        ck(f(GDP),580.,"real anchor")
        ck(f("nominal_gdp_trn"),600.,"nominal anchor")
    ck(f("b5_b7_log_inflation"),sum(f("b5_b7_"+x+"_log_inflation") for x in
       ("base","inherited_crisis","demand","cost","persistence")),"price decomposition")
    for name,flow in (("renewal","renewal_deferred"),("policy","policy_unfilled")):
        opening=f("b5_b6_"+name+"_open")
        ck(opening,num(prior,"b5_b6_"+name+"_close") if prior else 0.,"capital lag")
        ck(f("b5_b6_"+name+"_close"),opening*(1.-f("b5_b6_depreciation"))-f("b5_b6_"+flow),"capital stock")
    if k[2] in EVENT:
        damage=f("damage_tw_real_trn")+f("damage_na_real_trn")
        ck(f("backlog_real_trn"),f("backlog_open_real_trn")+damage-f("repairs_real_trn"),"backlog stock")
        ck(f("capital_close_real_trn"),f("capital_open_real_trn")-f("depreciation_real_trn")+
           f("normal_capital_formation")+f("repairs_real_trn")-damage,"physical stock")
        ck(f("regime_prior_backlog"),num(prior,"backlog_real_trn") if prior else 0.,"funding regime lag")
        ck(f("repairs_real_trn"),f("repairs_tw_real_trn")+f("repairs_na_real_trn"),"cohort recovery")
        assert min(f("backlog_real_trn"),f("damage_tw_real_trn"),f("damage_na_real_trn"),
                   f("repairs_real_trn"),f("work_units"),f("resource_room_nominal_trn"))>=-1e-9,k
        material=num(row,"material_access")
        lag_headroom=num(row,"prior_supply_headroom_proxy")
        ck(material,1-.2*(1-min(1.,lag_headroom/.05)),"material scaling")
        if prior is not None and converged:
            potential=num(prior,"supply_potential_real_trn")
            ck(lag_headroom,max(0.,potential-num(prior,"desired_real_trn"))/potential,"material lag")
        work=f("work_units")
        ck(work,min(f("need_work"),f("workforce_limit_b8"),f("materials_limit_b8"),f("funding_limit_work")),"work constraints")
        ck(f("public_reconstruction_real_trn")+f("private_reconstruction_real_trn"),
           f("reconstruction_net_demand_real_trn")+f("imported_real_trn")+f("displaced_real_trn"),"reconstruction outlays")
        if converged:
            assert f("convergence_work_residual")<f("convergence_work_tolerance"),k
            assert f("funding_over_nominal_trn")<=1e-8,k


def base_values(row):
    r={f:num(row,f) for f in METRICS}
    r.update(converged=row["converged"]=="True",resource_room=num(row,"resource_room_nominal_trn"),
             recovery_iterations=row["recovery_iterations"] or None)
    return r


def persistent(rows,test):
    return next((r["year"] for pos,r in enumerate(rows) if len(rows[pos:pos+3])==3
                 and all(test(v) for v in rows[pos:pos+3])),None)


def summary(group,version,rows):
    end=rows[-1]
    event=EVENT.get(group[2])
    after=[r for r in rows if event and int(r["year"])>event]
    shock_years=[int(r["year"]) for r in rows if r.get("direct_core_multiplier") is not None
                 and (abs(r["direct_core_multiplier"]-1.)>1e-10 or abs(r["direct_price_shock_pp"])>1e-10)]
    shock_end=max(shock_years,default=0)+1 if shock_years else None
    return dict(zip(KEY[:-1],group),model=version,converged=end["converged"],
        real_gdp_2055=end[GDP],nominal_gdp_2055=end["nominal_gdp_trn"],
        cumulative_signed_gdp_gap=sum(r["crisis_delta"] for r in rows),
        cumulative_gdp_losses_only=sum(max(0.,-r["crisis_delta"]) for r in rows),
        physical_clear_year=next((r["year"] for r in after if r["backlog_real_trn"]<1e-9),None),
        gdp_recovery_year=persistent(after,lambda r:r["gdp_ratio"]>=.99),
        household_recovery_year=persistent(after,lambda r:r["household_ratio"]>=.99),
        fiscal_flow_recovery_year=persistent(after,lambda r:r["uncovered_delta"]<=.01 and r["pb_gap_ratio"]>=-.01),
        first_recovery_evaluation_year=event+1 if event else None,
        direct_shock_first_zero_year=shock_end if shock_end and shock_end<=2055 else None,
        central_debt_delta_2055=end["debt_delta"],central_uncovered_2055=end["central_uncovered_need"],
        recovery_iterations=end.get("recovery_iterations"),work_residual=end.get("convergence_work_residual"))


def assemble(repo,inputs,out):
    b3=index(fixed(repo,B3,f"{B3_DIR}/Annual_BASE.csv"))
    b8=index(fixed(repo,B8,f"{B8_DIR}/Annual_Comparison.csv"))
    trial=index([r for r in fixed(repo,"7b74465a4e6989ef6d1b29700f4bc13d69a399b2",
         "handoff/rp024-policy-connection-completion-20261214/N3_Reviews.csv") if r["scenario"]=="INTEGRATED"])
    assert len(trial)==312
    native=index([r for root in inputs for r in read(root/"Annual_BASE.csv")])
    accounts=fiscal(inputs)
    cells=quintiles(inputs)
    assert len(b3)==1080 and len({k[:-1] for k in b3})==36
    assert b3.keys()==native.keys() and len(accounts)==4320 and len(cells)==5400
    assert len(b8)==270
    vat=[r for root in inputs for r in read(root/"VAT_Trace.csv")]
    observed_vat=index([r for r in vat if r["scenario"]=="BASE"])
    assert set(observed_vat)=={k for k in native if k[3]=="F"}
    write(out/"F_VAT_Trace.csv",vat)
    for root in inputs:
        label=read(root/"Annual_BASE.csv")[0]["condition"]
        for name in ("Dependencies.json","Schedule.json"):
            (out/(label+"_"+name)).write_bytes((root/name).read_bytes())
    sets={m:{} for m in MODELS}
    pair_by_route=defaultdict(list)
    ledgers=defaultdict(list)
    nonconverged=[]
    differences=defaultdict(float)
    for k,row in sorted(native.items()):
        identifier=dict(zip(KEY,k))
        previous=(*k[:-1],str(int(k[-1])-1))
        bg=(*k[:2],"BACKGROUND",*k[3:])
        control=b3[k]
        central=accounts[(*k,"CENTRAL")]
        sets["b3"][k]=base_values(control)
        r={f:num(row,f) for f in METRICS}
        r.update({f:num(row,f) for f in RECOVERY})
        r.update(nominal_wage_proxy_man=num(row,"b5_nominal_wage_proxy_man"),
                 real_wage_proxy_man=num(row,"b5_real_wage_proxy_man"),
                 converged=row["resolution_converged"]=="True",recovery_iterations=int(row["resolution_iterations"]),
                 resource_room=num(row,"resource_room_nominal_trn"),effective_labor=num(row,"b5_effective_labor"),
                 household_contribution=num(row,"b5_household_contribution"),employer_contribution=num(row,"b5_employer_contribution"),
                 pension_real_delta=num(row,"b5_pension_real_delta"),care_real_delta=num(row,"b5_care_real_delta"),
                 renewal_difference_stock=num(row,"b5_b6_renewal_close"),policy_adjusted_stock=num(row,"b5_b6_policy_adjusted_stock"),
                 policy_realized_investment=num(row,"b5_b6_policy_net_realized"),central_frame=num(central,"frame_cap_nominal"),
                 central_net_issuance=num(central,"net_issuance"),central_need=num(central,"need"),
                 legacy_vat_schedule_diagnostic=num(row,"policy_vat_standard_rate"),actual_debt=None,cpi=None,employment_persons=None,employment_hours=None,household_liquidity=None,
                 firm_liquidity=None,construction_transfer_capacity=None,independent_total_capital=None)
        r.update({f"q{q}_cash_per_household":cells[k,str(q)] for q in range(1,6)})
        if k[3]=="N3":
            r["vat_standard_rate"]=num(trial[k],"trial_rate") if k in trial else r["legacy_vat_schedule_diagnostic"]
            near(r["vat_standard_rate"]*100.,num(control,"n3_rate_pct"),("fixed N3 schedule",k))
        else:
            r["vat_standard_rate"]=num(observed_vat[k],"standard_rate") if k[3]=="F" else r["legacy_vat_schedule_diagnostic"]
        check_native(row,native.get(previous),k,r["converged"])
        if not r["converged"]:
            nonconverged.append(dict(identifier,iterations=r["recovery_iterations"],
                work_residual=r["convergence_work_residual"],funding_over=r["funding_over_nominal_trn"],
                tolerance=r["convergence_work_tolerance"],iteration_limit=r["convergence_iteration_limit"]))
        if k in b8:
            for f in METRICS:
                x=num(b8[k],"b8_"+f)
                if x is not None:
                    near(x,r[f],("B8 replay",k,f))
                    differences[f]=max(differences[f],abs(x-r[f]))
            assert r["converged"]==(b8[k]["b8_converged"]=="True"),k
            for m in MODELS[1:-1]:
                sets[m][k]={f:num(b8[k],m+"_"+f) for f in METRICS}|dict(
                    converged=b8[k][m+"_converged"]=="True",
                    resource_room=num(b8[k],m+"_resource_room"))
        sets["b9"][k]=r
        ledgers[k[:2]].append(dict(identifier,**{f:v for f,v in r.items() if f in RECOVERY},
            **{f:v for f,v in row.items() if f.startswith("b5_")},headroom=r["supply_potential_real_trn"]-r["desired_real_trn"]))
    for model,series in sets.items():
        for k,r in sorted(series.items()):
            previous=(*k[:-1],str(int(k[-1])-1))
            bg=series[(*k[:2],"BACKGROUND",*k[3:])]
            r.update(price_index=r[D]/(600/580)*100.,
                 inflation_pct=(r[D]/series[previous][D]-1.)*100. if previous in series else None,
                 headroom=r["supply_potential_real_trn"]-r["desired_real_trn"],
                 household_real_resources=r["household_resource_nominal_trn"]/r[D],
                 crisis_delta=r[GDP]-bg[GDP],gdp_ratio=r[GDP]/bg[GDP],
                 household_ratio=(r["household_resource_nominal_trn"]/r[D])/(bg["household_resource_nominal_trn"]/bg[D]),
                 uncovered_delta=r["central_uncovered_need"]-bg["central_uncovered_need"],
                 debt_delta=r["central_debt"]-bg["central_debt"],
                 pb_gap_ratio=(r["gg_pb"]-bg["gg_pb"])/bg["nominal_gdp_trn"])
    for k,c in sorted(sets["b9"].items()):
        a=sets["b3"][k]; bg=(*k[:2],"BACKGROUND",*k[3:])
        row=dict(zip(KEY,k),b3_converged=a["converged"],b9_converged=c["converged"])
        for f in (*METRICS,"price_index","inflation_pct","household_real_resources","crisis_delta","headroom","resource_room"):
            x,y=a.get(f),c.get(f)
            row.update({"b3_"+f:x,"b9_"+f:y,"b9_minus_b3_"+f:y-x if x is not None and y is not None else None})
        row.update(background_absolute_change=sets["b9"][bg][GDP]-sets["b3"][bg][GDP],
                   crisis_absolute_change=c[GDP]-a[GDP],
                   crisis_gap_difference=c["crisis_delta"]-a["crisis_delta"])
        row["gap_improves_with_lower_background"]=bool(k[2] in EVENT and row["crisis_gap_difference"]>0 and
                                                     row["background_absolute_change"]<0)
        row["gap_improves_without_absolute_crisis_improvement"]=(
            row["gap_improves_with_lower_background"] and row["crisis_absolute_change"]<=0.)
        pair_by_route[k[:2]].append(row)
    sums=[summary(k,model,[dict(year=y,**series[(*k,y)]) for y in map(str,range(2026,2056))])
        for model,series in sets.items() for k in sorted({k[:-1] for k in series})]
    base_summaries={tuple(r[k] for k in KEY[:-1]):r for r in sums if r["model"]=="b3"}
    for r in sums:
        if r["model"]!="b9":
            continue
        base=base_summaries[tuple(r[k] for k in KEY[:-1])]
        for name in ("cumulative_signed_gdp_gap","cumulative_gdp_losses_only","real_gdp_2055"):
            r[f"{name}_b9_minus_b3"]=r[name]-base[name]
    for route,rows in pair_by_route.items():
        suffix="_".join(route)
        write(out/f"Annual_B9_{suffix}.csv",[dict(zip(KEY,k),**r) for k,r in sets["b9"].items() if k[:2]==route])
        write(out/f"B3_B9_Comparison_{suffix}.csv",rows)
        write(out/f"Dynamics_Ledger_{suffix}.csv",ledgers[route])
        write(out/f"Fiscal_{suffix}.csv",[r for k,r in accounts.items() if k[:2]==route])
    representative=[]
    for k in sorted(b8):
        row=dict(zip(KEY,k))
        row.update({m+"_"+f:v for m in MODELS for f,v in sets[m][k].items() if f in DISPLAY or f=="converged"})
        representative.append(row)
    write(out/"Representative_Comparison.csv",representative)
    write(out/"Series_Summary.csv",sums)
    (out/"Validation.json").write_text(json.dumps(dict(
        native_series=36,native_rows=1080,replayed_b8_series=9,new_series=27,fiscal_rows=4320,
        household_cells=len(cells)*29,b8_replay_max_abs=differences,new_nonconvergence=nonconverged,
        inherited_b3_nonconvergence=[list(k) for k in sorted({k[:-1] for k,r in b3.items() if r["converged"]!="True"})],
        controls=[json.loads((p/"Validation.json").read_text()) for p in inputs]),indent=2)+"\n")
    return sets,sums


DISPLAY={GDP:["実質GDP","実質兆円"],"nominal_gdp_trn":["名目GDP","兆円"],
 "price_index":["GDPデフレーター","2026年＝100"],"inflation_pct":["デフレーター前年比","%"],
 "household_real_resources":["家計実質資源","実質兆円相当"],"consumption_real_trn":["消費","実質兆円"],
 "investment_real_trn":["投資","実質兆円"],"headroom":["供給余力","実質兆円"],
 "gg_pb":["一般政府PB","兆円"],"central_debt":["中央条件付き債務","兆円"],
 "central_uncovered_need":["中央未充当","兆円"],"resource_room":["復旧資金室","兆円"],
 "backlog_real_trn":["復旧残高","実質兆円"],"crisis_delta":["実質GDPの平時差","実質兆円"]}


def ui(repo,out,sets,summaries):
    html=blob(repo,B8,f"{B8_DIR}/Comparison.html").decode()
    routes=sorted({k[:2] for k in sets["b9"]})
    scripts=["<script>const SPE_ROWS={};</script>"]
    for route in routes:
        portion={m:[[ *k[:4],int(k[-1]),r["converged"],*[r.get(f) for f in DISPLAY]]
                  for k,r in series.items() if k[:2]==route] for m,series in sets.items()}
        path="_".join(route)+".js"
        (out/path).write_text("Object.entries("+json.dumps(portion,allow_nan=False,separators=(",",":"))+
              ").forEach(([k,v])=>(SPE_ROWS[k]??=[]).push(...v));\n")
        scripts.append(f'<script src="{path}"></script>')
    html=re.sub(r'^<script>const SPE_ROWS=.*?</script>$',lambda _:"\n".join(scripts),html,flags=re.M)
    metadata=dict(metrics=DISPLAY,version=REQUEST,policy_source="ed36668086af97f1b7cb43f86f694adab86c3b32",model_source=B8)
    html=re.sub(r"^const data=.*?;$",lambda _:f"const data={json.dumps(metadata,ensure_ascii=False)};"+
         "\nconst SERIES="+json.dumps(summaries,ensure_ascii=False,allow_nan=False)+";",html,flags=re.M)
    html=html.replace("B3〜B8 経済・財政余力と危機回復の試験比較","B3〜B9 共通動学モデル比較")
    html=html.replace("B3〜B8を重ねる","利用可能なモデルを重ねる").replace(
        '<option value="b8">B8 ON</option>','<option value="b8">B8 ON</option><option value="b9">B9 統合</option>')
    html=html.replace('<option value="C|BASE_1PCT">C／+1%経路</option>',
        '<option value="C|BASE_1PCT">C／+1%経路</option><option value="A|NEGATIVE_M05">A／−0.5%経路</option>')
    html=html.replace('<option value="COMPOUND">複合危機</option>',
        '<option value="TAIWAN">台湾単独</option><option value="NANKAI">南海単独</option><option value="COMPOUND">複合危機</option>')
    html=re.sub(r'^  riskSelect\.options\[1\]\.disabled=.*\n.*\n','',html,flags=re.M)
    html=html.replace('  const versions=model==="both" ? ["b3","b4","b5","b6","b7","b8"] : [model];',
       '''  const available=Object.keys(SPE_ROWS).filter(m=>SPE_ROWS[m].some(r=>r[0]===condition&&r[1]===path&&r[2]===risk));
  const versions=model==="both" ? available : [model].filter(m=>available.includes(m));
  document.getElementById("coverage").textContent=available.length===7 ? "" :
       "この条件のB4〜B8は未計算です。B3 BASE・B9を表示できます。";
  const summaries=SERIES.filter(r=>r.condition===condition&&r.path===path&&r.risk_case===risk&&
       selected.includes(r.policy)&&versions.includes(r.model));
  document.getElementById("recovery-summary").textContent=summaries.map(r=>
     `${r.model.toUpperCase()} ${r.policy}　累積GDP差 ${r.cumulative_signed_gdp_gap.toFixed(2)}　損失のみ ${r.cumulative_gdp_losses_only.toFixed(2)}　物理 ${r.physical_clear_year??"—"}　GDP ${r.gdp_recovery_year??"—"}　家計 ${r.household_recovery_year??"—"}　財政 ${r.fiscal_flow_recovery_year??"—"}`).join("\\n");''')
    html=html.replace('<p id="model-note"', '<p id="coverage" class="note"></p><p id="model-note"')
    html=html.replace('<div class="scroll"','<pre id="recovery-summary" style="white-space:pre-wrap"></pre><div class="scroll"',1)
    html=html.replace("B3〜B7は異なる破線、B8は実線。","回復年の「—」は平時または期間内未達。B9は実線。")
    html=html.replace("b8:[]","b8:[4,6],b9:[]")
    html=html.replace("条件Cの2026〜2055年の事前計算です。+1%経路は平時のみです。",
                      "2026〜2055年の事前計算です。B3・B9は全経済・危機条件を収録しています。")
    html=html.replace('href="Annual_Comparison.csv"','href="Representative_Comparison.csv"')
    html=html.replace("<li>B8は前年", "<li>未較正の資材アクセスは需要低迷と高い生産能力による余力を区別しません。CPI・実債務・就業人数等は対象外（N/A）です。</li><li>B8は前年")
    html=html.replace('!policies.length?"比較する施策を選んでください。"', '!selected.length?"比較する施策を選んでください。":!versions.length?"選択した版はこの条件では未計算です。"')
    csv_links=" ／ ".join(f'<a href="B3_B9_Comparison_{a}_{b}.csv">{a} {b}・全年度</a>' for a,b in routes)
    html=html.replace('年次比較CSV</a></p>','代表系列CSV</a> ／ '+csv_links+'</p>')
    (out/"Comparison.html").write_text(html)


def manifest(out):
    rows=[]
    for p in sorted(out.iterdir()):
        if p.is_file() and p.name!="Manifest.csv":
            b=p.read_bytes();rows.append(dict(path=p.name,bytes=len(b),sha256=hashlib.sha256(b).hexdigest()))
    write(out/"Manifest.csv",rows)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ("repo","out","a","c"):
        p.add_argument("--"+arg,required=True,type=Path)
    args=p.parse_args()
    sets,summaries=assemble(args.repo,[args.a,args.c],args.out)
    ui(args.repo,args.out,sets,summaries)
    manifest(args.out)
