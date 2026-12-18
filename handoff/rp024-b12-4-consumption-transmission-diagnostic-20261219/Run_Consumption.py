"""Run one N3 consumption diagnostic, or capture exact B11-5 inputs."""
import argparse
import hashlib
import json
import shutil
from pathlib import Path
import sys
from time import monotonic

TOL = {"levels": 1e-6, "indexes": 1e-9}
PINS = {
 "b123": ("Run_Expansion.py", "fbcab85da8021832d53e14dbc3953d4af0cc6e96"),
 "b12": ("Run_Zero.py", "ef855fcae946fccc6d05c3088dc26a946d0b19d4"),
}


def hook(values):
    enabled=values is not None
    return f"""def n3(source):
    source = original_n3(source)
    source = one(source, "  Ctarget=", '''  intervention={enabled!r} and getattr(production,'b123_n3',False)
  applied_cash={values!r}[y-2026] if intervention else b4_cash
  Ctarget=''')
    if {enabled!r}:
        source = one(source, "mpc*(cash+feedback-ss['household'])",
                         "mpc*(cash+(feedback+(applied_cash-b4_cash) if intervention else feedback)-ss['household'])")
    return one(source,"  annual.append(row)",'''  if b5_state is not None:
   b5_state.update(b124_cash_natural=b4_cash,b124_cash_applied=applied_cash,
       b124_active=intervention,
       b124_target=Ctarget,b124_filtered=C,b124_base_component=t['C'],
       b124_gap_income=par['income_feedback']*b5_state['lagged_gap']*d,
       b124_cash_weight=par['domestic_share']*mpc,b124_lambda=par['lambda_C'],
       b124_policy_cash=cash,b124_investment_shift=investment_shift,
       b124_deflator=d,b124_initial=y==2026)
  # The downstream attribution callback reads this local after the annual row is built.
  if intervention: feedback += applied_cash-b4_cash
  annual.append(row)''')

def original_n3(source):"""


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('engine','base','b12','b123','f1','cache','trees','work'):
        p.add_argument('--'+n,type=Path,required=True)
    p.add_argument('--fixed-cash',type=Path)
    a=p.parse_args()
    for root in (a.engine,a.f1,a.b12,a.b123):
        sys.path.insert(0,str(root.resolve()))
    import Run as run
    import Run_Zero as zero
    import Run_F1 as f1
    import Run_Expansion as exp
    from Analyze_Expansion import verified
    for k,(name,_) in PINS.items():
        verified(getattr(a,k),name)
    for name,digest in zero.B11_FILES.items():
        assert hashlib.sha256((a.engine/name).read_bytes()).hexdigest()==digest
    assert hashlib.sha256((a.f1/'Run_F1.py').read_bytes()).hexdigest()==zero.F1_RUN_HASH
    values=None
    growth=[]
    if a.fixed_cash:
        rows=exp.read(a.fixed_cash)
        assert [int(r['year']) for r in rows]==list(range(2026,2056))
        values=tuple(float(r['fixed_cash_nominal']) for r in rows)
        e=tuple(r['fixed_expansion'] for r in exp.baseline_input(a.base))
        assert e==tuple(float(r['fixed_expansion']) for r in exp.read(verified(a.b123,'Fixed_Expansion.csv')))
        growth=exp.expansion_patches(e,True)
    original=run.growth_patches
    run.growth_patches=lambda cfg:[*original(cfg),*zero.additions(f1,values is not None),*growth,
                                  ('def n3(source):',hook(values))]
    work=a.work.resolve()
    tag=f'{exp.MODE}__{zero.ROUTE}'
    if (work/'native'/tag).exists():
        raise FileExistsError(tag)
    work.mkdir(parents=True,exist_ok=True)
    if values is not None:
        shutil.copyfile(verified(a.b123,'Fixed_Expansion.csv'),work/'Fixed_Expansion.csv')
    cases=run.configure(a.cache.resolve())
    (work/'Cases.json').write_text(json.dumps(cases,indent=2)+'\n')
    (work/'Jobs.json').write_text(json.dumps({tag:['BACKGROUND']},indent=2)+'\n')
    (work/'Consumption_Hook.diff').write_text('--- Growth.py\n+++ Growth.py (hook)\n@@\n-def n3(source):\n'+'\n'.join('+'+line for line in hook(values).splitlines())+'\n')
    print(json.dumps(dict(job=tag,intervention=values is not None,tolerances=TOL)),flush=True)
    start=monotonic()
    name,status=run.run_job(a.cache.resolve(),work,a.trees.resolve(),
                             (exp.MODE,zero.ROUTE,('BACKGROUND',),cases[exp.MODE]))
    print(f'{name} exit={status} elapsed_sec={monotonic()-start:.2f}',flush=True)
    return status


if __name__=='__main__':
    sys.exit(main())
