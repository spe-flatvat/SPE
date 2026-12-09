"""Stage the fixed C4.3 controller and add a VAT investment sensitivity."""
import csv
import hashlib
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys

PIN="ceb73d8ae8e2fc5bf5adb77492e9c1d0df74c714"
AUDIT="addec5990b86b8180951de594f9c6f647bc65349"
BASE="handoff/chatgpt-c4-3-household-correction-20261209/"
TRACE="handoff/claude-f-policy-transmission-audit-20261209/Results/F_Transmission_Annual.csv"
HERE=Path(__file__).resolve().parent


def run(repo,scratch,output):
    staged=scratch/"vat_source"
    staged.mkdir(parents=True,exist_ok=True)
    dependencies={}

    def blob(pin,path):
        raw=subprocess.check_output(["git","-C",str(repo),"show",f"{pin}:{path}"])
        dependencies[path]=dict(commit=pin,size=len(raw),sha256=hashlib.sha256(raw).hexdigest())
        return raw

    names=("Launch.py","Household.py","Stage.py","Plan.py","Report.py","Settings.json","Config.json")
    for name in names:
        (staged/name).write_bytes(blob(PIN,BASE+name))
    (staged/"VAT.py").write_bytes((HERE/"VAT.py").read_bytes())
    config=json.loads((staged/"Settings.json").read_bytes())
    experiment=json.loads((HERE/"Settings.json").read_bytes())
    trace=list(csv.DictReader(io.StringIO(blob(AUDIT,TRACE).decode())))
    ref=config["main"]["AC01_AC07"]
    config["main"]={"NONE":config["main"]["NONE"]}
    config["sensitivity"]={}
    for label,condition,path in config["paths"]:
        selected=[row for row in trace if row["path"]==f"{condition}_{path}"]
        assert [int(r["year"]) for r in selected]==list(range(2026,2056))
        for mode,rate in experiment["shares"].items():
            config["limited"][mode+"__"+label]=dict(ref,condition=condition,path=path,vat_investment_share=rate,
                vat_trace=selected,fixed_residual=[float(r["business_benefit_not_traced"]) for r in selected])
    (staged/"Settings.json").write_text(json.dumps(config))
    launcher=staged/"Launch.py"
    code=launcher.read_text().replace('"Household.py","Plan.py","Stage.py","Settings.json","Report.py"', '"Household.py","Plan.py","Stage.py","Settings.json","Report.py","VAT.py"')
    assert code.count('"VAT.py"')==1
    launcher.write_text(code)
    household=staged/"Household.py"
    household.write_text(household.read_text()+"""

from VAT import common_investment
old_common = common
def common(src, factor, adjust):
    return common_investment(old_common(src, factor, adjust), options(), hook)
""")
    report=staged/"Report.py"
    code=report.read_text()
    anchor='        source=trace["sources"]'
    assert code.count(anchor)==1
    code=code.replace(anchor,'''        from VAT import report_rows
        report_rows(item, policy, i, s, t, z, frows, groups[loc][6][i], plan()[1].get(case, {}), near)
'''+anchor)
    code=code.replace("groups[loc]=(sq,n3,f,frows,factor,cells)","groups[loc]=(sq,n3,f,frows,factor,cells,parity)")
    code=code.replace("sq,n3,f,frows,factor,actual=groups[loc]","sq,n3,f,frows,factor,actual,_=groups[loc]")
    report.write_text(code)
    native=scratch/"native"
    if not native.exists():
        subprocess.run([sys.executable,"-B",str(launcher),"--repo",str(repo),"--scratch",str(scratch/"runner"),
            "--checkpoint",str(scratch/"checkpoint"),"--output",str(native),"--parallel","2","--scope","full"],check=True)
    output.mkdir(parents=True,exist_ok=True)
    annual=[]
    invariant_checks=0
    for label,condition,path in config["paths"]:
        fixed={(r["policy"],r["year"]):r for r in csv.DictReader(io.StringIO(blob(PIN,BASE+f"Annual_AC01_AC07_{condition}.csv").decode()))
               if r["path"]==path}
        for mode in experiment["shares"]:
            rows=list(csv.DictReader((native/f"Annual_{mode}__{label}.csv").open()))
            assert len(rows)==90
            for row in rows:
                old=fixed[row["policy"],row["year"]]
                assert tuple(row[k] for k in ("condition","path","policy","year"))==tuple(old[k] for k in ("condition","path","policy","year"))
                if mode=="OFF" or row["policy"]!="F":
                    for key in ("real_gdp_trn","nominal_gdp_trn","pb","investment_real_trn","consumption_real_trn"):
                        assert abs(float(row[key])-float(old[key]))<1e-8, (key,row["policy"],row["year"])
                        invariant_checks+=1
                row["vat_mode"]=mode
                annual.append(row)
    idx={(r["condition"],r["path"],r["policy"],r["year"],r["vat_mode"]):r for r in annual}
    assert len(idx)==len(annual)==1080
    groups={}
    for key,row in idx.items():
        off=idx[(*key[:-1],"OFF")]
        for metric in ("real_gdp_trn","nominal_gdp_trn","unmet_demand_real_trn","desired_real_trn",
                       "investment_model_total_real_trn","investment_policy_increment_real_trn","pb","tax_revenue_trn","conditional_debt"):
            row[metric+"_vs_off"]=float(row[metric])-float(off[metric])
        assert abs(row["desired_real_trn_vs_off"]-row["real_gdp_trn_vs_off"]-
                   row["unmet_demand_real_trn_vs_off"])<1e-8
        groups.setdefault((*key[:3],key[4]),[]).append(row)

    def dump(path,rows):
        with path.open("w",newline="") as f:
            writer=csv.DictWriter(f,list(rows[0]),lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)

    economic=("condition","path","policy","year","vat_mode","real_gdp_trn","nominal_gdp_trn",
        "consumption_real_trn","household_resource_nominal_trn","tax_revenue_trn","pb",
        "conditional_debt","conditional_net_issuance","conditional_uncovered_accrual_need",
        "desired_real_trn","supply_potential_real_trn","unmet_demand_real_trn","binding","implicit_gdp_deflator")
    keep=(*economic,*(k for k in annual[0] if k.startswith(("vat_","investment_model_",
           "investment_policy_","capital_policy_")) or k.endswith("_vs_off")))
    keep=tuple(dict.fromkeys(keep))
    for label,condition,path in config["paths"]:
        rows=[{k:r[k] for k in keep} for r in annual if (r["condition"],r["path"])==(condition,path)]
        assert len(rows)==360
        dump(output/f"Annual_{label}.csv",rows)
    summary=[]
    for (cond,path,policy,mode),rows in groups.items():
        last=next(r for r in rows if r["year"]=="2055")
        summary.append(dict(condition=cond,path=path,policy=policy,vat_mode=mode,
            gdp_2055=last["real_gdp_trn"],gdp_2055_vs_off=last["real_gdp_trn_vs_off"],
            gdp_2055_vs_sq=float(last["real_gdp_trn"])-float(idx[cond,path,"SQ","2055",mode]["real_gdp_trn"]),
            cumulative_gdp_vs_off=sum(r["real_gdp_trn_vs_off"] for r in rows),
            cumulative_desired_vs_off=sum(r["desired_real_trn_vs_off"] for r in rows),
            cumulative_unmet_vs_off=sum(r["unmet_demand_real_trn_vs_off"] for r in rows),
            cumulative_pb_vs_off=sum(r["pb_vs_off"] for r in rows),
            cumulative_tax_vs_off=sum(r["tax_revenue_trn_vs_off"] for r in rows),
            binding_years=sum(int(r["binding"]) for r in rows),
            policy_investment_2055_vs_off=last["investment_policy_increment_real_trn_vs_off"]))
    dump(output/"Summary.csv",summary)
    (output/"Comparison.html").write_text("<meta charset=utf-8><h1>VAT investment sensitivity</h1><pre>"+__import__("html").escape((output/"Summary.csv").read_text())+"</pre>")
    (output/"Dependencies.json").write_text(json.dumps(dependencies,indent=2)+"\n")
    (output/"Validation.json").write_text(json.dumps(dict(status="PASS",annual_rows=1080,
        fixed_off_and_policy_invariance_checks=invariant_checks,demand_delta_identity_checks=len(annual),
        upstream=json.loads((native/"Validation.json").read_bytes())),indent=2)+"\n")
    for journal in sorted((scratch/"runner").glob("*/progress.jsonl"),reverse=True):
        events=[json.loads(line) for line in journal.read_text().splitlines()]
        if any(e.get("event")=="run_end" and e.get("exit_code")==0 for e in events):
            shutil.copyfile(journal,output/"Execution_Log.jsonl")
            break


if __name__=="__main__":
    run(*(Path(x).resolve() for x in sys.argv[1:]))
