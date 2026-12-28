"""Attach the scoped agent branch to the common M21 job dispatch."""
import json
import os
from pathlib import Path
from types import SimpleNamespace

from AgentYear import exact_patch, main
import NativeRisk


def stage_common_dispatch(stage, output):
    entry = stage / "Run.py"
    source = entry.read_text()
    marker = "        entry.write_text(src)"
    job_marker = "            def execute(job):"
    job_hook = job_marker + """
                from NativeDispatch import dispatch
                dispatch(model, job)
"""
    prepare = f"        src=replace(src,{job_marker!r},{job_hook!r})\n"
    insertion = f"        source = replace(source, {marker!r}, {prepare+marker!r})\n"
    anchor = '        source = replace(source, "        entry.write_text(src)",'
    entry.write_text(exact_patch(source, anchor, insertion+anchor))
    os.environ["SPE_AGENT_STAGE"] = str(stage)
    os.environ["SPE_AGENT_JOB_OUTPUT"] = str(output)


def dispatch(model, job):
    _, condition, route, risk, mode = job
    # Default route unchanged; SPE_AC_ROUTE only selects among routes whose fixed M21 schedules and OFF anchors exist.
    wanted = os.environ.get("SPE_AC_ROUTE","C_NEGATIVE_M05")
    if wanted not in ("C_NEGATIVE_M05","A_NEGATIVE_M05","C_BASE_1PCT") or (condition,route,risk) != (wanted.split("_",1)[0],wanted.split("_",1)[1],"BACKGROUND"):
        raise ValueError(f"Agent integration outside authorized route: {job[:4]}")
    inputs = json.loads(os.environ["SPE_AGENT_INPUTS"])
    firm_test = inputs.pop("firm_test")
    args = SimpleNamespace(**{k:Path(v) for k,v in inputs.items()}, through=2028 if firm_test or os.getenv("SPE_CLOSURE_CASH_TEST") or os.getenv("SPE_S1_INTERVENTION") else int(os.getenv("SPE_TRADE_THROUGH","2055")),
                           firm_test=firm_test, native_stage=Path(os.environ["SPE_AGENT_STAGE"]),
                           native_options=NativeRisk.options(model,condition,route,risk,mode),
                           fiscal_model=model, fiscal_mode=mode)
    print("Entered M21 common execute(job)",job[:4],flush=True)
    main(args)
    # This scoped mode has a single SQ job and publishes its own sector traces.
    # The legacy exporter expects three policies and is left on the OFF branch.
    Path(os.environ["SPE_AGENT_JOB_OUTPUT"]).mkdir(parents=True,exist_ok=True)
    raise SystemExit(0)
