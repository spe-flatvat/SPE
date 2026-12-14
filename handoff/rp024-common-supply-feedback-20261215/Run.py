"""Run a common lagged private-investment reallocation in native SQ, F and N3."""
import argparse
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

PIN="afa4cfd7c39bb146fc405811a3d964af48404054"
DIR="handoff/rp024-model-integration-recalculation-20261214"

def replace(source,old,new):
    if source.count(old)!=1:
        raise ValueError(old)
    return source.replace(old,new)

def run(repo,scratch,out):
    scratch.mkdir(exist_ok=True,parents=True)
    with TemporaryDirectory(dir=scratch) as temp:
        base=Path(temp)
        for name in ("Run.py","Settings.json","Schedule.py"):
            (base/name).write_bytes(subprocess.check_output(
                ["git","-C",str(repo),"cat-file","blob",f"{PIN}:{DIR}/{name}"]))
        entry=base/"Run.py"
        src=entry.read_text()
        src=replace(src,'    source = blob("Run.py").decode()', '''    source = blob("Run.py").decode()
    source = source.replace('capital_policy_stock=r.get("K")', 'market_terms=r.get("b24_terms"), capital_policy_stock=r.get("K")')''')
        src=replace(src,'                self.residuals = {}','''                self.residuals = {}
                runtime = support/"Runtime_Sens.py"
                text = runtime.read_text()
                hook = "                    source = adapt(source, factors, prices, growth, mode)"
                assert text.count(hook)==1
                extra = (
                    "\\n                    from Market import instrument\\n"
                    "                    source = instrument(source)"
                )
                text = text.replace(hook,hook+extra)
                marker = "'lg','Hprev','hh_trace']"
                assert text.count(marker)==1
                sq_marker = "        source = adapt(original(source, settings), factors, prices, growth, mode)"
                assert text.count(sq_marker)==1
                text=text.replace(sq_marker, sq_marker+
                    "\\n        from Market import instrument\\n"
                    "        if settings.get('id')=='SQ_COMMON_ON': source=instrument(source)")
                sq_keys="'growth']"
                assert text.count(sq_keys)==1
                text=text.replace(sq_keys,"'growth','b24_terms']")
                runtime.write_text(text.replace(marker,"'lg','Hprev','hh_trace','b24_terms']"))
                shutil.copyfile(HERE/"Market.py",support/"Market.py")
                from importlib.util import spec_from_file_location, module_from_spec
                spec=spec_from_file_location("b24_local",HERE/"Market.py")
                module=module_from_spec(spec)
                spec.loader.exec_module(module)
                n3_path=root/"tree/handoff/chatgpt-n3-native-vs-diagnostic-separation-20261123/Resolved_Separation_Runtime.py.txt"
                n3_path.write_text(module.instrument_n3(n3_path.read_text()))
                self.signatures=[integrated.digest(integrated.packed(
                    [self.signatures,integrated.digest((HERE/"Market.py").read_bytes())]))]
''')
        src=replace(src,'                options["rp024_schedule"] = mode["schedule"]','''                options["rp024_schedule"] = mode["schedule"]
                options["b24_on"]=mode.get("b24_on",False)''')
        start=src.index("            pending =")
        end=src.index("            def execute(job):",start)
        src=src[:start]+'''            c,p=jobs[0]
            pending=[(label,c,p,risk,dict(revised,b24_on=True))
                     for label in ("MARKET_REALLOC",)
                     for risk in ("BACKGROUND","COMPOUND")]
'''+src[end:]
        src=replace(src,'            publish(model, fixed, groups, output, "B")','''            publish(model, fixed, groups, output, "B")
            direct=[]
            for (label,c,p,risk,_), answer in groups:
                if label!="MARKET_REALLOC":
                    continue
                for policy in ("SQ","F","N3"):
                    for row in answer[policy][0]["traces"][policy]:
                        direct.append(dict(scenario=label,condition=c,path=p,risk_case=risk,policy=policy,
                                           year=row["year"],**row["market_terms"]))
            write_csv(output/"Market_Trace.csv",direct)''')
        entry.write_text(src)
        (base/"Market.py").write_bytes(Path(__file__).with_name("Market.py").read_bytes())
        subprocess.run(["python","-B",str(entry),"--repo",str(repo),"--scratch",str(scratch),
                        "--output",str(out),"--representative"],check=True)

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for arg in ("repo","scratch","out"):
        parser.add_argument("--"+arg,type=Path,required=True)
    a=parser.parse_args()
    run(a.repo.resolve(),a.scratch.resolve(),a.out.resolve())
