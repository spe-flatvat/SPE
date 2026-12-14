"""Build comparisons from pinned Git blobs and the limited model run."""
import argparse
import csv
import hashlib
import io
import itertools
import json
import math
import subprocess
from pathlib import Path

LATEST = "afa4cfd7c39bb146fc405811a3d964af48404054"
OLD = "9b687e8c56206df5f28eb7eb9b06651f74f46204"
NEW_DIR = "handoff/rp024-model-integration-recalculation-20261214"
OLD_DIR = "handoff/chatgpt-common-integrated-runner-20261211/Stage_B/Results"
REP = ("C","NEGATIVE_M05")
POLICIES = ("SQ","F","N3")
RISKS = ("BACKGROUND","TAIWAN","NANKAI","COMPOUND")
YEARS = range(2026,2056)
KEY = ("condition","path","risk_case","policy","year")
GDP = "real_gdp_trn"
METRICS = (GDP,"nominal_gdp_trn","tax_revenue_trn","gg_pb","central_debt",
           "central_interest_paid","central_uncovered_need","central_assets",
           "household_resource_nominal_trn",*[f"q{i}_cash_per_household" for i in range(1,6)],
           "damage_tw_real_trn","damage_na_real_trn","repairs_real_trn","backlog_real_trn",
           "public_reconstruction_nominal_trn","investment_real_trn","consumption_real_trn",
           "capital_service_real_trn","supply_potential_real_trn","reconstruction_net_demand_real_trn",
           "resource_room_nominal_trn")

def num(row, key):
    v = row.get(key, "")
    return float(v) if v != "" else 0.

def index(data):
    result = {tuple(row[k] if k != "year" else int(row[k]) for k in KEY):row for row in data}
    assert len(result) == len(data)
    return result

def read(path):
    return list(csv.DictReader(path.open(encoding="utf-8", newline="")))

def write(path, rows):
    assert rows, path
    fields = list(dict.fromkeys(k for row in rows for k in row))
    with path.open("w",encoding="utf-8",newline="") as file:
        writer = csv.DictWriter(file,fields,lineterminator="\n")
        writer.writeheader()
        writer.writerows({k:format(v,".12g") if isinstance(v,float) else v for k,v in row.items()} for row in rows)

def phase(risk, year, backlog, event_years, recovered):
    if risk == "BACKGROUND":
        return "background"
    if year < min(event_years):
        return "pre_event"
    if year in event_years:
        return "event"
    if year < max(event_years) or recovered is None or year < recovered:
        return "recovery"
    return "post_recovery"

def run(repo, raw, new, output):
    refs = []
    def fixed(pin, path):
        data = subprocess.check_output(["git","-C",str(repo),"cat-file","blob",f"{pin}:{path}"])
        refs.append(dict(commit=pin,path=path,bytes=len(data),sha256=hashlib.sha256(data).hexdigest()))
        return list(csv.DictReader(io.StringIO(data.decode())))
    latest = index([r for r in fixed(LATEST,NEW_DIR+"/Annual.csv") if r["scenario"]=="candidate"])
    raw_index = index(read(raw/"Annual_candidate.csv"))
    c5 = index(read(raw/"C5_candidate.csv"))
    assert set(latest) == set(raw_index) == set(c5)
    assert len(latest)==1080
    paths = sorted({key[:2] for key in latest})
    assert set(latest)=={(*p,r,s,y) for p,r,s,y in itertools.product(paths,RISKS,POLICIES,YEARS)}
    cent = index(fixed(LATEST,NEW_DIR+"/Fiscal_candidate_CENTRAL.csv"))
    gg = index(fixed(LATEST,NEW_DIR+"/Fiscal_candidate_GENERAL_GOVERNMENT.csv"))
    assert cent == index([r for r in read(raw/"Fiscal_candidate.csv") if r["scope"]=="CENTRAL"])
    assert gg == index([r for r in read(raw/"Fiscal_candidate.csv") if r["scope"]=="GENERAL_GOVERNMENT"])
    for key, row in latest.items():
        for metric in (GDP,"nominal_gdp_trn","tax_revenue_trn","central_debt","gg_pb",
                       "backlog_real_trn","repairs_real_trn","funding_over_nominal_trn"):
            assert math.isclose(num(row,metric), num(raw_index[key],metric),abs_tol=1e-8), (key,metric)
        row.update({m:raw_index[key][m] for m in METRICS if m not in row})
    c5_residual = 0.
    for key, row in c5.items():
        assert math.isclose(num(row,GDP),num(latest[key],GDP),abs_tol=1e-7)
        components = sum(num(row,f) for f in
                         ("supply_effect","demand_C","demand_I","demand_other"))
        actual = num(row,GDP)-num(latest[(*key[:3],"SQ",key[-1])],GDP)
        c5_residual = max(c5_residual,abs(actual-components))
    assert c5_residual < 1e-6
    unconv = {k[:-1] for k,v in latest.items() if v["resolution_converged"]=="False"}
    assert unconv == {("A","NEGATIVE_M05",r,"F") for r in ("NANKAI","COMPOUND")}
    assert max(num(r,"funding_over_nominal_trn") for r in latest.values()) <= 1e-7
    annual, summary, nonlinear, fiscal, c5trace = [], [], [], [], []
    fields = ("pb","primary_revenue","primary_expenditure","interest_paid","interest_received",
              "balance","net_issuance","net_redemption","uncovered_need","asset_drawdown",
              "asset_acquisition","frame_cap_nominal","debt_close","assets_close","unallocated_cash")
    for p,r,s in itertools.product(paths,RISKS,POLICIES):
        prefix = (*p,r,s)
        path_rows = [latest[(*prefix,y)] for y in YEARS]
        bg_rows = [latest[(*p,"BACKGROUND",s,y)] for y in YEARS]
        event_years = {"BACKGROUND":[2026],"TAIWAN":[2027],"NANKAI":[2031],"COMPOUND":[2027,2031]}[r]
        recovered = next((y for y in YEARS if y>=max(event_years) and
                 all(num(latest[(*prefix,j)],"backlog_real_trn")<=1e-8 for j in range(y,2056))),None)
        running = downside = 0.
        for y,row,bg in zip(YEARS,path_rows,bg_rows,strict=True):
            delta = {"d_"+m:num(row,m)-num(bg,m) for m in METRICS}
            running += delta["d_"+GDP]
            downside += max(0.,-delta["d_"+GDP])
            stem = dict(zip(KEY,(*prefix,y)))
            annual.append(dict(stem, phase=phase(r,y,num(row,"backlog_real_trn"),event_years,recovered),
                converged=row["resolution_converged"], cumulative_signed_real=running,
                cumulative_gross_real_loss=downside, **{m:row[m] for m in METRICS}, **delta))
            if r=="COMPOUND":
                nonlinear.append(dict(stem, **{m:num(row,m)-num(latest[(*p,"TAIWAN",s,y)],m)
                    -num(latest[(*p,"NANKAI",s,y)],m)+num(bg,m) for m in METRICS}))
            if p==REP and r in ("COMPOUND","BACKGROUND"):
                curr, ctrl = cent[(*prefix,y)], cent[(*p,"BACKGROUND",s,y)]
                fiscal.append(dict(stem, **{f:"" if curr[f]=="" else num(curr,f)-num(ctrl,f) for f in fields},
                    debt_open=num(curr,"debt_open")-num(ctrl,"debt_open")))
                curr,ctrl = c5[(*prefix,y)],c5[(*p,"BACKGROUND",s,y)]
                terms = ("demand_C","demand_I","demand_other","supply_absorbed","supply_effect","supply_side_core",
                         "headroom","potential","unmet","desired")
                c5trace.append(dict(stem, **{f:num(curr,f)-num(ctrl,f) for f in terms},
                    d_real=delta["d_"+GDP],
                    sq_common_delta=num(latest[(*p,r,"SQ",y)],GDP)-num(latest[(*p,"BACKGROUND","SQ",y)],GDP),
                    accounting_residual=delta["d_"+GDP]-(num(latest[(*p,r,"SQ",y)],GDP)-num(latest[(*p,"BACKGROUND","SQ",y)],GDP))
                      -sum(num(curr,f)-num(ctrl,f) for f in ("supply_effect","demand_C","demand_I","demand_other")),
                    d_supply_potential=delta["d_supply_potential_real_trn"],
                    d_reconstruction_demand=delta["d_reconstruction_net_demand_real_trn"],
                    d_capital_service=delta["d_capital_service_real_trn"],
                    source=curr["source"],background_source=ctrl["source"]))
        summary.append(dict(zip(KEY[:-1],prefix), recovery_year=recovered if r!="BACKGROUND" else "",
            converged=prefix not in unconv, signed_real=running,gross_real_loss=downside,
            final_real=delta["d_"+GDP], final_debt=delta["d_central_debt"],
            cumulative_repairs=sum(num(row,"repairs_real_trn") for row in path_rows),
            peak_backlog=max(num(row,"backlog_real_trn") for row in path_rows),
            final_backlog=num(path_rows[-1],"backlog_real_trn"),
            total_damage=sum(num(row,"damage_tw_real_trn")+num(row,"damage_na_real_trn") for row in path_rows),
            **{"cumulative_"+m:sum(num(a,m)-num(b,m) for a,b in zip(path_rows,bg_rows,strict=True))
               for m in ("nominal_gdp_trn","tax_revenue_trn","gg_pb","central_interest_paid","central_uncovered_need","public_reconstruction_nominal_trn")}))
    for name, data in [("Annual_Comparison",annual),("Cumulative_Recovery",summary),
                       ("Nonadditivity",nonlinear),("Fiscal_Contributions",fiscal),("C5_Trace",c5trace)]:
        write(output/(name+".csv"),data)
    old = index(fixed(OLD,OLD_DIR+"/Annual_candidate.csv"))
    sensitivity = []
    for version, knob in ([("old",k) for k in ("OFF_FIXED","CAPOFF","LAG","RATE1","SUPPLY")] +
                          [("revised",k) for k in ("OFF_FIXED","VAT_OFF")] +
                          [("limited",k) for k in ("REVISED_RATE1","REVISED_CAPOFF")]):
        if version=="old":
            data=fixed(OLD,OLD_DIR+f"/Annual_{knob}.csv")
        elif version=="revised":
            data=fixed(LATEST,NEW_DIR+f"/Fiscal_{knob}_CENTRAL.csv")
            local = index(read(raw/f"Annual_{knob}.csv"))
            fiscal_local = index([r for r in read(raw/f"Fiscal_{knob}.csv") if r["scope"]=="CENTRAL"])
            assert index(data)==fiscal_local
            data=[dict(local[k],**{f"account_{f}":v for f,v in row.items()}) for k,row in fiscal_local.items()]
        else:
            data=read(new/f"Annual_{knob}.csv")
        base=old if version=="old" else latest
        for key,row in sorted(index(data).items()):
            if key[:2]!=REP:
                continue
            bg=base[key]
            sensitivity.append(dict(zip(KEY,key),version=version,knob=knob,
                converged=row["resolution_converged"],
                **{"d_"+m:num(row,m)-num(bg,m) for m in (GDP,"central_debt","backlog_real_trn",
                      "central_interest_paid","central_uncovered_need","public_reconstruction_nominal_trn")}))
    write(output/"Sensitivity.csv",sensitivity)
    off=index(fixed(LATEST,NEW_DIR+"/Fiscal_OFF_FIXED_CENTRAL.csv"))
    trace=[]
    for y in YEARS:
        k=(*REP,"BACKGROUND","F",y)
        a,b=off[k],cent[k]
        trace.append(dict(year=y,**{f"fixed_{f}":a[f] for f in fields},
                          **{f"regime_{f}":b[f] for f in fields},
                          **{f"delta_{f}":num(a,f)-num(b,f) for f in fields}))
    write(output/"F_Background_Fixed_Frame.csv",trace)
    legacy={v:index(read(new/f"Annual_{v}_LEGACY.csv")) for v in ("OLD","REVISED")}
    twobytwo=[]
    for s,y in itertools.product(POLICIES,YEARS):
        legacy_key=(*REP,"LEGACY_COMPOUND",s,y)
        strong_key=(*REP,"COMPOUND",s,y)
        for metric in (GDP,"nominal_gdp_trn","tax_revenue_trn","gg_pb","central_debt",
                       "central_interest_paid","central_uncovered_need","backlog_real_trn","household_resource_nominal_trn"):
            ol,rl,os,rs=(num(x,metric) for x in (legacy["OLD"][legacy_key],legacy["REVISED"][legacy_key],
                                                old[strong_key],latest[strong_key]))
            twobytwo.append(dict(policy=s,year=y,metric=metric,old_legacy=ol,old_strengthened=os,
                revised_legacy=rl,revised_strengthened=rs,policy_difference_legacy=rl-ol,
                policy_difference_strengthened=rs-os,risk_difference_old=os-ol,
                risk_difference_revised=rs-rl,interaction=(rs-os)-(rl-ol)))
    write(output/"Factorial.csv",twobytwo)
    for label in ("OLD_LEGACY","REVISED_LEGACY","REVISED_RATE1","REVISED_CAPOFF"):
        a=index(read(new/f"Annual_{label}.csv"))
        f=read(new/f"Fiscal_{label}.csv")
        assert len(a)==90 and len(f)==360
        assert {k[-1] for k in a}==set(YEARS)
        assert all(row["resolution_converged"]=="True" for row in a.values())
        assert all(math.isfinite(float(row[GDP])) and num(row,"funding_over_nominal_trn")<=1e-7 for row in a.values())
        for row in f:
            assert math.isclose(num(row,"debt_close"),num(row,"debt_open")+num(row,"net_financing"),abs_tol=2e-7)
            assert math.isclose(num(row,"assets_close"),num(row,"assets_open")+num(row,"asset_acquisition")-num(row,"asset_drawdown"),abs_tol=2e-7)
        fields_save=(GDP,"nominal_gdp_trn","tax_revenue_trn","gg_pb","central_debt","central_interest_paid",
            "central_uncovered_need","household_resource_nominal_trn","backlog_real_trn","repairs_real_trn",
            "resource_room_nominal_trn","funding_over_nominal_trn","resolution_converged","resolution_iterations")
        write(output/f"Run_{label}.csv",[dict(zip(KEY,k),**{m:v[m] for m in fields_save}) for k,v in a.items()])
    (output/"Fixed_Inputs.json").write_text(json.dumps(refs,indent=2)+"\n")
    (output/"Validation.json").write_text(json.dumps(dict(annual_keys=len(latest),new_annual_keys=360,
        new_fiscal_keys=1440,max_c5_accounting_residual_trn=c5_residual,stock_flow="pass",nominal_room="pass",new_convergence="pass",
        fixed_reference_only_keys=sorted(unconv),fixed_central_and_gg_raw_csv="row-level exact match"),indent=2)+"\n")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for flag in ("repo","raw","new","output"):
        p.add_argument("--"+flag,type=Path,required=True)
    a=p.parse_args()
    run(a.repo,a.raw,a.new,a.output)
