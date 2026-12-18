"""Stage only the A/N3 handoff fix through the fixed B11-4 native runner."""
import argparse
import hashlib
import importlib
import json
from pathlib import Path
import sys
from time import monotonic

SHA256 = {
    "Run.py": "c34ce7378b028ccd80bb59f8ac125290dc45cae68eeb692b4039320ebff7a2e3",
    "Fetch.py": "62cfeab5e0885fabb8905f905820bfb4b5fc017fea2be7e67f76c4e4590ecb51",
    "Allocation.py": "721713e0f44058eaf87e366586e691dd100816643f35ea6b3e0744ba70f21603",
    "git": "275637a9004060e1e12131a1c65a2ff3d7f8939530136361e92f5f1565a8cfab",
}
ROUTE = "A_NEGATIVE_M05"
RISKS = ("BACKGROUND", "TAIWAN", "NANKAI", "COMPOUND")
OLD = "   legacy=(t.get('b5_state') or {}).get('b10_legacy_demand_core',legacy)"
NEW = """   if b6_config.get('legacy_core_state'):
    legacy=b6_core_native
   else:
    legacy=(t.get('b5_state') or {}).get('b10_legacy_demand_core',legacy)"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("engine", "cache", "trees", "work"):
        parser.add_argument("--" + arg, required=True, type=Path)
    args = parser.parse_args()
    for name, digest in SHA256.items():
        assert hashlib.sha256((args.engine / name).read_bytes()).hexdigest() == digest, name
    sys.path.insert(0, str(args.engine.resolve()))
    fixed = importlib.import_module("Run")
    original = fixed.growth_patches

    def fix_growth(settings):
        return [*original(settings), (OLD, NEW)]

    fixed.growth_patches = fix_growth
    root, work, trees = args.cache.resolve(), args.work.resolve(), args.trees.resolve()
    cases = fixed.configure(root)
    work.mkdir(parents=True, exist_ok=True)
    (work / "Cases.json").write_text(json.dumps(cases, indent=2) + "\n")
    for mode in (fixed.OFF, fixed.IMPROVED):
        tag = f"{mode}__{ROUTE}"
        if (work / "native" / tag).exists():
            raise FileExistsError(f"Use an empty output for {tag}")
        start = monotonic()
        name, status = fixed.run_job(root, work, trees, (mode, ROUTE, RISKS, cases[mode]))
        print(f"{name} exit={status} elapsed_sec={monotonic()-start:.2f}", flush=True)
        if status:
            raise SystemExit(status)


if __name__ == "__main__":
    main()
