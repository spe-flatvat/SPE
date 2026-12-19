"""Add a decision-only filter to the fixed B12-9 stack."""
import argparse
import csv
import hashlib
from pathlib import Path
import sys

OLD='unmet_at_capacity(desired,output,state["capacity"])))'
NEW='''b1211_observe(state,desired,output,trace)))'''
OBSERVER='''

def b1211_observe(state, desired, output, trace):
    excluded=marginal_authorized(state["ordinary_funding_cap"],state["ordinary_wanted"],
                                 state["b129_expansion"])
    eligible=adjusted_unmet(desired,output,state["capacity"],excluded)
    trace.update(b1211_excluded=excluded,b1211_decision_demand=desired-excluded,
                  b1211_raw_signal=unmet_at_capacity(desired,output,state["capacity"]),
                  b1211_filtered_signal=eligible)
    return eligible
'''


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--b129',required=True,type=Path)
    p.add_argument('--decision-filter',action='store_true')
    a,rest=p.parse_known_args()
    with (a.b129/'Manifest.csv').open() as f:
        manifest={r['path']:r for r in csv.DictReader(f)}
    for name in ('Run_Maintenance.py','Maintenance.py'):
        raw=(a.b129/name).read_bytes()
        assert len(raw)==int(manifest[name]['bytes'])
        assert hashlib.sha256(raw).hexdigest()==manifest[name]['sha256']
    runner=(a.b129/'Run_Maintenance.py').read_text()
    if a.decision_filter:
        module=Path(__file__).with_name('Decision_Filter.py').read_text()+OBSERVER
        insert=[('import os','import os\n\n'+module),(OLD,NEW)]
        # Run_Maintenance injects its extra list into the B12-8 wrapper.
        token="    extra=patches(args.maintenance,args.persistent_demand,\n                  Path(__file__).with_name('Maintenance.py').read_text())"
        assert runner.count(token)==1
        runner=runner.replace(token,token+f'\n    extra.extend({insert!r})')
    sys.argv=[sys.argv[0],*rest,'--maintenance','--persistent-demand']
    print(f'B12-11 decision_filter={a.decision_filter}; identities=1e-9; levels=1e-6',flush=True)
    exec(compile(runner,'fixed B12-9 with B12-11 decision-only filter','exec'),
         {'__name__':'__main__','__file__':str(a.b129/'Run_Maintenance.py')})


if __name__=='__main__':
    main()
