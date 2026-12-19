"""Run fixed B12-12 with the existing B10-4 finite financing switch."""
import argparse
import csv
import hashlib
import inspect
from pathlib import Path
import sys


def verified(root,name):
    row=next(r for r in csv.DictReader((root/'Manifest.csv').read_text().splitlines()) if r['path']==name)
    b=(root/name).read_bytes()
    assert len(b)==int(row['bytes']) and hashlib.sha256(b).hexdigest()==row['sha256'],name
    return b


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--b1212',required=True,type=Path)
    p.add_argument('--engine',required=True,type=Path)
    a,rest=p.parse_known_args()
    sys.path.insert(0,str(a.engine.resolve()))
    verified(a.engine,'Run.py')
    import Run as engine
    source=inspect.getsource(engine.run_job)
    old='"--path",route,"--mode","OFF"'
    assert source.count(old)==1
    exec(compile(source.replace(old,'"--path",route,"--mode","ON"'),'policy-compliant runner with B10-4 ON','exec'),vars(engine))
    runner=verified(a.b1212,'Run_Full.py').decode()
    old="RISKS=('BACKGROUND','TAIWAN','NANKAI','COMPOUND')"
    assert runner.count(old)==1
    sys.argv=[sys.argv[0],'--engine',str(a.engine),*rest]
    exec(compile(runner.replace(old,"RISKS=('TAIWAN','NANKAI','COMPOUND')"),'fixed B12-12 crisis execution','exec'),
         {'__name__':'__main__','__file__':str(a.b1212/'Run_Full.py')})


if __name__=='__main__':
    main()
