"""Compare existing 36 series and the paired native educational ledger experiment."""
import argparse
import csv
import hashlib
import io
import itertools
import json
import math
from pathlib import Path
import subprocess

REQ="a3c61fa9c0082326094c9dca5a8b7833504815eb"
B22="4594ba177cf0b8335c0fee905181fadd7b008a9a"
B2="b64b935878f3641fb32491a106bfde7a2e202f7f"
B1="7b74465a4e6989ef6d1b29700f4bc13d69a399b2"
FIX="afa4cfd7c39bb146fc405811a3d964af48404054"
POL="ed36668086af97f1b7cb43f86f694adab86c3b32"
GRID="6ffd83bb2ce4944ea59690b63e93aca1f6826c40"
REP=("C","NEGATIVE_M05")
KEY=("condition","path","risk_case","policy","year")
YEARS=range(2026,2056)
METRICS=("real_gdp_trn","nominal_gdp_trn","desired_real_trn","supply_potential_real_trn",
         "unmet_demand_real_trn","investment_real_trn","consumption_real_trn","capital_policy_stock_real_trn",
         "capital_service_real_trn","implicit_gdp_deflator","tax_revenue_trn","gg_pb","central_debt",
         "central_interest_paid","central_uncovered_need","household_resource_nominal_trn",
         "backlog_real_trn","repairs_real_trn","public_reconstruction_nominal_trn","resource_room_nominal_trn")

def rows(data):
    return list(csv.DictReader(io.StringIO(data.decode())))

def num(row,field):
    return float(row[field])

def index(data, fields=KEY):
    result={tuple(int(r[k]) if k=="year" else r[k] for k in fields):r for r in data}
    assert len(result)==len(data)
    return result

def close(a,b,abs_tol=2e-7):
    assert math.isclose(a,b,abs_tol=abs_tol,rel_tol=2e-10),(a,b)

def write(root,name,data):
    with (root/name).open("w",newline="",encoding="utf-8") as stream:
        writer=csv.DictWriter(stream,list(dict.fromkeys(k for r in data for k in r)),lineterminator="\n")
        writer.writeheader()
        writer.writerows({k:format(v,".13g") if isinstance(v,float) else v for k,v in row.items()} for row in data)

def run(repo,raw,native,out):
    refs=[]
    def blob(pin,path):
        payload=subprocess.check_output(["git","-C",str(repo),"cat-file","blob",f"{pin}:{path}"])
        refs.append(dict(commit=pin,path=path,bytes=len(payload),sha256=hashlib.sha256(payload).hexdigest()))
        return payload
    base="handoff/rp024-model-integration-recalculation-20261214/"
    s22="handoff/rp024-f-crisis-gdp-cause-analysis-20261215/"
    b1="handoff/rp024-policy-connection-completion-20261214/"
    for pin,path in [
        (REQ,"handoff/rp024-supply-capacity-transmission-request-20261215/Request.md"),
        (B2,"handoff/rp024-risk-deterioration-analysis-20261214/Report.md"),
        (B22,s22+"Report.md"),
        (B1,b1+"Report.md"),
        (FIX,base+"Dependencies.json"),
        ("5fc2ccdac6328feb5511e0ce3bc8528c6f64ade0","handoff/claude-rp024-recalculation-check-20261214/Report.md"),
        ("9b687e8c56206df5f28eb7eb9b06651f74f46204","handoff/chatgpt-common-integrated-runner-20261211/Run.py"),
        (GRID,"handoff/f-education-20261121/Inputs.json"),
        (GRID,"handoff/f-education-20261121/Model.py"),
        (GRID,"handoff/f-text-aligned-20261117/SPE_F_Text_Model_DRAFT_20261117.py"),
        (GRID,"handoff/chatgpt-n3-native-vs-diagnostic-separation-20261123/Resolved_Separation_Runtime.py.txt"),
        *((POL,"policies/"+n+".md") for n in ("StatusQuo","FreedomPolicies","New3linesPolicies"))]:
        blob(pin,path)
    a=index(rows((raw/"Annual_candidate.csv").read_bytes()))
    c5=index(rows((raw/"C5_candidate.csv").read_bytes()))
    fixed=index([r for r in rows(blob(FIX,base+"Annual.csv")) if r["scenario"]=="candidate"])
    b1annual=index(rows(blob(B1,b1+"Integrated_Annual.csv")))
    bridge22=index(rows(blob(B22,s22+"Formula_Trace.csv")),("risk_case","policy","year"))
    assert len(a)==1080 and set(a)==set(c5)==set(fixed)==set(b1annual)
    annually=[]
    for k,r in sorted(a.items()):
        f=fixed[k]
        for m in ("real_gdp_trn","nominal_gdp_trn","tax_revenue_trn","central_debt","gg_pb","backlog_real_trn","unmet_demand_real_trn"):
            close(num(r,m),num(f,m))
            if k[3]!="N3":
                close(num(r,m),num(b1annual[k],m))
        z=c5[k]
        close(num(z,"real_gdp_trn"),num(r,"real_gdp_trn"))
        cap=num(r,"supply_potential_real_trn")
        desired=num(r,"desired_real_trn")
        close(min(cap,desired),num(r,"real_gdp_trn"))
        bg=a[(*k[:2],"BACKGROUND",*k[3:])]
        y=num(r,"real_gdp_trn")
        y0=num(bg,"real_gdp_trn")
        annually.append(dict(zip(KEY,k),**{m:num(r,m) for m in METRICS},risk_delta=y-y0,
            risk_pct=100*(y/y0-1),binding=desired>cap,capacity_less_desired=cap-desired,
            c5_policy_core_vs_sq=num(z,"supply_side_core"),c5_policy_supply_vs_sq=num(z,"supply_absorbed"),
            c5_other_vs_sq=num(z,"demand_other"),c5_other_desired_vs_sq=num(z,"demand_other")+
              num(r,"unmet_demand_real_trn")-num(a[(*k[:3],"SQ",k[-1])],"unmet_demand_real_trn"),
            reference_only=r["resolution_converged"]=="False"))
    write(out,"Annual_Supply_Comparison.csv",annually)
    ref22=index(rows(blob(B22,s22+"C5_Reconstruction.csv")),("year",))
    for y in YEARS:
        for risk,p in itertools.product(("BACKGROUND","COMPOUND"),("SQ","F")):
            rr=a[(*REP,risk,p,y)]
            bz=bridge22[risk,p,y]
            close(num(rr,"supply_potential_real_trn"),num(bz,"capacity"))
        contrast=lambda key:(num(a[(*REP,"COMPOUND","F",y)],key)-num(a[(*REP,"BACKGROUND","F",y)],key)
                            -num(a[(*REP,"COMPOUND","SQ",y)],key)+num(a[(*REP,"BACKGROUND","SQ",y)],key))
        close(contrast("unmet_demand_real_trn"),num(ref22[y,],"extra_unmet"))
    physical=json.loads(blob("5fa8272deacc7adc14b9229e66a8e55cc3ec73d5",
        "handoff/chatgpt-capital-recovery-addon-20261207/Parameters.json"))
    exp=index(rows((native/"Annual_FACILITY_LEDGER.csv").read_bytes()))
    c5exp=index(rows((native/"C5_FACILITY_LEDGER.csv").read_bytes()))
    assert len(exp)==180 and set(exp)==set(c5exp)
    trace=index([r for r in rows((native/"F_Direct.csv").read_bytes()) if r["scenario"]=="FACILITY_LEDGER"],("risk_case","year"))
    assert len(trace)==60
    derivative=[]
    for k,r in sorted(exp.items()):
        b=a[k]
        for m in METRICS:
            if k[3]!="F" or k[-1]==2026:
                close(num(r,m),num(b,m))
        val=num(r,"real_gdp_trn")
        close(val,num(c5exp[k],"real_gdp_trn"))
        close(val,min(num(r,"desired_real_trn"),num(r,"supply_potential_real_trn")))
        opening=num(r,"capital_open_real_trn")
        dep=physical["depreciation"] if k[-1]>2026 else 0.
        replacement=physical["productive_pool"]*dep-num(r,"displaced_real_trn")
        close(num(r,"capital_close_real_trn"),opening*(1-dep)+replacement+num(r,"repairs_real_trn")
              -num(r,"damage_tw_real_trn")-num(r,"damage_na_real_trn"))
        assert r["resolution_converged"]=="True" and num(r,"funding_over_nominal_trn")<=1e-9
        derivative.append(dict(zip(KEY,k),**{m:num(r,m) for m in METRICS},
            **{"delta_"+m:num(r,m)-num(b,m) for m in METRICS},converged=True,
            resolution_iterations=int(r["resolution_iterations"])))
    for risk in ("BACKGROUND","COMPOUND"):
        prev=None
        for y in YEARS:
            r=trace[risk,y]
            x=lambda f:num(r,f)
            if prev:
                close(x("facility_tag_open"),num(prev,"facility_tag_close"))
                close(x("facility_physical_open"),num(prev,"facility_physical_close"))
                close(x("facility_filtered_real"),(1-x("investment_smoothing"))*num(prev,"facility_filtered_real")
                      +x("investment_smoothing")*x("facility_flow_real"))
            close(x("facility_tag_close"),(1-x("capital_depreciation"))*x("facility_tag_open")+x("facility_filtered_real"))
            close(x("facility_physical_close"),(1-x("facility_depreciation"))*x("facility_physical_open")+x("facility_flow_real"))
            close(x("facility_service_net"),x("facility_service_new")-x("facility_service_old"))
            prev=r
    fiscal=rows((native/"Fiscal_FACILITY_LEDGER.csv").read_bytes())
    assert len(fiscal)==720
    for r in fiscal:
        close(num(r,"debt_close"),num(r,"debt_open")+num(r,"net_financing"))
        close(num(r,"assets_close"),num(r,"assets_open")+num(r,"asset_acquisition")-num(r,"asset_drawdown"))
    diffs=[]
    for y in YEARS:
        bg=(*REP,"BACKGROUND","F",y)
        cs=(*REP,"COMPOUND","F",y)
        metric_names=("real_gdp_trn","desired_real_trn","supply_potential_real_trn","unmet_demand_real_trn","gg_pb",
                      "central_debt","central_uncovered_need","household_resource_nominal_trn","backlog_real_trn")
        r=dict(year=y)
        for m in metric_names:
            db=num(exp[bg],m)-num(a[bg],m)
            dc=num(exp[cs],m)-num(a[cs],m)
            r.update({m+"_delta_bg":db,m+"_delta_crisis":dc,m+"_paired_effect":dc-db})
        r.update(gdp_risk_pct_experiment=100*(num(exp[cs],"real_gdp_trn")/num(exp[bg],"real_gdp_trn")-1))
        diffs.append(r)
    write(out,"Experiment_Annual.csv",derivative)
    write(out,"Facility_Stock_Trace.csv",list(trace.values()))
    write(out,"Experiment_Paired.csv",diffs)
    write(out,"Experiment_C5.csv",list(c5exp.values()))
    (out/"Fixed_Inputs.json").write_text(json.dumps(refs,indent=2)+"\n",encoding="utf-8")
    print("PASS: 1,080 fixed keys, 180 native keys, 720 fiscal rows, 60 facility stock traces, C5/GFS/stock/room and 2026")
    print("Paired F cumulative real GDP change:",sum(r["real_gdp_trn_paired_effect"] for r in diffs))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("repo","raw","native","out"):
        p.add_argument("--"+key,type=Path,required=True)
    a=p.parse_args()
    run(a.repo,a.raw,a.native,a.out)
