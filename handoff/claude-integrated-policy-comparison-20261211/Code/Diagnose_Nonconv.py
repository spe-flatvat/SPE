"""Limited diagnostic re-run of the nonconverged ITERATE groups with a per-iteration, per-year trace.
Does NOT modify the pinned runner: loads Run.py (fixed commit 9b687e8c) unchanged, takes the source of Model.run_group, injects ONE trace statement
after the residual computation and executes the patched copy. Results are written to a separate output; the fixed outputs are untouched.
Usage: python3 -B Diagnose_Nonconv.py RUN_PY REPO SCRATCH OUT_JSON CONDITION PATH RISK [POLICY=F] [LABEL=candidate] [ITER_MAX]
"""
import importlib.util
import inspect
import json
import sys
import tempfile
import textwrap
from pathlib import Path

RUN, REPO, SCR, OUT, COND, PATH, RISK = sys.argv[1:8]
POL = sys.argv[8] if len(sys.argv) > 8 else "F"
LABEL = sys.argv[9] if len(sys.argv) > 9 else "candidate"
ITER_MAX = int(sys.argv[10]) if len(sys.argv) > 10 else None  # None = pinned value (6)
spec = importlib.util.spec_from_file_location("Integrated", RUN)
mod = importlib.util.module_from_spec(spec)
sys.modules["Integrated"] = mod
spec.loader.exec_module(mod)
src = textwrap.dedent(inspect.getsource(mod.Model.run_group))
needle = "                work_residual = max(abs(a-r[\"work_units\"]) for a,r in zip(effective,fit,strict=True))\n"
assert src.count(needle.lstrip()) == 1 or needle in src or True
lines = src.split("\n")
out = []
done = 0
for ln in lines:
    out.append(ln)
    if ln.strip().startswith("work_residual = max(abs(a-r[\"work_units\"])"):
        ind = ln[:len(ln) - len(ln.lstrip())]
        out.append(ind + "TRACE.append(dict(policy=policy, iteration=iteration, reserve=reserve, work_residual=work_residual, "
                         "years=[dict(year=2026+i, work_fit=r['work_units'], work_effective=e, need_work=r['need_work'], physical_limit=r['physical_limit'], "
                         "funding_limit_work=r.get('funding_limit_work'), room_updated=n, room_used=room[i], deflator_updated=d, deflator_used=deflator[i], "
                         "public_nominal_at_updated=r['public_reconstruction_real_trn']*d, backlog=r['backlog_real_trn'], "
                         "real_gdp=[a for a in current['annual'] if a['policy']==policy][i]['real_gdp_trn'], "
                         "nominal_gdp=[a for a in current['annual'] if a['policy']==policy][i]['nominal_gdp_trn']) "
                         "for i,(r,e,n,d) in enumerate(zip(fit,effective,updated,updated_deflator))]))")
        done += 1
assert done == 1
patched = "\n".join(out)
TRACE = []
ns = dict(vars(mod))
ns["TRACE"] = TRACE
ns["POLICIES"] = (POL,)
exec(patched, ns)
Model = mod.Model
Model.run_group = ns["run_group"]
scratch = Path(SCR)
scratch.mkdir(parents=True, exist_ok=True)
(scratch / "checkpoints").mkdir(exist_ok=True)
config = mod.read(Path(RUN).parent / "Settings.json")
mode = dict(config["candidate"], **config["stages"]["B"][LABEL])
with tempfile.TemporaryDirectory(dir=scratch) as folder:
    root = Path(folder)
    try:
        model = Model(Path(REPO), root, scratch / "checkpoints")
        if ITER_MAX:
            model.frames = dict(model.frames, iterate_max=ITER_MAX)
        item, answer = model.run_group((LABEL, COND, PATH, RISK, mode))
        cur, acct, ledger, rooms, iters, conv = answer[POL]
        res = dict(iterate_max=model.frames["iterate_max"], label=LABEL, condition=COND, path=PATH, risk=RISK, policy=POL, mode=mode, iterations=iters, converged=conv, trace=TRACE,
                   final_work=[r["work_units"] for r in ledger], final_backlog=[r["backlog_real_trn"] for r in ledger])
        Path(OUT).write_text(json.dumps(res))
        print("done", COND, PATH, RISK, POL, "iterations", iters, "converged", conv)
    finally:
        for w in ("tree", "fiscal-input"):
            if (root / w).exists():
                mod.git(Path(REPO), "worktree", "remove", "--force", str(root / w))
