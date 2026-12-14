"""Compare the fixed representative model with a symmetric lagged reallocation."""
import argparse
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import subprocess

REP=("C","NEGATIVE_M05")
KEY=("condition","path","risk_case","policy","year")
YEARS=range(2026,2056)
METRICS=("real_gdp_trn","nominal_gdp_trn","desired_real_trn","supply_potential_real_trn",
 "unmet_demand_real_trn","investment_real_trn","consumption_real_trn","capital_policy_stock_real_trn",
 "capital_service_real_trn","implicit_gdp_deflator","tax_revenue_trn","gg_pb","central_debt",
 "central_interest_paid","central_uncovered_need","household_resource_nominal_trn",
 "backlog_real_trn","repairs_real_trn","public_reconstruction_nominal_trn","resource_room_nominal_trn")
GDP=METRICS[0]

def read(data):
    return list(csv.DictReader(io.StringIO(data.decode())))

def index(rows, fields=KEY):
    out={tuple(int(r[f]) if f=="year" else r[f] for f in fields):r for r in rows}
    assert len(out)==len(rows)
    return out

def num(row, f):
    return float(row[f])

def ck(a,b):
    assert math.isclose(a,b,rel_tol=2e-10,abs_tol=2e-7),(a,b)

def save(output,name,rows):
    with (output/name).open("w",encoding="utf-8",newline="") as file:
        w=csv.DictWriter(file,list(dict.fromkeys(k for r in rows for k in r)),lineterminator="\n")
        w.writeheader()
        w.writerows({k:format(v,".13g") if isinstance(v,float) else v for k,v in r.items()} for r in rows)

def run(repo,native,out):
    references=[]
    def blob(pin,path):
        p=subprocess.check_output(["git","-C",str(repo),"cat-file","blob",f"{pin}:{path}"])
        references.append(dict(commit=pin,path=path,bytes=len(p),sha256=hashlib.sha256(p).hexdigest()))
        return p
    b23="a913eda56263460b40940c3c0ee5445117642218"
    b22="4594ba177cf0b8335c0fee905181fadd7b008a9a"
    for pin,path in (
        ("1e57d9796e24ae649e45c5e9bb14a1a682a203e3","handoff/rp024-common-supply-feedback-request-20261215/Request.md"),
        ("7b74465a4e6989ef6d1b29700f4bc13d69a399b2","handoff/rp024-policy-connection-completion-20261214/Report.md"),
        ("b64b935878f3641fb32491a106bfde7a2e202f7f","handoff/rp024-risk-deterioration-analysis-20261214/Report.md"),
        (b22,"handoff/rp024-f-crisis-gdp-cause-analysis-20261215/Report.md"),
        (b23,"handoff/rp024-supply-capacity-transmission-20261215/Report.md"),
        ("afa4cfd7c39bb146fc405811a3d964af48404054","handoff/rp024-model-integration-recalculation-20261214/Dependencies.json"),
        ("9b687e8c56206df5f28eb7eb9b06651f74f46204","handoff/chatgpt-common-integrated-runner-20261211/Run.py"),
        ("ed36668086af97f1b7cb43f86f694adab86c3b32","docs/CommonRiskEvents.md"),
        ("5fc2ccdac6328feb5511e0ce3bc8528c6f64ade0","handoff/claude-rp024-recalculation-check-20261214/Report.md")):
        blob(pin,path)
    baseline=index(read(blob(b23,"handoff/rp024-supply-capacity-transmission-20261215/Annual_Supply_Comparison.csv")))
    direct=index(read(blob(b22,"handoff/rp024-f-crisis-gdp-cause-analysis-20261215/Formula_Trace.csv")),
                 ("risk_case","policy","year"))
    c5old=index(read(blob(b22,"handoff/rp024-f-crisis-gdp-cause-analysis-20261215/C5_Reconstruction.csv")),("year",))
    assert len(baseline)==1080
    assert {k[:-1] for k,r in baseline.items() if r["reference_only"]=="True"}=={("A","NEGATIVE_M05",risk,"F") for risk in ("NANKAI","COMPOUND")}
    fixed=[]
    for k,r in sorted(baseline.items()):
        components={}
        if k[:2]==REP and k[2] in ("BACKGROUND","COMPOUND") and k[3]=="F":
            t=direct[k[2],k[3],k[-1]]
            consumption=num(t,"C")
            investment=num(t,"I")
            other=num(t,"direct_other_desired")
            buffer=num(t,"slack")*num(t,"coreY")
            supply_deduction=(1-num(t,"absorption"))*num(t,"raw_supply")
            gap=num(t,"desired")-num(t,"capacity")
            ck(gap,consumption+investment+other-buffer-supply_deduction-num(t,"education_level"))
            recon=num(t,"reconstruction_real")
            components=dict(core_real=num(t,"coreY"),C_state=consumption,I_state=investment,
                other_excluding_repair=other-recon,reconstruction_demand=recon,normal_capacity_buffer=buffer,
                unabsorbed_supply_term=supply_deduction,core_deflator=num(t,"coreD"),
                price_pressure=num(r,"implicit_gdp_deflator")/num(t,"coreD")-1,
                c5_other_double_difference=num(c5old[k[-1],],"c5_other"))
        fixed.append(dict(zip(KEY,k),**{m:num(r,m) for m in METRICS},reference_only=r["reference_only"],
            signed_gap=num(r,"desired_real_trn")-num(r,"supply_potential_real_trn"),**components))
    save(out,"Baseline_36_Series.csv",fixed)
    save(out,"F_Post_Recovery_Trace.csv",[r for r in fixed if r["policy"]=="F" and "C_state" in r])
    physical=json.loads(blob("5fa8272deacc7adc14b9229e66a8e55cc3ec73d5",
        "handoff/chatgpt-capital-recovery-addon-20261207/Parameters.json"))
    exp=index(read((native/"Annual_MARKET_REALLOC.csv").read_bytes()))
    trace=index(read((native/"Market_Trace.csv").read_bytes()))
    c5=index(read((native/"C5_MARKET_REALLOC.csv").read_bytes()))
    fiscal=read((native/"Fiscal_MARKET_REALLOC.csv").read_bytes())
    assert set(exp)==set(trace)==set(c5) and len(exp)==180 and len(fiscal)==720
    for r in fiscal:
        ck(num(r,"debt_close"),num(r,"debt_open")+num(r,"net_financing"))
        ck(num(r,"assets_close"),num(r,"assets_open")+num(r,"asset_acquisition")-num(r,"asset_drawdown"))
    vals=[]
    # Common 3× core-output capital replacement proxy, used only to check
    # that a negative order shift fits the available gross maintenance base.
    maintenance_ratio=3.0
    for k,r in sorted(exp.items()):
        t=trace[k]
        y=k[-1]
        fixed=baseline[k]
        realized=num(r,GDP)
        demand=num(r,"desired_real_trn")
        cap=num(r,"supply_potential_real_trn")
        ck(realized,min(demand,cap))
        ck(realized,num(c5[k],GDP))
        signal=num(t,"lagged_signed_gap")
        limit=num(t,"budget_limit")
        flow=num(t,"investment_real")
        ck(flow,max(-limit,min(limit,.05*signal)))
        ck(flow+num(t,"counterpart_consumption_real"),0)
        ck(num(t,"stock_close"),num(t,"stock_open")*(1-num(t,"depreciation"))+flow)
        ck(num(t,"service_real"),num(t,"stock_open")*(1-num(t,"depreciation"))*num(t,"capital_yield"))
        ck(num(t,"signed_gap"),demand-cap)
        assert num(t,"stock_close")+num(t,"core_real")>0 and num(r,"funding_over_nominal_trn")<=1e-9
        d=physical["depreciation"] if y>2026 else 0.
        closed=num(r,"capital_open_real_trn")*(1-d)+physical["productive_pool"]*d-num(r,"displaced_real_trn")+num(r,"repairs_real_trn")-num(r,"damage_tw_real_trn")-num(r,"damage_na_real_trn")
        ck(num(r,"capital_close_real_trn"),closed)
        assert num(r,"work_units")<=min(physical["workforce_annual"],physical["material_annual"])+1e-9
        assert r["resolution_converged"]=="True"
        maintenance=0.
        if y==2026:
            for m in METRICS:
                ck(num(r,m),num(fixed,m))
        else:
            prev=trace[(*k[:-1],y-1)]
            ck(signal,num(prev,"signed_gap"))
            ck(limit,.01*num(exp[(*k[:-1],y-1)],GDP))
            ck(num(t,"stock_open"),num(prev,"stock_close"))
            maintenance=maintenance_ratio*num(prev,"core_real")*num(t,"depreciation")
            assert -flow<=maintenance+1e-8
        assert num(r,"consumption_real_trn")-flow>=0.
        vals.append(dict(zip(KEY,k),**{m:num(r,m) for m in METRICS},signed_gap=demand-cap,
            reported_investment_plus_reallocation=num(r,"investment_real_trn")+flow,
            core_maintenance_proxy_real=maintenance,
            consumption_with_reallocation=num(r,"consumption_real_trn")-flow,
            added_stock=num(t,"stock_close"),investment_reallocation=flow,
            convergence=r["resolution_converged"],**{"delta_"+m:num(r,m)-num(fixed,m) for m in METRICS}))
    save(out,"Experiment_Annual.csv",vals)
    save(out,"Market_Trace.csv",list(trace.values()))
    save(out,"Experiment_C5.csv",list(c5.values()))
    save(out,"Experiment_Central_GFS.csv",[r for r in fiscal if r["scope"]=="CENTRAL"])
    inf=index(vals)
    paired=[]
    for p in ("SQ","F","N3"):
        for y in YEARS:
            bg=inf[(*REP,"BACKGROUND",p,y)]
            cr=inf[(*REP,"COMPOUND",p,y)]
            paired.append(dict(policy=p,year=y,risk_signed=num(cr,GDP)-num(bg,GDP),
                loss_pct=100*(num(cr,GDP)/num(bg,GDP)-1),**{m+"_paired_effect":num(cr,"delta_"+m)-num(bg,"delta_"+m) for m in METRICS}))
    save(out,"Experiment_Paired.csv",paired)
    (out/"Fixed_Inputs.json").write_text(json.dumps(references,indent=2)+"\n",encoding="utf-8")
    for p in ("SQ","F","N3"):
        print(p,"cumulative paired GDP:",sum(num(r,GDP+"_paired_effect") for r in paired if r["policy"]==p))
    print("PASS: 1080 fixed rows; 180 native rows; 720 fiscal rows; signed gap, lag, budget, counterpart, capital, C5, 2026, recovery room and convergence.")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for f in ("repo","native","out"):
        p.add_argument("--"+f,type=Path,required=True)
    a=p.parse_args()
    run(a.repo,a.native,a.out)
