"""Stage C4.2 on the fixed C6/C7 and resume code."""
import json

from Plan import plan
from Household import hook

def stage(fixed):
    main,diag=plan()
    pin=fixed/"Scenarios.json"
    scenarios=json.loads(pin.read_bytes())
    def supply(v):
        return {k:v[k] for k in ("slack","capacity_absorption") if k in v}
    scenarios.update(main={k:supply(v) for k,v in main.items()},
                     representative={k:supply(v) for k,v in diag.items()})
    pin.write_text(json.dumps(scenarios))
    path=fixed/"Supply.py"
    code=path.read_text()
    code=hook(code,'    result["supply_parameters"]=variant',
              '    from Plan import plan\n    m,d=plan()\n    result["household"]=(m|d)[case]\n    result["supply_parameters"]=variant')
    path.write_text(code)
    from Supply import stage as fixed_stage
    fixed_stage(fixed)
    path=fixed/"Run.py"
    code=path.read_text()
    a='    rt.write_text(text)'
    b=r'''    text = C4.hook(text, "'lg','Hprev']", "'lg','Hprev','hh_trace']")
    text = C4.hook(text,
        '    spec.loader.exec_module(module)\n    out.mkdir(parents=True, exist_ok=True)\n    runner, settings',
        '    from Household import attribution\n    source = (root/GAP/"Attribution_Runtime.py").read_text()\n'
        '    exec(compile(attribution(source), str(root/GAP/"Attribution_Runtime.py"), "exec"),module.__dict__)\n'
        '    out.mkdir(parents=True, exist_ok=True)\n    runner, settings')
    rt.write_text(text)'''
    code=hook(code,a,b)
    a='    calibrate.write_text(text)'
    b=r'''    text = C4.hook(text, '    tax = factor if old_tax else',
        '    from Household import n3_instrument\n    n3_instrument(runner)\n    tax = factor if old_tax else')
    text = C4.hook(text, '    factor = [v**alpha for v in origin]',
        '    from Household import options\n    alpha=options().get("alpha",alpha)\n    factor = [v**alpha for v in origin]')
    text = C4.hook(text, '    share = ref_params["household_income_share"]',
        '    share = options().get("share",ref_params["household_income_share"])')
    text = C4.hook(text, '    return "".join(lines)',
        '    from Household import common\n    return common("".join(lines),factor,adjustment)')
    calibrate.write_text(text)'''
    code=hook(code,a,b);path.write_text(code)
    path=fixed/"Results.py"
    code=path.read_text()
    code=hook(code,'        conditions=cfg["conditions"] if case in standard else [rc]\n        paths=cfg["paths"] if case in standard else [rp]',
        '        from Plan import job\n        dc,dp=(rc,rp) if case in standard else job(case)\n'
        '        conditions=cfg["conditions"] if case in standard else [dc]\n        paths=cfg["paths"] if case in standard else [dp]')
    path.write_text(code)
