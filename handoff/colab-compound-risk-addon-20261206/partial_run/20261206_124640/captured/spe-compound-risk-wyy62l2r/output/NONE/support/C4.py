"""Isolated C4 macro runner and C5 raw traces. No checkout files are edited."""
import argparse
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import types

AUDIT = "0311d99ee2efe96591c2f592167d5f0c742a71b9"
AUDIT_DIR = "handoff/claude-supply-side-audit-n3-gap-20261203/"
TREE = "6ffd83bb2ce4944ea59690b63e93aca1f6826c40"
DRAFT = "3c77eafc2073fdaba4c129164817d2f57c9421b9"
DRAFT_PATH = "handoff/claude-n3-model-draft-20261121/SPE_N3_Medical_On_CommonSQ_Draft_DRAFT_20261121.py"
C5 = "e18b87ad32d9a70d8c7b061bffb7f98b193bcf30"
MODES = ("OFF", "INCOME", "WAGE", "BOTH")
YEARS = tuple(range(2026, 2056))


def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args])


def blob(repo, commit, path):
    return git(repo, "cat-file", "blob", commit + ":" + path)


def dump(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")


def hook(source, old, new):
    if source.count(old) != 1:
        raise ValueError(f"Fixed source anchor mismatch: {old}")
    return source.replace(old, new)


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def instrument(runner, index, mode):
    wage = index if mode in ("WAGE", "BOTH") else [1.0] * len(YEARS)
    income = index if mode in ("INCOME", "BOTH") else [1.0] * len(YEARS)
    # The inherited lagged wage also scales household income. With both switches
    # on, strip only the prior explicit C4 wage factor from that income leg.
    lag = [1.0, *wage[:-1]] if mode == "BOTH" else [1.0] * len(YEARS)
    raw = hook(runner.resolved_component, "income=x['income_yen']*idx*uplift;",
               "income=x['income_yen']*idx*uplift*(_income[i]/_lag[i]);")
    env = dict(runner.cm.old.ns, _income=income, _lag=lag)
    exec(compile(raw, "c4_income_overlay", "exec"), env)
    runner.cm.old.Base.step = env["Components"].step
    source = hook(runner.resolved_runtime, "wage=wage0*(d/self.base[2026]['coreD'])*shock",
                  "wage=wage0*(d/self.base[2026]['coreD'])*_wage[y-2026]*shock")
    source = hook(source, "  annual.append(row)",
                  "  row['c4_nominal_wage_proxy_man']=wage\n  annual.append(row)")
    env = dict(runner.simulate.__func__.__globals__, _wage=wage)
    exec(compile(source, "c4_wage_overlay", "exec"), env)
    runner.simulate = types.MethodType(env["simulate"], runner)


def worker(repo, out, condition, path):
    from Runtime_Sens import run_common
    import Runtime_Sens as runtime
    import Sens_Run as sensitivity

    root = out / "tree"
    scratch = out / "jobs" / f"{condition}_{path}"
    scratch.mkdir(parents=True, exist_ok=True)
    prices = sensitivity.prices_P2() if condition == "C" else None
    factors, growth = sensitivity.risk_factors(), sensitivity.growth_path(path)
    capture, sq_case, base = run_common(root, scratch / "common", out / "draft",
                                       factors, prices, growth, condition)
    sq = [r for r in capture["records"] if r["case"] == sq_case]
    native = [r for r in capture["records"] if r["case"] == base]
    anchor = out / "jobs" / f"{condition}_BASE_1PCT" / "core.json"
    core = [r["coreY"] for r in sq]
    if path == "BASE_1PCT":
        dump(anchor, core)
    index = [a / b for a, b in zip(core, json.loads(anchor.read_text()), strict=True)]
    # The pinned driver runs F in a separate process. Avoid inheriting any
    # common/N3 worker state before calculating the unchanged F control.
    f_job = scratch / "f_control"
    f_job.mkdir()
    cfg = f_job / "Inputs.json"
    dump(cfg, dict(cond=condition, name=path, growth=growth, factors=factors,
                   prices=sensitivity.prices_P2()))
    subprocess.run([sys.executable, "-B", str(out / "support/Sens_Run.py"),
                    "--worker", "f", "--root", str(root), "--outdir", str(f_job),
                    "--input", str(cfg)], check=True)
    f = json.loads((f_job / "f.json").read_text())[0]
    trace = json.loads((f_job / "f/F_Runtime_Trace.json").read_text())
    fixed_prices = prices if prices is not None else [r["coreD"] for r in sq]

    source = hook((out / "support/Runtime_Sens.py").read_text(),
                  "    annual, fiscal, bridge = runner.simulate(settings)",
                  "    _instrument(runner, _index, _mode)\n"
                  "    annual, fiscal, bridge = runner.simulate(settings)\n"
                  "    _details.update(counter=runner.counter, cells=runner.baseline_cells, bridge=bridge)")
    details = {}
    env = dict(runtime.__dict__, _instrument=instrument, _index=index, _details=details)
    exec(compile(source, "c4_sensitivity_bridge", "exec"), env)
    for mode in MODES:
        env["_mode"] = mode
        annual, fiscal, mid, local, checks = env["run_n3"](
            root, scratch / mode, capture, sq_case, base, fixed_prices, condition)
        folder = out / "traces" / mode / f"{condition}_{path}"
        (folder / "f").mkdir(parents=True, exist_ok=True)
        dump(folder / "f.json", [f])
        dump(folder / "f/F_Runtime_Trace.json", trace)
        dump(folder / "common_n3.json", [sq, native, annual])
        dump(folder / "C4_Fiscal_Trace.json", dict(index=index, partial=fiscal, mid=mid, local=local, **details))
        print(condition, path, mode, checks, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--one", nargs=2)
    args = parser.parse_args()
    repo, out = args.repo.resolve(), args.out.resolve()
    if args.one:
        sys.path.insert(0, str(out / "support"))
        worker(repo, out, *args.one)
        return
    config = json.loads(Path(__file__).with_name("C4_Config.json").read_text())
    out.mkdir(parents=True)
    (out / "support").mkdir()
    for name in ("Runtime_Sens.py", "Sens_Run.py"):
        (out / "support" / name).write_bytes(blob(repo, AUDIT, AUDIT_DIR + "Code/" + name))
    for name in ("C5.py", "C5_Config.json"):
        (out / "support" / name).write_bytes(blob(repo, C5, "handoff/chatgpt-c5-addon-20261203/" + name))
    draft = out / "draft" / DRAFT_PATH
    draft.parent.mkdir(parents=True)
    draft.write_bytes(blob(repo, DRAFT, DRAFT_PATH))
    tree = out / "tree"
    git(repo, "worktree", "add", "--detach", str(tree), TREE)
    try:
        for path in config["paths"]:
            for condition in config["conditions"]:
                subprocess.run([sys.executable, "-B", __file__, "--repo", str(repo),
                                "--out", str(out), "--one", condition, path], check=True)
        for mode in MODES:
            subprocess.run([sys.executable, "-B", str(out / "support/C5.py"),
                            "--raw", str(out / "traces" / mode),
                            "--out", str(out / "c5" / mode)], check=True)
        from C4_Fiscal import integrate
        integrate(repo, out, config)
    finally:
        git(repo, "worktree", "remove", "--force", str(tree))


if __name__ == "__main__":
    main()
