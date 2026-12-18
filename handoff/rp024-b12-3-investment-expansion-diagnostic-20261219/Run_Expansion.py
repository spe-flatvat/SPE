"""Run B12-3 using the fixed B12-2 supply switch and B11-5 annual E."""
import argparse
import csv
import hashlib
import importlib
import json
from pathlib import Path
import sys
from time import monotonic

MODE="B113_reallocation"
TAG=f"{MODE}__C_NEGATIVE_M05__BACKGROUND.csv"
TOLERANCES={"money":1e-6,"index":1e-9}
OLD='''        preference = baseline*(1.-RESERVE_SHARE-min(MAX_SLOWDOWN,2.*weak)+
                               min(RESERVE_SHARE,2.*strong))'''
OPEN="   production_state=production.open(y,t['labor'],legacy)"
B12_RUN_SHA="89cac4536a4e3fb82c56968e03ee0d317e74bdac97bfa949c05a9b5197defea4"
B11_INVEST_SHA="1d81c2c661254a3eca674ec72029d003910f9024629d6571cf60db2348686360"


def read(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))


def baseline_input(base):
    path=base/"Investment"/TAG
    raw=path.read_bytes()
    assert hashlib.sha256(raw).hexdigest()==B11_INVEST_SHA
    subset=sorted((r for r in read(path) if r["policy"]=="N3"),key=lambda r:int(r["year"]))
    assert [int(r["year"]) for r in subset]==list(range(2026,2056))
    rows=[]
    for r in subset:
        assert (r["condition"],r["path"],r["risk_case"],r["case"])==("C","NEGATIVE_M05","BACKGROUND",MODE)
        cap,weak,strong,wanted=(float(r[n]) for n in
            ("ordinary_finance","prevailing_weakness","prevailing_expansion","ordinary_wanted"))
        assert min(cap,weak,strong,wanted)>=0.
        expansion=min(.10,2.*strong)
        assert abs(wanted-cap*(.9-min(.35,2.*weak)+expansion))<=TOLERANCES["money"]
        rows.append(dict(year=int(r["year"]),fixed_indicator=strong,fixed_expansion=expansion,
                         fixed_weakness=weak,fixed_finance=cap,fixed_wanted=wanted))
    return rows


def expansion_patches(fixed_years,enabled):
    if not enabled:
        return []
    new=f'''        natural_expansion = min(RESERVE_SHARE,2.*strong)
        b123 = getattr(self,"b123_n3",False)
        applied_expansion = {fixed_years!r}[year-2026] if b123 else natural_expansion
        preference = baseline*(1.-RESERVE_SHARE-min(MAX_SLOWDOWN,2.*weak)+applied_expansion)
        if b123:
            state.update(b123_natural_expansion=natural_expansion,b123_applied_expansion=applied_expansion)'''
    traced="""   production.b123_n3=True
   production_state=production.open(y,t['labor'],legacy)
   production_state.update(b123_old_core_native=b6_core_native,b123_labor_native=b6_labor_native,
      b123_labor_anchor=production.labor_anchor,b123_b6_factor=b6_factor,
      b123_nonlabor_factor=self.base[y]['nonlabor_factor'],
      b123_population=self.base[y]['macro_row']['population_persons'])"""
    return [(OLD,new),(OPEN,traced)]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("engine","base","b12","f1","cache","trees","work"):
        parser.add_argument("--"+name,type=Path,required=True)
    args=parser.parse_args()
    for root in (args.engine,args.b12,args.f1):
        sys.path.insert(0,str(root.resolve()))
    import Run_Zero as zero
    import Run as run
    import Run_F1 as f1
    assert hashlib.sha256((args.b12/"Run_Zero.py").read_bytes()).hexdigest()==B12_RUN_SHA
    for name,digest in zero.B11_FILES.items():
        assert hashlib.sha256((args.engine/name).read_bytes()).hexdigest()==digest
    assert hashlib.sha256((args.f1/"Run_F1.py").read_bytes()).hexdigest()==zero.F1_RUN_HASH
    rows=baseline_input(args.base)
    year_values=tuple(row["fixed_expansion"] for row in rows)
    assert not expansion_patches(year_values,False)
    work=args.work.resolve()
    work.mkdir(parents=True,exist_ok=True)
    cases=run.configure(args.cache.resolve())
    (work/"Cases.json").write_text(json.dumps(cases,indent=2)+"\n")
    (work/"Jobs.json").write_text(json.dumps({f"{MODE}__{zero.ROUTE}":["BACKGROUND"]},indent=2)+"\n")
    with (work/"Fixed_Expansion.csv").open("w",newline="") as stream:
        writer=csv.DictWriter(stream,list(rows[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    original=run.growth_patches
    run.growth_patches=lambda settings:[*original(settings),*zero.additions(f1,True),*expansion_patches(year_values,True)]
    if (work/"native"/f"{MODE}__{zero.ROUTE}").exists():
        raise FileExistsError("Use a fresh output directory")
    print(json.dumps(dict(mode=MODE,route=zero.ROUTE,risk="BACKGROUND",intervention_policy="N3",
                          tolerances=TOLERANCES)),flush=True)
    start=monotonic()
    name,status=run.run_job(args.cache.resolve(),work,args.trees.resolve(),
                           (MODE,zero.ROUTE,("BACKGROUND",),cases[MODE]))
    print(f"{name} exit={status} elapsed_sec={monotonic()-start:.2f}",flush=True)
    return status


if __name__=="__main__":
    sys.exit(main())
