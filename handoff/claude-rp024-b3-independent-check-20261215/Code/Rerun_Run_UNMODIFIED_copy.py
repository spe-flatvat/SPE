"""Run mutually exclusive BASE, FACILITY or FEEDBACK on the B1 native foundation."""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

PIN="afa4cfd7c39bb146fc405811a3d964af48404054"
DIR="handoff/rp024-model-integration-recalculation-20261214"

def replace(source,old,new):
    if source.count(old)!=1:
        raise ValueError(old)
    return source.replace(old,new)

B1="7b74465a4e6989ef6d1b29700f4bc13d69a399b2"
B23="a913eda56263460b40940c3c0ee5445117642218"
B24="aed2efb782cec396f2554efbd5286508449e2f1f"
ASSETS={
    "Facility.py":(B23,"handoff/rp024-supply-capacity-transmission-20261215/Facility.py"),
    "Market.py":(B24,"handoff/rp024-common-supply-feedback-20261215/Market.py"),
    "Reviews.csv":(B1,"handoff/rp024-policy-connection-completion-20261214/N3_Reviews.csv"),
}

def pinned(repo,pin,path):
    return subprocess.check_output(["git","-C",str(repo),"cat-file","blob",f"{pin}:{path}"])

def run(repo,scratch,out,choice):
    scratch.mkdir(exist_ok=True,parents=True)
    with TemporaryDirectory(dir=scratch) as temp:
        base=Path(temp)
        for name in ("Run.py","Settings.json","Schedule.py"):
            (base/name).write_bytes(subprocess.check_output(
                ["git","-C",str(repo),"cat-file","blob",f"{PIN}:{DIR}/{name}"]))
        asset_data={name:pinned(repo,pin,path) for name,(pin,path) in ASSETS.items()}
        schedules={}
        for row in csv.DictReader(io.StringIO(asset_data.pop("Reviews.csv").decode())):
            if row["scenario"]=="INTEGRATED":
                group="|".join((row["condition"],row["path"],row["risk_case"]))
                schedules.setdefault(group,{})[row["year"]]=float(row["trial_rate"])
        assert len(schedules)==12
        for name,data in asset_data.items():
            (base/name).write_bytes(data)
        (base/"Trial_Rates.json").write_text(json.dumps(schedules,sort_keys=True))
        (base/"Choice.txt").write_text(choice)
        entry=base/"Run.py"
        src=entry.read_text()
        src=replace(src,'    source = blob("Run.py").decode()', '''    source = blob("Run.py").decode()
    source = source.replace('capital_policy_stock=r.get("K")', 'market_terms=r.get("b24_terms"), facility_terms=r.get("b22_terms"), capital_policy_stock=r.get("K")')''')
        src=replace(src,'    export = blob("Export.py").decode()',
                    '    export = blob("Export.py").decode().replace(\'("candidate","c43_replay")\',\'("candidate","c43_replay","BASE","FACILITY","FEEDBACK")\')')
        src=replace(src,'                self.residuals = {}',r'''                self.residuals = {}
                self.choice=(HERE/"Choice.txt").read_text()
                self.trial=json.loads((HERE/"Trial_Rates.json").read_text())
                runtime=support/"Runtime_Sens.py"
                text=runtime.read_text()
                hook="                    source = adapt(source, factors, prices, growth, mode)"
                assert text.count(hook)==1
                if self.choice!="BASE":
                    which="Market" if self.choice=="FEEDBACK" else "Facility"
                    extra="\n                    from "+which+" import instrument\n                    source = instrument(source)"
                    text=text.replace(hook,hook+extra)
                    marker="'lg','Hprev','hh_trace']"
                    assert text.count(marker)==1
                    text=text.replace(marker,"'lg','Hprev','hh_trace','b24_terms','b22_terms']")
                if self.choice=="FEEDBACK":
                    sq_marker="        source = adapt(original(source, settings), factors, prices, growth, mode)"
                    assert text.count(sq_marker)==1
                    text=text.replace(sq_marker,sq_marker+"\n        from Market import instrument\n"
                                      "        if settings.get('id')=='SQ_COMMON_ON': source=instrument(source)")
                    text=text.replace("'growth']","'growth','b24_terms']")
                    from importlib.util import spec_from_file_location,module_from_spec
                    spec=spec_from_file_location("b3_market",HERE/"Market.py")
                    module=module_from_spec(spec);spec.loader.exec_module(module)
                    n3=root/"tree/handoff/chatgpt-n3-native-vs-diagnostic-separation-20261123/Resolved_Separation_Runtime.py.txt"
                    n3.write_text(module.instrument_n3(n3.read_text()))
                anchor="    original_base = runner.base"
                assert text.count(anchor)==1
                text=text.replace(anchor, """
    trial = json.loads(os.environ.get("SPE_RISK_OPTIONS", "{}")).get("b3_rates", {})
    original_rates=runner.V.sq_rates
    def b3_rates(year,settings):
        standard,food=original_rates(year,settings)
        standard=trial.get(str(year),standard)
        return standard,food if year<2030 else standard
    runner.V.sq_rates=b3_rates
"""+anchor)
                runtime.write_text(text)
                for name in ("Facility.py","Market.py"):
                    shutil.copyfile(HERE/name,support/name)
                self.signatures=[integrated.digest(integrated.packed(
                    [self.signatures,self.choice,self.trial,*[
                    integrated.digest((HERE/name).read_bytes()) for name in ("Facility.py","Market.py")]]))]
''')
        src=replace(src,'                options["rp024_schedule"] = mode["schedule"]','''                options["rp024_schedule"] = mode["schedule"]
                selection=mode.get("b3_choice")
                if selection:
                    options["b3_rates"]=self.trial["|".join((condition,path,risk))]
                options["b22_variant"]="FACILITY_LEDGER" if selection=="FACILITY" else "OFF"
                options["b24_on"]=selection=="FEEDBACK"''')
        start=src.index("            pending =")
        end=src.index("            def execute(job):",start)
        src=src[:start]+'''            label=model.choice
            pending=[(label,c,p,risk,dict(revised,b3_choice=label))
                     for c,p in jobs for risk in risks]
'''+src[end:]
        src=replace(src,'            publish(model, fixed, groups, output, "B")','''            publish(model, fixed, groups, output, "B")
            direct=[]
            for (label,c,p,risk,_), answer in groups:
                if label=="VAT_OFF":
                    continue
                for policy in ("SQ","F","N3"):
                    for row in answer[policy][0]["traces"][policy]:
                        terms=row["facility_terms"] if label=="FACILITY" else row["market_terms"]
                        if terms is not None:
                            direct.append(dict(scenario=label,condition=c,path=p,risk_case=risk,policy=policy,
                                               year=row["year"],**terms))
            if direct:
                write_csv(output/"Intervention_Trace.csv",direct)''')
        entry.write_text(src)
        subprocess.run(["python","-B",str(entry),"--repo",str(repo),"--scratch",str(scratch),
                        "--output",str(out)]+(["--representative"] if choice=="BASE" else []),check=True)

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for arg in ("repo","scratch","out"):
        parser.add_argument("--"+arg,type=Path,required=True)
    parser.add_argument("--model",choices=("BASE","FACILITY","FEEDBACK"),default="BASE")
    a=parser.parse_args()
    run(a.repo.resolve(),a.scratch.resolve(),a.out.resolve(),a.model)
