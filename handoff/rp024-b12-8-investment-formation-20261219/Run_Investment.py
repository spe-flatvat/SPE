"""Compose the fixed B12-6 stack and the limited B12-8 expansion switch."""
import argparse
import csv
import hashlib
from pathlib import Path
import sys

TOL={'level':1e-6,'index':1e-9}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--b126',required=True,type=Path)
    p.add_argument('--new-expansion',action='store_true')
    args,rest=p.parse_known_args()
    def fixed(name):
        path=args.b126/name
        with (args.b126/'Manifest.csv').open() as stream:
            row=next(r for r in csv.DictReader(stream) if r['path']==name)
        b=path.read_bytes()
        assert len(b)==int(row['bytes']) and hashlib.sha256(b).hexdigest()==row['sha256']
        return b.decode()
    runner=fixed('Run_Cycle.py')
    fixed('Demand_Trace.py')
    selected=[]
    if args.new_expansion:
        module=Path(__file__).with_name('Investment_Signal.py').read_text()
        old='        expansion=max(0.,min(orders_growth,utilization),1.-output/desired)'
        new='        expansion=realized_expansion(sales_growth,orders_growth,utilization)'
        selected=[('import os','import os\n\n'+module),(old,new)]
    # Add to the first-level list before the other static Growth source hooks.
    anchor='    injected=f"""    patches.extend(['
    assert runner.count(anchor)==1
    runner=runner.replace(anchor,'    patches='+repr(selected)+'\n'+anchor+'\n        *{patches!r},')
    sys.argv=[sys.argv[0],*rest]
    print(f'B12-8 new_expansion={args.new_expansion} tolerance={TOL}',flush=True)
    exec(compile(runner,'fixed B12-6 with B12-8 switch','exec'),
         {'__name__':'__main__','__file__':str(args.b126/'Run_Cycle.py')})


if __name__=='__main__':
    main()
