"""Isolated C4.1 common productivity and tax-base experiments."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import types

C4_PIN = "10e49fdaf8970827918a57781a6d3bc75f896471"
C4_PATH = "handoff/chatgpt-c4-economic-fiscal-addon-20261205/"
HERE = Path(__file__).resolve().parent


def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args])


def raw(repo, commit, path):
    return git(repo, "cat-file", "blob", commit + ":" + path)


import os


def config():
    return json.loads(Path(os.environ.get("CALIB_CONFIG", HERE / "Config.json")).read_text(encoding="utf-8"))


def load_c4(out):
    sys.path.insert(0, str(out / "support"))
    import C4
    return C4


import re
KEYS = {"mpc": "generic_mpc", "dom": "domestic_share", "his": "household_income_share", "lamC": "lambda_C", "ts": "taxable_share"}


def apply_ov(source, ov, where):
    """Replace common-model parameter reads by explicit candidate values (logged)."""
    log = []
    for short, key in KEYS.items():
        if short in ov:
            pat = re.compile(r"\b(?:p|par|pars|params|parameters)\['" + key + r"'\]")
            source, n = pat.subn("(" + repr(float(ov[short])) + ")", source)
            log.append({"key": key, "value": ov[short], "occurrences": n})
    if log:
        with open(Path(where) / "overrides_applied.json", "a") as fh:
            fh.write(json.dumps(log) + "\n")
    return source


def common_overlay(source, factor, adjustment, hook):
    # Core household resources already embody full worker productivity. Replace
    # that component by a partial-pass-through resource path without changing GDP.
    source = hook(source, "        Ctarget=", f"        feedback+={tuple(adjustment)!r}[i]\n        Ctarget=")
    source = hook(source, "        nominalwage_proxy=", "        nominalwage_proxy=")
    lines = source.splitlines(keepends=True)
    for i, line in enumerate(lines):
        if line.startswith(("        nominalwage_proxy=", "        realwage_proxy=")):
            lines[i] = line.rstrip("\n") + f"*{tuple(factor)!r}[i]\n"
    return "".join(lines)


def instrument(runner, factor, adjust, old_tax, premium, hook, ov=None, where=None):
    ov = ov or {}
    if "upl" in ov:
        runner.ci["config"]["income_scale"] = ov["upl"]
    tax = factor if old_tax else [1.] * len(factor)
    prem = factor if premium else [1.] * len(factor)
    patch = runner.resolved_component
    patch = hook(patch, "income=x['income_yen']*idx*uplift;",
                 "income=x['income_yen']*idx*uplift*_common_factor[i];")
    patch = hook(patch, "premium=h['stats']['observed_premium_total_yen'][q]*cov*idx*uplift",
                 "premium=h['stats']['observed_premium_total_yen'][q]*cov*idx*uplift*_premium[i]")
    patch = hook(patch, "/2000*idx\n   target30=", "/2000*idx*_old_tax[i]\n   target30=")
    patch = hook(patch, "/2000*idx\n   baseline_DI=", "/2000*idx*_old_tax[i]\n   baseline_DI=")
    patch = hook(patch, "income_yen=income,households=nh,",
                 "income_yen=income,households=nh,c41_premium=nh*premium/1e12,"
                 "c41_oldtax=nh*oldtax/1e12,c41_localtax=nh*local/1e12,")
    env = dict(runner.cm.old.ns, _common_factor=factor, _premium=prem, _old_tax=tax)
    exec(compile(patch, "c41_component", "exec"), env)
    runner.cm.old.Base.step = env["Components"].step
    ov_rt = dict(ov)
    if "mpc_n3" in ov:   # N3-only consumption propensity (SQ/F untouched)
        ov_rt["mpc"] = ov["mpc_n3"]
    base_runtime = apply_ov(runner.resolved_runtime, ov_rt, where) if where else runner.resolved_runtime
    patch = hook(base_runtime, "  Ctarget=", "  feedback+=_adjust[y-2026]\n  Ctarget=")
    patch = hook(patch, "wage=wage0*(d/self.base[2026]['coreD'])*shock",
                 "wage=wage0*(d/self.base[2026]['coreD'])*_factor[y-2026]*shock")
    patch = hook(patch, "  annual.append(row)",
                 "  row['c4_nominal_wage_proxy_man']=wage\n  annual.append(row)")
    env = dict(runner.simulate.__func__.__globals__, _adjust=adjust, _factor=factor)
    exec(compile(patch, "c41_wage", "exec"), env)
    runner.simulate = types.MethodType(env["simulate"], runner)


def worker(out, c, p, mode):
    C4 = load_c4(out)
    import Runtime_Sens as R
    import Sens_Run as S

    params = config()
    root = out / "tree"
    job = out / "jobs41" / mode / f"{c}_{p}"
    job.mkdir(parents=True)
    factors, growth = S.risk_factors(), S.growth_path(p)
    prices = S.prices_P2() if c == "C" else None
    source = out / "traces" / "OFF" / f"{c}_{p}"
    baseline = json.loads((source / "common_n3.json").read_text())[0]
    sq_prod = [r["Y"]/r["labor"] for r in baseline]
    prod = [v/sq_prod[0] for v in sq_prod]
    abs_core = [r["coreY"]/r["labor"] for r in baseline]
    origin = [v/abs_core[0] for v in abs_core]
    spec = params["common_modes"][mode]
    if isinstance(spec, dict):
        alpha, tax, premium = spec.get("alpha", 0.5), spec.get("tax", True), spec.get("premium", True)
        ov = spec
    else:
        alpha, tax, premium = spec
        ov = {}
    factor = [v**alpha for v in origin]
    # Original SQ GDP already incorporates the real productivity level. The
    # resource term replaces its built-in unit elasticity and is common in yen.
    # 0.60 is the existing common household income share, extracted below.
    ref_params = json.loads((out/"jobs"/f"{c}_{p}"/"common/N3_Unchanged_Execution_Trace.json").read_text())["parameters"]["SQ_COMMON_ON"]
    share = ov.get("his", ref_params["household_income_share"])
    adjustment = [share*r["coreN"]*(v**(alpha-1)-1) for r,v in zip(baseline,origin,strict=True)]

    original = R.adapt
    def adapt(src, *args):
        return common_overlay(apply_ov(original(src, *args), ov, job), factor, adjustment, C4.hook)
    R.adapt = adapt
    cap,sq,base = R.run_common(root,job/"common",out/"draft",factors,prices,growth,c)
    s = [r for r in cap["records"] if r["case"] == sq]
    t = [r for r in cap["records"] if r["case"] == base]
    fx = job/"f_control"; fx.mkdir()
    C4.dump(fx/"Inputs.json",dict(cond=c,name=p,growth=growth,factors=factors,prices=S.prices_P2()))
    overlay = fx/"overlay.json"
    C4.dump(overlay,dict(factor=factor,adjustment=adjustment,ov=ov))
    subprocess.run([sys.executable,"-B",__file__,"--f-worker",str(out),str(fx),str(overlay)],check=True)
    f = json.loads((fx/"f.json").read_text())
    ft = json.loads((fx/"f/F_Runtime_Trace.json").read_text())
    detail = {}
    patch = C4.hook((out/"support/Runtime_Sens.py").read_text(),
        "    annual, fiscal, bridge = runner.simulate(settings)",
        "    _instrument(runner)\n    annual, fiscal, bridge = runner.simulate(settings)\n"
        "    _detail.update(counter=runner.counter,cells=runner.baseline_cells)\n"
        "    runner.checks[:] = _filter(runner.checks)")
    def _filter(checks):
        # With a common-parameter override the N3 replay is compared against a fixed capture that was
        # produced with the default parameter. Only the two consumption reconciliation checks are
        # skipped (and logged); every other check still raises.
        keep, skipped = [], []
        for c in checks:
            (skipped if ov and any(k in c["check"] for k in ("Ctarget_sources", "C_filtered_sources")) else keep).append(c)
        if skipped:
            (job / "skipped_reconciliation_checks.json").write_text(json.dumps(skipped))
        return keep
    env = dict(R.__dict__,_filter=_filter,_detail=detail,_instrument=lambda runner:instrument(runner,factor,adjustment,tax,premium,C4.hook,ov,job))
    exec(compile(patch,"c41_n3_wrapper","exec"),env)
    n,fiscal,mid,local,checks = env["run_n3"](root,job/"n3",cap,sq,base,
              prices if prices is not None else [r["coreD"] for r in s],c)
    folder=out/"traces"/mode/f"{c}_{p}"; (folder/"f").mkdir(parents=True)
    C4.dump(folder/"f.json",f); C4.dump(folder/"f/F_Runtime_Trace.json",ft)
    C4.dump(folder/"common_n3.json",[s,t,n])
    C4.dump(folder/"C4_Fiscal_Trace.json",dict(index=origin,partial=fiscal,mid=mid,local=local,**detail))
    C4.dump(folder/"C41_Index.json",dict(productivity=prod,core_productivity=origin,factor=factor,adjustment=adjustment))
    print("C4.1",c,p,mode,checks,flush=True)


def f_worker(out, folder, path):
    C4=load_c4(out)
    import Runtime_Sens as R
    import Sens_Run as S
    old=R.adapt; overlay=json.loads(path.read_text())
    R.adapt=lambda source,*args:common_overlay(apply_ov(old(source,*args),overlay.get("ov",{}),folder),overlay["factor"],overlay["adjustment"],C4.hook)
    S.worker(argparse.Namespace(root=out/"tree",outdir=folder,input=folder/"Inputs.json",worker="f"))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args(); repo,out=args.repo.resolve(),args.out.resolve()
    if out.is_relative_to(repo):
        parser.error("output must be outside the repository")
    (out/"support").mkdir(parents=True)
    for name in ("C4.py","C4_Fiscal.py"):
        (out/"support"/name).write_bytes(raw(repo,C4_PIN,C4_PATH+name))
    C4=load_c4(out)
    for name in ("Runtime_Sens.py","Sens_Run.py"):
        (out/"support"/name).write_bytes(C4.blob(repo,C4.AUDIT,C4.AUDIT_DIR+"Code/"+name))
    for name in ("C5.py","C5_Config.json"):
        (out/"support"/name).write_bytes(C4.blob(repo,C4.C5,"handoff/chatgpt-c5-addon-20261203/"+name))
    draft=out/"draft"/C4.DRAFT_PATH; draft.parent.mkdir(parents=True)
    draft.write_bytes(C4.blob(repo,C4.DRAFT,C4.DRAFT_PATH))
    # Reuse the unchanged C4 mechanics for legacy OFF and BOTH.
    replay=out/"support/Legacy.py"
    replay.write_text(C4.hook((out/"support/C4.py").read_text(),'MODES = ("OFF", "INCOME", "WAGE", "BOTH")',
                                                                   'MODES = ("OFF", "BOTH")'))
    cfg=config()
    git(repo,"worktree","add","--detach",str(out/"tree"),C4.TREE)
    try:
        for p in cfg["paths"]:
            for c in cfg["conditions"]:
                subprocess.run([sys.executable,"-B",str(replay),"--repo",str(repo),"--out",str(out),"--one",c,p],check=True)
                modes = cfg["common_modes"] if [c,p]==cfg["representative"] else [cfg["primary"]]
                for mode in modes:
                    subprocess.run([sys.executable,"-B",__file__,"--worker",str(out),c,p,mode],check=True)
        from Fiscal import integrate
        integrate(repo,out,cfg)
    finally:
        git(repo,"worktree","remove","--force",str(out/"tree"))


if __name__=="__main__":
    if sys.argv[1:2]==["--worker"]:
        worker(Path(sys.argv[2]),*sys.argv[3:])
    elif sys.argv[1:2]==["--f-worker"]:
        f_worker(*map(Path,sys.argv[2:]))
    else:
        main()
