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
    PINNED={'Run.py': (7365, 'c34ce7378b028ccd80bb59f8ac125290dc45cae68eeb692b4039320ebff7a2e3'), 'Allocation.py': (652, '721713e0f44058eaf87e366586e691dd100816643f35ea6b3e0744ba70f21603'), 'Fetch.py': (2919, '62cfeab5e0885fabb8905f905820bfb4b5fc017fea2be7e67f76c4e4590ecb51'), 'git': (2069, '275637a9004060e1e12131a1c65a2ff3d7f8939530136361e92f5f1565a8cfab'), 'Analyze.py': (22375, 'f1f28abd07605f3bd1916c782ceed49d639f9379206d2ba06c06759015df4185'), 'ON_Patches.json': (10321, 'cb12254594eb11057c18b490b7221bd61ebb9814f00d6c0a58b107f7375ff09f')}
    def verify(root,name):
        raw=(root/name).read_bytes()
        assert (len(raw),hashlib.sha256(raw).hexdigest())==PINNED[name]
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
