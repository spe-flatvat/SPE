"""Stage the B12-2 switch in the fixed B11 runner and run one flat-risk job."""
import argparse
import hashlib
import importlib
import json
from pathlib import Path
import sys
from time import monotonic

B11_FILES = {
    "Run.py": "c34ce7378b028ccd80bb59f8ac125290dc45cae68eeb692b4039320ebff7a2e3",
    "Fetch.py": "62cfeab5e0885fabb8905f905820bfb4b5fc017fea2be7e67f76c4e4590ecb51",
    "Allocation.py": "721713e0f44058eaf87e366586e691dd100816643f35ea6b3e0744ba70f21603",
    "git": "275637a9004060e1e12131a1c65a2ff3d7f8939530136361e92f5f1565a8cfab",
}
F1_RUN_HASH = "eb590acbfbc1ebaf5c848403ee106305c2a4417c4a195a2b48d26a6597e9560f"
ROUTE = "C_NEGATIVE_M05"
OLD = '            self.technology *= 1. + self.options["b10_technology_growth"]'
ZERO = "            self.technology *= 1.  # B12-2: zero supply technology growth"
TOLERANCES = {"levels_real_trn": 1e-6, "indexes_and_log": 1e-9}


def additions(f1, enabled):
    return [(f1.OLD, f1.NEW), *([(OLD, ZERO)] if enabled else [])]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for n in ("engine","f1","cache","trees","work"):
        p.add_argument("--"+n, type=Path, required=True)
    p.add_argument("--zero-supply-technology", action="store_true")
    args = p.parse_args()
    for name, sha in B11_FILES.items():
        assert hashlib.sha256((args.engine/name).read_bytes()).hexdigest()==sha, name
    assert hashlib.sha256((args.f1/"Run_F1.py").read_bytes()).hexdigest()==F1_RUN_HASH
    sys.path[:0] = [str(args.engine.resolve()), str(args.f1.resolve())]
    fixed = importlib.import_module("Run")
    f1 = importlib.import_module("Run_F1")
    original = fixed.growth_patches
    fixed.growth_patches = lambda settings: [*original(settings), *additions(f1,args.zero_supply_technology)]
    assert additions(f1, False)==[(f1.OLD,f1.NEW)]
    work = args.work.resolve()
    work.mkdir(parents=True, exist_ok=True)
    tag = f"{fixed.IMPROVED}__{ROUTE}"
    if (work/"native"/tag).exists():
        raise FileExistsError("Use a fresh native output directory")
    cases = fixed.configure(args.cache.resolve())
    (work/"Cases.json").write_text(json.dumps(cases,indent=2)+"\n")
    (work/"Jobs.json").write_text(json.dumps({tag:["BACKGROUND"]},indent=2)+"\n")
    print(json.dumps(dict(job=tag,risk="BACKGROUND",supply_technology_growth=0.0 if args.zero_supply_technology else -.005,
                          old_demand_path=-.005,tolerances=TOLERANCES)),flush=True)
    start=monotonic()
    name,status=fixed.run_job(args.cache.resolve(),work,args.trees.resolve(),
                              (fixed.IMPROVED,ROUTE,("BACKGROUND",),cases[fixed.IMPROVED]))
    print(f"{name} exit={status} elapsed_sec={monotonic()-start:.2f}",flush=True)
    raise SystemExit(status)


if __name__=="__main__":
    main()
