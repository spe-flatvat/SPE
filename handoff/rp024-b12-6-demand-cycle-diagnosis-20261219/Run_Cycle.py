"""Execute B12-5 with the fixed B12-2 supply-technology switch and observations."""
import argparse
import csv
import hashlib
from pathlib import Path
import sys

TOL={'demand':1e-9,'level':1e-6,'index':1e-9}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--b125',required=True,type=Path)
    parser.add_argument('--b122',required=True,type=Path)
    args,rest=parser.parse_known_args()
    def fixed(root,name):
        with (root/'Manifest.csv').open() as stream:
            row=next(r for r in csv.DictReader(stream) if r['path']==name)
        data=(root/name).read_bytes()
        assert len(data)==int(row['bytes']) and hashlib.sha256(data).hexdigest()==row['sha256']
        return data.decode()
    runner=fixed(args.b125,'Run_Common.py')
    fixed(args.b125,'Common_Income.py')
    ns={'__name__':'fixed_zero'}
    exec(compile(fixed(args.b122,'Run_Zero.py'),'fixed B12-2 switch','exec'),ns)
    tech=(ns['OLD'],ns['ZERO'])
    module=Path(__file__).with_name('Demand_Trace.py').read_text()
    anchor='    run.growth_patches=lambda cfg:[*original(cfg),*patches]'
    injected=f"""    patches.extend([
        {tech!r},
        ('def common(source):','def cycle_original_common(source):'),
        ('def n3(source):','def cycle_original_n3(source):'),
        ('import os','import os\\n\\n'+{module!r}),
    ])
"""
    assert runner.count(anchor)==1
    sys.argv=[sys.argv[0],*rest]
    print(f'B12-6 tolerance={TOL}',flush=True)
    exec(compile(runner.replace(anchor,injected+anchor),'fixed B12-5 with B12-6 patches','exec'),
         {'__name__':'__main__','__file__':str(args.b125/'Run_Common.py')})


if __name__=='__main__':
    main()
