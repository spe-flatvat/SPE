"""Run the pinned SPE worker on staged inputs without Git or native processes."""
import csv
from dataclasses import replace
import importlib
import json
import os
from pathlib import Path
import runpy
import sys
import subprocess
import tempfile
import time
from types import SimpleNamespace

CASE = ("C", "NEGATIVE_M05", "BACKGROUND", "SQ")
ROOT = None
def worker_modules():
    for name, module in list(sys.modules.items()):
        file = getattr(module, "__file__", None)
        if file and Path(file).is_relative_to(ROOT) and name not in ("Browser","Integrated","__main__"):
            yield name


def substitute(source, before, after):
    if source.count(before) != 1:
        raise ValueError(f"Pinned source pattern changed: {before}")
    return source.replace(before, after, 1)


def run_child(command, **kwargs):
    """Dispatch only the three pinned SPE worker actions, with separate module state."""
    executable, flag, filename, action, *_ = command
    if executable != sys.executable or flag != "-B" or Path(filename) != ROOT/"fixed/Run.py" or action not in (
        "--macro", "--anchor", "--f-worker"
    ):
        raise ValueError(f"Unexpected worker action: {command}")
    saved_args, saved_path, saved_env = sys.argv, sys.path[:], os.environ.get("SPE_RISK_OPTIONS")
    modules = {name: sys.modules.pop(name, None) for name in list(worker_modules())}
    try:
        sys.argv = command[2:]
        runpy.run_path(filename, run_name="__main__")
        return SimpleNamespace(returncode=0)
    finally:
        for name in list(worker_modules()):
            sys.modules.pop(name, None)
        sys.modules.update(modules)
        if saved_env is None:
            os.environ.pop("SPE_RISK_OPTIONS", None)
        else:
            os.environ["SPE_RISK_OPTIONS"] = saved_env
        sys.argv = saved_args
        sys.path[:] = saved_path


def run(root, fetch=None):
    global ROOT
    ROOT = Path(root).resolve()
    start = time.perf_counter()
    sys.path[:0] = [str(ROOT/p) for p in ("fixed","support")]
    import Integrated
    import C4
    import C4_Fiscal
    import C5
    from Fiscal_Overlay import simulate
    from Export import cells_for
    from Household import GRID
    read=Integrated.read
    metadata=read(ROOT/"Metadata.json")
    model=Integrated.Model.__new__(Integrated.Model)
    model.root=ROOT
    model.repo=None
    model.checkpoint=ROOT/"checkpoints"
    model.checkpoint.mkdir(exist_ok=True)
    model.signatures=[Integrated.digest(b"single-use-browser-job")]
    model.worker_path=ROOT/"fixed/Run.py"
    model.fiscal, model.c5, model.simulate=C4_Fiscal,C5,simulate
    model.frames=metadata["frames"]
    model.capital=read(ROOT/"fixed/Parameters.json")
    options=metadata["options"]
    model.blob_risk_series=None
    model.options=lambda *args: options
    # The fixed GFS formula adapter is generated on the preparation side.
    model.fiscal_code=compile((ROOT/"Fiscal_Adapter.py").read_text(),"fixed GFS with public capital formation","exec")
    def blob(repo, rev, path):
        file = ROOT/"blobs"/rev/path
        if fetch is not None and not file.exists():
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_bytes(fetch(rev, path))
        return file.read_bytes()
    C4.blob=C4_Fiscal.blob=blob
    # Integrated.evaluate retains its worker/payload checks. Its two nested
    # entry points use the same dispatcher through the staged source adapters.
    Integrated.subprocess=SimpleNamespace(run=run_child,STDOUT=None)
    condition,path,risk,policy=CASE
    print("SPE: macro and fiscal run",flush=True)
    real_run, real_output = subprocess.run, subprocess.check_output

    def git_args(command):
        parts=list(command)
        if parts[:1]!=["git"]:
            raise ValueError(f"Unsupported process: {command}")
        return parts[3:] if parts[1:2]==["-C"] else parts[1:]

    def pinned_run(command, **kwargs):
        args=git_args(command)
        if len(args)==3 and args[:2]==["cat-file","-e"]:
            pin=args[2]
            if fetch is not None:
                result=real_run(command, **kwargs)
                if result.returncode:
                    raise ValueError(f"Fixed object unavailable: {pin}")
                return result
            if (ROOT/"blobs"/pin).is_dir():
                return SimpleNamespace(returncode=0)
        raise ValueError(f"Unstaged Git operation: {args}")

    def pinned_output(command, **kwargs):
        args=git_args(command)
        if len(args)==2 and args[0]=="show" and ":" in args[1]:
            rev,path=args[1].split(":",1)
            if len(rev)!=40 or any(c not in "0123456789abcdef" for c in rev) or Path(path).is_absolute() or ".." in Path(path).parts:
                raise ValueError(f"Non-fixed object: {args[1]}")
            data=blob(None,rev,path)
            return data.decode() if kwargs.get("text") else data
        if fetch is not None and args[:2]==["cat-file","blob"]:
            # Prepare.py alone can obtain the corresponding immutable blob.
            # Call the real process directly, leaving the browser branch closed.
            return real_run(command, stdout=subprocess.PIPE, check=True).stdout
        raise ValueError(f"Unstaged Git operation: {args}")

    subprocess.run, subprocess.check_output = pinned_run, pinned_output
    try:
        _, result=model.run_group(("candidate",condition,path,risk,metadata["mode"]))
    finally:
        subprocess.run, subprocess.check_output = real_run, real_output
    payload, accounts, capital, rooms, iteration, converged=result[policy]
    annual=[r for r in payload["annual"] if r["policy"]==policy]
    bridge=[r for r in payload["c5"] if r["policy"]==policy]
    rows=[]
    for i,r in enumerate(annual):
        year=r["year"]
        trace=payload["traces"][policy][i]
        cells=list(cells_for(trace,GRID,policy))
        central,gg=accounts["CENTRAL"][i],accounts["GENERAL_GOVERNMENT"][i]
        Integrated.close(r["real_gdp_trn"],bridge[i]["real_gdp_trn"],"C5 closure")
        Integrated.close(capital[i]["backlog_real_trn"],0.,"no damage")
        rows.append(dict(scenario="candidate",condition=condition,path=path,risk_case=risk,policy=policy,year=year,
            **{k:r[k] for k in ("real_gdp_trn","nominal_gdp_trn","tax_revenue_trn","pb","household_resource_nominal_trn",
                                      "consumption_real_trn","investment_real_trn")},
            central_debt=central["debt_close"],central_uncovered_need=central["uncovered_need"],gg_pb=gg["pb"],
            backlog_real_trn=capital[i]["backlog_real_trn"],repairs_real_trn=capital[i]["repairs_real_trn"],
            household_cash_proxy_trn=sum(r["disposable_cash_proxy_trn"] for r in cells),
            resolution_iterations=iteration,resolution_converged=converged,actual_debt=None))
    assert [row["year"] for row in rows]==Integrated.YEARS
    return dict(rows=rows, python=sys.version, packages={name:importlib.import_module(name).__version__
               for name in ("numpy","pandas","openpyxl") if name in sys.modules}, python_seconds=time.perf_counter()-start)
