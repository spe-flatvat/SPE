"""Rebuild fixed risk comparisons and evaluate paired native interventions."""
import argparse
import csv
import hashlib
import io
import itertools
import json
import math
from pathlib import Path
import subprocess

B2="b64b935878f3641fb32491a106bfde7a2e202f7f"
B1="7b74465a4e6989ef6d1b29700f4bc13d69a399b2"
BASE="afa4cfd7c39bb146fc405811a3d964af48404054"
B2DIR="handoff/rp024-risk-deterioration-analysis-20261214/"
BASE_DIR="handoff/rp024-model-integration-recalculation-20261214/"
KEY=("condition","path","risk_case","policy","year")
REP=("C","NEGATIVE_M05")
BG="BACKGROUND"
GDP="real_gdp_trn"
YRS=range(2026,2056)
RISKS=("TAIWAN","NANKAI","COMPOUND")
MODES=("TRACE","F_CAPACITY_1PP","F_NO_RECON_DEMAND","F_BOTH")
POLICIES=("SQ","F","N3")

def num(row,key):
    return float(row[key])

def ck(a,b,eps=2e-7):
    assert math.isclose(a,b,abs_tol=eps,rel_tol=1e-11),(a,b)

def rows(data):
    return list(csv.DictReader(io.StringIO(data.decode())))

def index(iterable,keys=KEY):
    a={}
    for row in iterable:
        k=tuple(int(row[f]) if f=="year" else row[f] for f in keys)
        assert k not in a,k
        a[k]=row
    return a

def save(root,name,data):
    assert data
    with (root/name).open("w",newline="",encoding="utf-8") as handle:
        w=csv.DictWriter(handle,list(dict.fromkeys(k for row in data for k in row)),lineterminator="\n")
        w.writeheader()
        w.writerows({k:format(v,".14g") if isinstance(v,float) else v for k,v in r.items()} for r in data)

def run(repo,native,out):
    deps=[]
    def fixed(commit,path):
        b=subprocess.check_output(["git","-C",str(repo),"cat-file","blob",f"{commit}:{path}"])
        deps.append(dict(commit=commit,path=path,size=len(b),sha256=hashlib.sha256(b).hexdigest()))
        return b
    fixed("ecd7cebac3624ea0db5a2f2c523aa738452487fe","handoff/rp024-f-crisis-gdp-cause-analysis-request-20261215/Request.md")
    fixed("5fc2ccdac6328feb5511e0ce3bc8528c6f64ade0","handoff/claude-rp024-recalculation-check-20261214/Report.md")
    fixed("9b687e8c56206df5f28eb7eb9b06651f74f46204","handoff/chatgpt-common-integrated-runner-20261211/Run.py")
    for f in ("FreedomPolicies","StatusQuo","New3linesPolicies"):
        fixed("ed36668086af97f1b7cb43f86f694adab86c3b32","policies/"+f+".md")
    fixed("ed36668086af97f1b7cb43f86f694adab86c3b32","docs/CommonRiskEvents.md")
    fixed(BASE,BASE_DIR+"Dependencies.json")
    baseline=index(rows(fixed(B2,B2DIR+"Annual_Comparison.csv")))
    older=index(r for r in rows(fixed(BASE,BASE_DIR+"Annual.csv")) if r["scenario"]=="candidate")
    b1=index(rows(fixed(B1,"handoff/rp024-policy-connection-completion-20261214/Integrated_Annual.csv")))
    c5base=index(rows(fixed(B2,B2DIR+"C5_Trace.csv")))
    sensitivity=rows(fixed(B2,B2DIR+"Sensitivity.csv"))
    assert set(baseline)==set(b1)==set(older) and len(b1)==1080
    for k,r in baseline.items():
        ck(num(r,GDP),num(older[k],GDP))
        if k[3]!="N3":
            for name in (GDP,"nominal_gdp_trn","tax_revenue_trn","gg_pb","central_debt","backlog_real_trn"):
                ck(num(older[k],name),num(b1[k],name))
            assert older[k]["resolution_converged"]==b1[k]["resolution_converged"]
            if k[3]=="F" and k[-1]>=2036:
                assert num(b1[k],"f_increment_household_return")==num(b1[k],"f_transition_debt_repayment")==0
    comparisons=[]
    groups={}
    for k,row in sorted(baseline.items()):
        route,r,p,y=k[:2],k[2],k[3],k[4]
        bg=baseline[(*route,BG,p,y)]
        actual,control=num(row,GDP),num(bg,GDP)
        signed=actual-control
        f,s=(baseline[(*route,r,g,y)] for g in ("F","SQ"))
        fb,sb=(baseline[(*route,BG,g,y)] for g in ("F","SQ"))
        fbg,sbg=num(fb,GDP),num(sb,GDP)
        sf=num(f,GDP)-fbg
        ss=num(s,GDP)-sbg
        rate_s=ss/sbg
        size=(fbg-sbg)*rate_s
        responsiveness=fbg*(sf/fbg-rate_s)
        residual=sf-ss-size-responsiveness
        ck(residual,0)
        q=dict(zip(KEY,k),real_gdp=actual,background_real_gdp=control,change=signed,
            signed_pct=100*signed/control,loss=max(0.,-signed),reference_only=row["converged"]=="False",
            f_minus_sq_crisis=num(f,GDP)-num(s,GDP),f_minus_sq_background=fbg-sbg,
            f_minus_sq_change=sf-ss,size_effect_at_sq_rate=size,sensitivity_effect=responsiveness,residual=residual)
        comparisons.append(q)
        groups.setdefault(k[:-1],[]).append(q)
    summary=[]
    for k,g in groups.items():
        denom=sum(r["background_real_gdp"] for r in g)
        summary.append(dict(zip(KEY[:-1],k),baseline_gdp_sum=denom,
            cumulative_signed=sum(r["change"] for r in g),cumulative_loss=sum(r["loss"] for r in g),
            cumulative_signed_pct=100*sum(r["change"] for r in g)/denom,
            cumulative_loss_pct=100*sum(r["loss"] for r in g)/denom,
            size_effect=sum(r["size_effect_at_sq_rate"] for r in g),
            sensitivity_effect=sum(r["sensitivity_effect"] for r in g),reference_only=any(r["reference_only"] for r in g)))
    save(out,"Annual_Comparison.csv",comparisons)
    save(out,"Cumulative.csv",summary)

    output={}
    for mode in MODES:
        output[mode]=index(rows((native/f"Annual_{mode}.csv").read_bytes()))
    direct=index(rows((native/"F_Direct.csv").read_bytes()),("scenario","risk_case","year"))
    assert len(direct)==270
    native_c5=index(rows((native/"C5_TRACE.csv").read_bytes()))
    formulas=[]
    decomposition=[]
    native_rows=[]
    for mode,a in output.items():
        assert len(a)==180
        fs=rows((native/f"Fiscal_{mode}.csv").read_bytes())
        assert len(fs)==720
        for r in fs:
            ck(num(r,"debt_close"),num(r,"debt_open")+num(r,"net_financing"))
            ck(num(r,"assets_close"),num(r,"assets_open")+num(r,"asset_acquisition")-num(r,"asset_drawdown"))
        for k,r in sorted(a.items()):
            if mode=="TRACE" or k[3]=="SQ" or k[4]==2026:
                for f in (GDP,"nominal_gdp_trn","tax_revenue_trn","central_debt","gg_pb","backlog_real_trn"):
                    ck(num(r,f),num(older[k],f))
            assert r["resolution_converged"]=="True" and num(r,"funding_over_nominal_trn")<=1e-9
            terms=("central_debt","central_interest_paid","central_uncovered_need","gg_pb","backlog_real_trn",
                   "public_reconstruction_nominal_trn","resource_room_nominal_trn","resolution_iterations")
            native_rows.append(dict(scenario=mode,**dict(zip(KEY,k)),gdp=num(r,GDP),
                desired=num(r,"desired_real_trn"),capacity=num(r,"supply_potential_real_trn"),
                unmet=num(r,"unmet_demand_real_trn"),converged=True,**{n:num(r,n) for n in terms}))
    for y in YRS:
        statements={}
        for risk in (BG,"COMPOUND"):
            for p in ("SQ","F"):
                k=(*REP,risk,p,y)
                r=output["TRACE"][k]
                excess=num(r,"unmet_demand_real_trn")
                row=dict(risk_case=risk,policy=p,year=y,gdp=num(r,GDP),desired=num(r,"desired_real_trn"),
                    capacity=num(r,"supply_potential_real_trn"),unmet=excess,
                    reconstruction_real=num(r,"reconstruction_net_demand_real_trn"))
                ck(row["gdp"],row["desired"]-excess)
                trace=direct["TRACE",risk,y]
                x={f:num(trace,f) for f in trace if f not in ("scenario","condition","path","risk_case","year")}
                bridge=native_c5[(*REP,risk,"F",y)]
                if p=="SQ":
                    row.update(coreY=x["coreY"]-num(bridge,"supply_side_core"),
                        C=x["C"]-num(bridge,"demand_C"),I=x["I"]-num(bridge,"demand_I"),
                        absorption=x["absorption"],
                        raw_supply=x["raw_supply"]-num(bridge,"supply_absorbed")/x["absorption"])
                else:
                    modeled=x["coreY"]+x["absorption"]*x["raw_supply"]+x["C"]+x["I"]+x["education_nom"]/x["coreD"]+x["education_level"]+x["finite"]+(x["education_service_nom"]+x["medical_service_nom"])/x["coreD"]
                    ck(modeled,row["desired"])
                    ck(x["capacity"],row["capacity"])
                    row.update({f:v for f,v in x.items() if f not in row})
                    row["education_service_real"]=x["education_service_nom"]/x["coreD"]
                    row["medical_service_real"]=x["medical_service_nom"]/x["coreD"]
                    row["finite_except_reconstruction"]=x["finite"]-row["reconstruction_real"]
                row["direct_other_desired"]=row["desired"]-row["coreY"]-row["C"]-row["I"]-row["absorption"]*row["raw_supply"]
                formulas.append(row)
                statements[risk,p]=row
        def contrast(f):
            return statements["COMPOUND","F"][f]-statements[BG,"F"][f]-statements["COMPOUND","SQ"][f]+statements[BG,"SQ"][f]
        c5=c5base[(*REP,"COMPOUND","F",y)]
        other=num(c5,"demand_other")
        unmet=contrast("unmet")
        pre=other+unmet
        ck(pre,contrast("direct_other_desired"))
        net=contrast("gdp")
        ck(net,num(c5,"d_real")-num(c5,"sq_common_delta"))
        ck(net,sum(num(c5,f) for f in ("demand_C","demand_I","supply_effect","demand_other"))+
           num(c5,"accounting_residual"))
        decomposition.append(dict(year=y,extra_gdp=net,extra_desired=contrast("desired"),
            extra_unmet=unmet,c5_other=other,pre_capacity_other=pre,
            c5_consumption=num(c5,"demand_C"),c5_investment=num(c5,"demand_I"),
            c5_supply=num(c5,"supply_effect"),extra_reconstruction=contrast("reconstruction_real")))
    save(out,"Formula_Trace.csv",formulas)
    save(out,"C5_Reconstruction.csv",decomposition)
    save(out,"Native_Annual.csv",native_rows)
    save(out,"Native_F_Direct.csv",list(direct.values()))
    experiments=[]
    for mode,a in output.items():
        for y in YRS:
            def gd(raw,r,p):
                return num(raw[(*REP,r,p,y)],GDP)
            bg=gd(a,BG,"F")
            cs=gd(a,"COMPOUND","F")
            ref=output["TRACE"]
            d_bg=bg-gd(ref,BG,"F")
            d_cs=cs-gd(ref,"COMPOUND","F")
            extra=cs-bg-(gd(ref,"COMPOUND","SQ")-gd(ref,BG,"SQ"))
            rec=dict(experiment=mode,year=y,f_bg=bg,f_crisis=cs,f_crisis_minus_bg=cs-bg,
                extra_vs_sq=extra,change_in_bg=d_bg,change_in_crisis=d_cs,paired_effect=d_cs-d_bg)
            experiments.append(rec)
    save(out,"Native_Paired_Effects.csv",experiments)
    chosen={m:[r for r in experiments if r["experiment"]==m] for m in MODES}
    pair_summary=[]
    for mode,data in chosen.items():
        pair_summary.append(dict(experiment=mode,paired_2031=data[5]["paired_effect"],
            paired_cumulative=sum(r["paired_effect"] for r in data),
            crisis_change_cumulative=sum(r["change_in_crisis"] for r in data),
            background_change_cumulative=sum(r["change_in_bg"] for r in data),
            f_loss_cumulative=sum(r["f_crisis_minus_bg"] for r in data),
            extra_f_loss_vs_sq=sum(r["extra_vs_sq"] for r in data)))
    for row in pair_summary:
        row["interaction_2031"]=row["paired_2031"]-sum(r["paired_2031"] for r in pair_summary[1:3]) if row["experiment"]=="F_BOTH" else ""
        row["interaction_cumulative"]=row["paired_cumulative"]-sum(r["paired_cumulative"] for r in pair_summary[1:3]) if row["experiment"]=="F_BOTH" else ""
    save(out,"Native_Summary.csv",pair_summary)
    save(out,"Existing_Sensitivity_F.csv",[r for r in sensitivity if r["policy"]=="F"])
    (out/"Fixed_Inputs.json").write_text(json.dumps(deps,indent=2)+"\n",encoding="utf-8")
    print("PASS 1080 fixed keys; B1/B2 SQ/F six target metrics and flags; eight native runs in four matched pairs, 1440 keys and 5760 fiscal rows; trace and capacity identities.")
    print("C5/required test, 2031:",decomposition[5])

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for flag in ("repo","native","out"):
        parser.add_argument("--"+flag,type=Path,required=True)
    a=parser.parse_args()
    run(a.repo,a.native,a.out)
