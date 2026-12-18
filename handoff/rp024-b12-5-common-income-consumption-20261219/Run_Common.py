"""Stage the B12-5 experiment on the fixed B11 runner."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
from time import monotonic

MODE='B113_reallocation'
ROUTE='C_NEGATIVE_M05'
JOB=f'{MODE}__{ROUTE}'
TOL={'level':1e-6,'index':1e-9}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('engine','f1','cache','trees','work'):
        p.add_argument('--'+k,type=Path,required=True)
    p.add_argument('--common-income',action='store_true')
    a=p.parse_args()
    sys.path[:0]=[str(a.engine.resolve()),str(a.f1.resolve())]
    import Run as run
    import Run_F1 as f1
    for k,digest in f1.SHA256.items():
        assert hashlib.sha256((a.engine/k).read_bytes()).hexdigest()==digest
    assert hashlib.sha256((a.f1/'Run_F1.py').read_bytes()).hexdigest()=='eb590acbfbc1ebaf5c848403ee106305c2a4417c4a195a2b48d26a6597e9560f'
    original=run.growth_patches
    patches=[(f1.OLD,f1.NEW)]
    if a.common_income:
        module=Path(__file__).with_name('Common_Income.py').read_text()
        patches.extend([
            ('def common(source):','def original_common(source):'),
            ('def n3(source):','def original_n3(source):'),
            ('import os','import os\n\n'+module),
        ])
    run.growth_patches=lambda cfg:[*original(cfg),*patches]
    if a.common_income:
        original_runner=run.runner
        option_old='if selection and self.b4["mode"]!="OFF":'
        option_new='if (selection or not mode["vat"]) and self.b4["mode"]!="OFF":'
        # B10-3 originally skips structural inputs in the VAT pilot. Enable them
        # for this ON experiment while leaving pilot VAT and B3 choice alone.
        pilot_stage=(
            "        pilot_runner = stage / 'Run.py'\n"
            f"        pilot_runner.write_text(patch(pilot_runner.read_text(),{option_old!r},{option_new!r}))\n"
        )
        def with_pilot(path,risks,settings,root,stage):
            entry=original_runner(path,risks,settings,root,stage)
            code=entry.read_text()
            marker="        anchor = '        runmode="
            assert code.count(marker)==1
            stage_patch=f"        code = code.replace(anchor_growth, {pilot_stage!r} + anchor_growth)\n"
            entry.write_text(code.replace(marker,stage_patch+marker))
            return entry
        run.runner=with_pilot
        (a.work/'Pilot_Patch.diff').parent.mkdir(parents=True,exist_ok=True)
        (a.work/'Pilot_Patch.diff').write_text(f"--- B10-3 staged Run.py\n+++ B10-3 staged Run.py\n-{option_old}\n+{option_new}\n")
    work=a.work.resolve()
    if (work/'native'/JOB).exists():
        raise FileExistsError(JOB)
    work.mkdir(parents=True,exist_ok=True)
    cases=run.configure(a.cache.resolve())
    (work/'Cases.json').write_text(json.dumps(cases,indent=2)+'\n')
    (work/'Jobs.json').write_text(json.dumps({JOB:['BACKGROUND']},indent=2)+'\n')
    (work/'Patches.json').write_text(json.dumps(patches,indent=2)+'\n')
    print(json.dumps(dict(mode=MODE,route=ROUTE,risk='BACKGROUND',common_income=a.common_income,tolerances=TOL)),flush=True)
    start=monotonic()
    name,status=run.run_job(a.cache.resolve(),work,a.trees.resolve(),(MODE,ROUTE,('BACKGROUND',),cases[MODE]))
    print(f'{name} exit={status} elapsed_sec={monotonic()-start:.2f}',flush=True)
    return status


if __name__=='__main__':
    sys.exit(main())
