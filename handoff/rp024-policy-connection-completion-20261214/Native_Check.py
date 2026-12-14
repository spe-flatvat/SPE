"""Run the fixed native SPE model with the B1 N3 trial schedules."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from Run import PIN, DIR, REP

def change(source, needle, updated):
    if source.count(needle)!=1:
        raise ValueError(needle)
    return source.replace(needle,updated)

def run(repo,scratch,output,review,representative):
    schedules={}
    with review.open() as handle:
        for row in csv.DictReader(handle):
            if row["scenario"]=="INTEGRATED":
                group="|".join((row["condition"],row["path"],row["risk_case"]))
                schedules.setdefault(group,{})[row["year"]]=float(row["trial_rate"])
    scratch.mkdir(exist_ok=True,parents=True)
    with TemporaryDirectory(dir=scratch) as directory:
        work=Path(directory)
        for f in ("Run.py","Settings.json","Schedule.py"):
            (work/f).write_bytes(subprocess.check_output(
                ["git","-C",str(repo),"cat-file","blob",f"{PIN}:{DIR}{f}"]))
        schedule=schedules
        (work/"Trial_Rates.json").write_text(json.dumps(schedule))
        entry=work/"Run.py"
        src=entry.read_text()
        src=change(src,'    source = blob("Run.py").decode()', '    source = blob("Run.py").decode().replace("[-12000:]", "[:12000]")')
        src=change(src,'                self.residuals = {}','''                self.residuals = {}
                trial = json.loads((HERE/"Trial_Rates.json").read_text())
                path = root/"support/Runtime_Sens.py"
                adapter = path.read_text()
                anchor = "    original_base = runner.base"
                assert adapter.count(anchor)==1
                additions = """
    trial = json.loads(os.environ.get("SPE_RISK_OPTIONS", "{}")).get("b1_n3_rates", {})
    original_rates = runner.V.sq_rates
    def b1_rates(year, settings):
        standard, food = original_rates(year, settings)
        standard = trial.get(str(year), standard)
        return standard, food if year < 2030 else standard
    runner.V.sq_rates = b1_rates
"""
                path.write_text(adapter.replace(anchor,additions+anchor))
                self.trial = trial
                self.signatures = [integrated.digest(integrated.packed([self.signatures,trial]))]
''')
        src=change(src,'                options["rp024_schedule"] = mode["schedule"]','''                options["rp024_schedule"] = mode["schedule"]
                if mode.get("b1_rates"):
                    options["b1_n3_rates"] = self.trial["|".join((condition,path,risk))]''')
        start=src.index("            pending =")
        stop=src.index("            def execute(job):",start)
        src=src[:start]+'''            pending = [("NATIVE_N3",c,p,r,dict(revised,b1_rates=True)) for c,p in jobs for r in risks]
'''+src[stop:]
        # Exporting cells does not change model evaluation or checkpoint identity.
        evaluation_sha = hashlib.sha256(src.encode()).hexdigest()
        src=change(src,"integrated.digest(Path(__file__).read_bytes())",repr(evaluation_sha))
        src=change(src,'    export = blob("Export.py").decode()','    export = blob("Export.py").decode().replace(\'("candidate","c43_replay")\',\'("candidate","c43_replay","NATIVE_N3")\')')
        entry.write_text(src)
        subprocess.run(["python",str(entry),"--repo",str(repo),"--scratch",str(scratch),"--output",str(output)]
                       +(["--representative"] if representative else []),check=True)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for flag in ("repo","scratch","out","review"):
        p.add_argument("--"+flag,type=Path,required=True)
    p.add_argument("--representative",action="store_true")
    args=p.parse_args()
    run(args.repo.resolve(),args.scratch.resolve(),args.out.resolve(),args.review,args.representative)
