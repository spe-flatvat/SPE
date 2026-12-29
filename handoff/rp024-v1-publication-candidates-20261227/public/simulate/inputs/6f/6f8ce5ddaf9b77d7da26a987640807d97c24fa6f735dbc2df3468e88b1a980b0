"""Apply the fixed B12-11 integration patches with scheduled native technology."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import sys
from time import monotonic

MODE='B113_reallocation'
ROUTES=('A_NEGATIVE_M05','C_NEGATIVE_M05','C_BASE_1PCT')
RISKS=('BACKGROUND','TAIWAN','NANKAI','COMPOUND')
ZERO='            self.technology *= 1.  # B12-2: zero supply technology growth'


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('engine','cache','trees','fixed','work'):
        p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--route',choices=ROUTES,action='append')
    a=p.parse_args()
    sys.path.insert(0,str(a.engine.resolve()))
    from Run import configure,run_job
    import Run as engine
    import csv,hashlib
    def verify(root,name):
        row=next(r for r in csv.DictReader((root/'Manifest.csv').read_text().splitlines()) if r['path']==name)
        raw=(root/name).read_bytes()
        assert len(raw)==int(row['bytes']) and hashlib.sha256(raw).hexdigest()==row['sha256']
        return raw
    for name in ('Run.py','Allocation.py','Fetch.py','git','Analyze.py'):
        verify(a.engine,name)
    prior=json.loads(verify(a.fixed,'ON_Patches.json'))
    assert sum(new==ZERO for old,new in prior)==1
    common=[tuple(pair) for pair in prior if pair[1]!=ZERO]
    assert not any('applied_cash=' in new or 'b123_applied_expansion' in new for _,new in common)
    original_growth=engine.growth_patches
    engine.growth_patches=lambda cfg:[*original_growth(cfg),*common]
    original_runner=engine.runner
    old='if selection and self.b4["mode"]!="OFF":'
    new='if (selection or not mode["vat"]) and self.b4["mode"]!="OFF":'
    pilot_stage=("        pilot_runner = stage / 'Run.py'\n"
                 f"        pilot_runner.write_text(patch(pilot_runner.read_text(),{old!r},{new!r}))\n")
    def with_pilot(path,risks,settings,root,stage):
        entry=original_runner(path,risks,settings,root,stage)
        code=entry.read_text()
        marker="        anchor = '        runmode="
        assert code.count(marker)==1
        stage_patch=f"        code = code.replace(anchor_growth, {pilot_stage!r} + anchor_growth)\n"
        entry.write_text(code.replace(marker,stage_patch+marker))
        return entry
    engine.runner=with_pilot
    work=a.work.resolve()
    work.mkdir(parents=True,exist_ok=True)
    cases=configure(a.cache.resolve())
    routes=a.route or ROUTES
    (work/'Cases.json').write_text(json.dumps(cases,indent=2)+'\n')
    (work/'Jobs.json').write_text(json.dumps({f'{MODE}__{r}':RISKS for r in routes},indent=2)+'\n')
    (work/'Patches.json').write_text(json.dumps(common,indent=2)+'\n')
    def run(route):
        start=monotonic()
        name,status=run_job(a.cache.resolve(),work,a.trees.resolve(),(MODE,route,RISKS,cases[MODE]))
        print(f'{name} exit={status} elapsed_sec={monotonic()-start:.2f}',flush=True)
        return status
    with ThreadPoolExecutor(max_workers=2) as pool:
        return bool(sum(pool.map(run,routes)))


if __name__=='__main__':
    sys.exit(main())
