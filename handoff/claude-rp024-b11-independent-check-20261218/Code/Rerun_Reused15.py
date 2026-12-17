"""Independent re-execution of the 15 series that B11-4 re-used from fixed B11-2/B11-3 outputs.
Imports the DELIVERED Run.py unmodified (run_job/configure) and executes exactly the jobs the delivered runner omitted.
Usage: Rerun_Reused15.py CACHE TREES WORK   (PATH must provide the curl shim if raw.githubusercontent.com is unreachable)"""
import sys, json, importlib.util
from pathlib import Path
T = Path(sys.argv[4]) if len(sys.argv) > 4 else Path(__file__).resolve().parent
sys.path.insert(0, str(T)); spec = importlib.util.spec_from_file_location("B11Run", T / "Run.py"); R = importlib.util.module_from_spec(spec); spec.loader.exec_module(R)
cache, trees, work = (Path(a).resolve() for a in sys.argv[1:4])
cases = R.configure(cache)
jobs = [(R.OFF, "C_NEGATIVE_M05", ("COMPOUND",)), (R.IMPROVED, "C_NEGATIVE_M05", ("COMPOUND",)), (R.OFF, "A_NEGATIVE_M05", ("BACKGROUND",)),
        (R.OFF, "C_BASE_1PCT", ("BACKGROUND",)), (R.IMPROVED, "C_BASE_1PCT", ("BACKGROUND",))]
work.mkdir(parents=True, exist_ok=True)
(work / "Jobs.json").write_text(json.dumps({f"{n}__{r}": a for n, r, a in jobs}, indent=2) + "\n"); (work / "Cases.json").write_text(json.dumps(cases, indent=2) + "\n")
rc = 0
for n, r, a in jobs:
    tag, code = R.run_job(cache, work, trees, (n, r, a, cases[n])); print(tag, code, flush=True); rc |= bool(code)
sys.exit(rc)
