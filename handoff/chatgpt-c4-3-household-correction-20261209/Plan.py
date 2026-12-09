"""Deterministic scenario expansion for C4.2."""
import json
from pathlib import Path

def plan():
    cfg=json.loads((Path(__file__).resolve().parent/"Settings.json").read_bytes())
    primary=cfg["main"]
    diagnostics={}
    for name,value in cfg["sensitivity"].items():
        for label,c,p in cfg["paths"]:
            diagnostics[name+"__"+label]=dict(value,condition=c,path=p)
    diagnostics.update(cfg["limited"])
    return primary,diagnostics

def job(case):
    v=plan()[1][case]
    return v["condition"],v["path"]
