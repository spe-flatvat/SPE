"""Isolate two F demand/capacity mechanisms in the fixed native runner."""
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
    source = source.replace('capital_policy_stock=r.get("K")', 'f_direct_terms=r.get("b22_terms"), capital_policy_stock=r.get("K")')''')
        src=replace(src,'                self.residuals = {}','''                self.residuals = {}
                runtime = support/"Runtime_Sens.py"
                text = runtime.read_text()
                hook = "                    source = adapt(source, factors, prices, growth, mode)"
                assert text.count(hook)==1
                extra = (
                    "\\n                    from B22 import instrument\\n"
                    "                    source = instrument(source)"
                )
                text = text.replace(hook,hook+extra)
                marker = "'lg','Hprev','hh_trace']"
                assert text.count(marker)==1
                runtime.write_text(text.replace(marker,"'lg','Hprev','hh_trace','b22_terms']"))
                shutil.copyfile(HERE/"B22.py",support/"B22.py")
                self.signatures=[integrated.digest(integrated.packed(
                    [self.signatures,integrated.digest((HERE/"B22.py").read_bytes())]))]
''')
        src=replace(src,'                options["rp024_schedule"] = mode["schedule"]','''                options["rp024_schedule"] = mode["schedule"]
                options["b22_variant"]=mode.get("b22_variant","TRACE")''')
        start=src.index("            pending =")
        end=src.index("            def execute(job):",start)
        src=src[:start]+'''            c,p=jobs[0]
            pending=[(label,c,p,risk,dict(revised,b22_variant=label))
                     for label in ("TRACE","F_CAPACITY_1PP","F_NO_RECON_DEMAND","F_BOTH")
                     for risk in ("BACKGROUND","COMPOUND")]
'''+src[end:]
        src=replace(src,'            publish(model, fixed, groups, output, "B")','''            publish(model, fixed, groups, output, "B")
            direct=[]
            for (label,c,p,risk,_), answer in groups:
                for row in answer["F"][0]["traces"]["F"]:
                    direct.append(dict(scenario=label,condition=c,path=p,risk_case=risk,
                                       year=row["year"],**row["f_direct_terms"]))
            write_csv(output/"F_Direct.csv",direct)''')
        entry.write_text(src)
        (base/"B22.py").write_bytes(Path(__file__).with_name("B22.py").read_bytes())
        subprocess.run(["python","-B",str(entry),"--repo",str(repo),"--scratch",str(scratch),
                        "--output",str(out),"--representative"],check=True)

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for arg in ("repo","scratch","out"):
        parser.add_argument("--"+arg,type=Path,required=True)
    a=parser.parse_args()
    run(a.repo.resolve(),a.scratch.resolve(),a.out.resolve())
