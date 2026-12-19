"""Use fixed B12-8 with separately switchable maintenance and level signals."""
import argparse
import csv
import hashlib
from pathlib import Path
import sys

PREFERENCE='''        preference = baseline*(1.-RESERVE_SHARE-min(MAX_SLOWDOWN,2.*weak)+
                               min(RESERVE_SHARE,2.*strong))'''
HISTORY='        self.previous_expansion=expansion'


def patches(a,b,module):
    if not (a or b):
        return []
    preference=f'''        history=getattr(self,"maintenance_history",[])
        prior_wear,prior_demand_bound,_=history[-1] if history else (0.,False,0.)
        level=min(history[-1][2],history[-2][2]) if len(history)==2 else 0.
        neutral=baseline*(1.-RESERVE_SHARE)
        uplift,signal,deduction,addition=desired_parts(
            baseline,neutral,prior_wear,prior_demand_bound,strong,level,weak,{a!r},{b!r},
            RESERVE_SHARE,MAX_SLOWDOWN)
        preference = neutral+uplift-deduction+addition
        state.update(b129_prior_wear=prior_wear,b129_prior_demand_bound=int(prior_demand_bound),
                     b129_level=level,b129_signal=signal,b129_uplift=uplift,
                     b129_expansion=addition,b129_deduction=deduction)'''
    history=HISTORY+'''
        history=getattr(self,"maintenance_history",[])
        history.append((state["depreciation"],desired<state["capacity"],
                        unmet_at_capacity(desired,output,state["capacity"])))
        self.maintenance_history=history[-2:]'''
    return [('import os','import os\n\n'+module),(PREFERENCE,preference),(HISTORY,history)]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--b128',type=Path,required=True)
    parser.add_argument('--maintenance',action='store_true')
    parser.add_argument('--persistent-demand',action='store_true')
    args,rest=parser.parse_known_args()
    with (args.b128/'Manifest.csv').open() as stream:
        manifest={r['path']:r for r in csv.DictReader(stream)}
    for name in ('Run_Investment.py','Investment_Signal.py'):
        raw=(args.b128/name).read_bytes()
        assert len(raw)==int(manifest[name]['bytes'])
        assert hashlib.sha256(raw).hexdigest()==manifest[name]['sha256']
    runner=(args.b128/'Run_Investment.py').read_text()
    extra=patches(args.maintenance,args.persistent_demand,
                  Path(__file__).with_name('Maintenance.py').read_text())
    anchor="    anchor='    injected="
    assert runner.count(anchor)==1
    runner=runner.replace(anchor,f'    selected.extend({extra!r})\n'+anchor)
    sys.argv=[sys.argv[0],*rest,'--new-expansion']
    print(f'B12-9 A={args.maintenance} B={args.persistent_demand}',flush=True)
    exec(compile(runner,'fixed B12-8 with B12-9 patches','exec'),
         {'__name__':'__main__','__file__':str(args.b128/'Run_Investment.py')})


if __name__=='__main__':
    main()
