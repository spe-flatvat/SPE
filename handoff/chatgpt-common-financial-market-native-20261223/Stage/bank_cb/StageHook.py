"""Install a scoped policy dispatch in a private copy of the M21 launcher."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess


# This callback executes in the pinned B10-3 stage after M21 patches Growth.py.
NATIVE_HOOK = """        from NativeDispatch import stage_common_dispatch
        stage_common_dispatch(stage, args.out)
"""

def prepare(engine, destination):
    shutil.copytree(engine, destination)
    launcher = destination / "Run.py"
    # Inject a fixed stage anchor while preserving OFF runner bytes and behavior.
    source = launcher.read_text()
    anchor = '        injection="\\n".join(lines)+"\\n"'
    if source.count(anchor) != 1:
        raise ValueError("M21 growth staging anchor mismatch")
    addition = "        if os.environ.get('SPE_AGENT_MODE') == 'ON':\n"
    addition += "            injection += " + repr(NATIVE_HOOK) + "\n"
    launcher.write_text(source.replace(anchor, anchor + "\n" + addition))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--mode", choices=("OFF", "ON"), default="OFF")
    for arg in ("repo", "m213", "main", "base", "agent", "runtime", "out"):
        p.add_argument("--" + arg, type=lambda x: Path(x).resolve(), required=True)
    for arg in ("claude", "income", "work", "statistics"):
        p.add_argument("--" + arg, type=lambda x: Path(x).resolve())
    p.add_argument("--firm-test", action="store_true")
    a = p.parse_args()
    env = dict(os.environ)
    if a.mode == "OFF":
        script = a.work / "Code/Run_Connected.sh"
        return subprocess.call(["sh", str(script), "OFF", *map(str, (a.repo, a.m213, a.main,
                               a.base, a.agent, a.runtime, a.out))], env=env)
    if not all((a.claude, a.income, a.work, a.statistics)):
        p.error("ON needs the fixed Claude, income, Work and statistics roots")
    # Reuse fixed native setup already prepared by the validated OFF entry.
    source = a.main / "engine/rp024/b11-4-engine"
    a.out.mkdir(parents=True, exist_ok=True)
    staging = a.out / "stage"
    prepare(source, staging)
    # Reuse Run_Full patches but register our staging hook only after verification.
    env.update(SPE_AGENT_MODE="ON", SPE_AGENT_INPUTS=json.dumps({
        key: str(getattr(a,key)) for key in ("repo","base","claude","income","work","statistics")
    } | {"cache":str(a.runtime/"cache"), "out":str(a.out), "firm_test":a.firm_test}),
        PYTHONPATH=str(Path(__file__).resolve().parent), SELECT_RISKS="BACKGROUND",
        SHIM_REPO=str(a.repo), SHIM_LOG=str(a.out/"Shim.log"))
    env["PATH"] = str(a.m213/"Code/shim") + os.pathsep + env["PATH"]
    fixed = a.runtime/"cache/f27714111eef85defac5b4d70aa8950ed2642849/handoff/rp024-b12-11-investment-self-induction-20261219"
    route = a.main/"engine/rp024/b12-12-policy-compliant-off/code/Run_Full.py"
    return subprocess.call(["python3","-B",str(Path(__file__).with_name("RunSelected.py")),
                            str(route),str(source),str(staging),str(a.runtime),str(fixed),str(a.out)],env=env)


if __name__ == "__main__":
    raise SystemExit(main())
