"""Audit inputs and equal baseline data from the checkpointed supply run."""
import argparse
import json
from pathlib import Path

from Report import near
from Supply import risk_kind, scenarios


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--runtime",type=Path,required=True)
    p.add_argument("--report",type=Path,required=True)
    args=p.parse_args()
    cfg=scenarios()
    modified=set().union(*(cfg["main"]|cfg["representative"]).values())
    checks=[]
    for case,override in (cfg["main"]|cfg["representative"]).items():
        root=args.runtime/case
        for opt in sorted(root.glob("?_*.json")):
            ref=args.runtime/risk_kind(case)/opt.name
            read=lambda x:json.loads(x.read_bytes())
            actual,baseline=read(opt),read(ref)
            assert actual.pop("supply_parameters")==override
            assert baseline.pop("supply_parameters")=={}
            if actual!=baseline:
                raise ValueError(("risk or capital options drift",case,opt.name))
            def trace(folder):
                return read(folder/"traces/COMMON_05"/opt.stem/"f/F_Runtime_Trace.json")["parameters"]
            actual_params,control=trace(root),trace(ref.parent)
            for k in modified:
                near(actual_params.pop(k),(cfg["fixed"]|override)[k],"effective parameter")
                near(control.pop(k),cfg["fixed"][k],"baseline effective parameter")
            if actual_params!=control:
                raise ValueError(("F runtime non-target parameter drift",case,opt.name))
            checks.append(dict(scenario=case,key=opt.stem,risk_case=risk_kind(case),inputs="PASS"))
    if len(checks)!=69:
        raise ValueError(("full scope input coverage",len(checks)))
    args.report.write_text(json.dumps(dict(checked_jobs=len(checks),checks=checks),indent=2)+"\n")


if __name__=="__main__":
    main()
