"""Supply-parameter-only overlays for staged SPE drivers."""
import json
from pathlib import Path

from Capital import apply_options, replace_once, stage_sources


def scenarios():
    return json.loads((Path(__file__).resolve().parent/"Scenarios.json").read_bytes())


def risk_kind(case):
    if case in ("COMPOUND","REC_COMPOUND_STRESS"):
        return "COMPOUND"
    if case in ("BACKGROUND","REC_BG_STRESS"):
        return "BACKGROUND"
    return "NONE"


def options_for(case, background, fixed_series, capital):
    cfg=scenarios()
    variant=(cfg["main"]|cfg["representative"])[case]
    result=apply_options(risk_kind(case),background,fixed_series,capital)
    result["supply_parameters"]=variant
    return result


def supply_source(source, overrides):
    # Keep the production configuration's policy-specific parameters and
    # overwrite only the requested common supply settings in the local copy.
    anchor="    rows=[];C=I=K=H=0."
    return replace_once(source,anchor,
                        f"    p=dict(p,**{overrides!r})\n"+anchor) if overrides else source


def stage(fixed):
    capital=json.loads((fixed/"Parameters.json").read_bytes())
    stage_sources(fixed,capital)
    conf=fixed/"Config.json"
    rules=json.loads(conf.read_bytes())
    cfg=scenarios()
    rules.update(main=list(cfg["main"]),sensitivity=list(cfg["representative"]))
    conf.write_text(json.dumps(rules))
    path=fixed/"Run.py"
    src=path.read_text()
    a=src.index("def series(case, background):")
    b=src.index("def install(risk):",a)
    src=src[:a]+'''from Supply import options_for, risk_kind, supply_source
def series(case, background):
    return options_for(case, background, fixed_series, PARAMETERS)


'''+src[b:]
    src=replace_once(src,'        return common(patched, risk["capital"]) if "capital" in risk else patched',
        '''        patched = supply_source(patched,risk["supply_parameters"])
        return common(patched, risk["capital"]) if "capital" in risk else patched''')
    src=replace_once(src,'    return C4\n',r'''    rt = support/"Runtime_Sens.py"
    text = rt.read_text()
    text = C4.hook(text, "'labor_anchor','coreY_anchor','lg']",
                  "'labor_anchor','coreY_anchor','lg','Hprev']")
    rt.write_text(text)
    calibrate = support/"Calibration.py"
    text = calibrate.read_text()
    key = 'def instrument(runner, factor, adjust, old_tax, premium, hook):'
    text = C4.hook(text,key,key+'\n    import os\n    runner.par.update(json.loads(os.environ["SPE_RISK_OPTIONS"])["supply_parameters"])')
    calibrate.write_text(text)
    return C4
''')
    path.write_text(src)
    path=fixed/"Results.py"
    src=path.read_text()
    a=src.index('    current_fields=')
    src=src[:a]+'''    from Report import publish
    publish(repo,out,cfg,annual,bridge,audits)
'''
    src=replace_once(src,'        c5cfg.update(conditions=conditions,paths=paths)',
        '''        c5cfg.update(conditions=conditions,paths=paths)
        from Supply import scenarios
        cfg_supply=scenarios()
        override=(cfg_supply["main"]|cfg_supply["representative"])[case]
        c5cfg["capacity_absorption"]=override.get("capacity_absorption",cfg_supply["fixed"]["capacity_absorption"])''')
    path.write_text(src)
