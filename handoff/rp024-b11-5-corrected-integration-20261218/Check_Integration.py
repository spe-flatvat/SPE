"""Check the integrated annual and summary ledgers independently of Build.py."""
import argparse
import csv
import json
import math
from pathlib import Path

MODES=("B113_uniform","B113_reallocation")
POLICIES=("SQ","F","N3")
CUT={"TAIWAN":2028,"NANKAI":2032,"COMPOUND":2032}
GDP="real_gdp_trn"


def rows(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("out","base","fix"):
        p.add_argument("--"+name,type=Path,required=True)
    args=p.parse_args()
    out=args.out
    numeric=0
    maximum=0.
    def check(x,y):
        nonlocal numeric,maximum
        if x in ("",None,"N/A") or y in ("",None,"N/A"):
            assert x in ("",None,"N/A") and y in ("",None,"N/A"),(x,y)
            return
        a,b=float(x),float(y)
        assert math.isclose(a,b,rel_tol=0.,abs_tol=1e-9),(x,y)
        maximum=max(maximum,abs(a-b))
        numeric+=1
    def group(root):
        res={}
        for file in (root/"Annual").glob("*.csv"):
            for r in rows(file):
                k=(r["mode"],r["condition"],r["path"],r["risk_case"],r["policy"])
                block=res.setdefault(k,{})
                year=int(r["year"])
                assert year not in block
                block[year]=r
        assert all(set(block)==set(range(2026,2056)) for block in res.values())
        return res
    data=group(out)
    expected=group(args.base)
    assert data.keys()==expected.keys() and len(data)==201
    summaries={(r["mode"],r["condition"],r["path"],r["risk_case"],r["policy"]):r
               for r in rows(out/"Series_Summary.csv")}
    assert summaries.keys()==data.keys()
    fix={(r["mode"],r["risk"],int(r["year"])):r for r in rows(args.fix/"Comparison.csv")}
    native_cells=0
    for key,block in data.items():
        mode,cond,path,risk,policy=key
        s=summaries[key]
        for y,r in block.items():
            for basis,k in (("uniform",(MODES[0],cond,path,risk,policy)),
                            ("own",(mode,cond,path,"BACKGROUND",policy)),
                            ("same_sq",(mode,cond,path,"BACKGROUND","SQ")),
                            ("b10",("B10",cond,path,risk,policy)),
                            ("b9",("B9",cond,path,risk,policy))):
                ref=data.get(k,{}).get(y,{})
                for n in (GDP,"capital_close","formation","consumption_real_trn","gg_pb","central_uncovered_need"):
                    if n+"_vs_"+basis not in r:
                        continue
                    a,b=r.get(n),ref.get(n)
                    value=None if a in (None,"","N/A") or b in (None,"","N/A") else float(a)-float(b)
                    check(r.get(n+"_vs_"+basis),value)
            if cond=="A" and mode in MODES and policy=="N3":
                f=fix[mode,risk,y]
                for n,v in r.items():
                    if n+"_after" in f:
                        check(v,f[n+"_after"])
                        native_cells+=1

        if mode not in MODES:
            continue
        for col in (GDP,"consumption_real_trn","capital_close","formation","gg_pb","central_uncovered_need"):
            check(s[col+"_2055"],block[2055][col])
            check(s["signed_"+col+"_vs_uniform"],sum(float(r[col+"_vs_uniform"]) for r in block.values()))
        bg=data[mode,cond,path,"BACKGROUND",policy]
        if risk not in CUT:
            continue
        gaps=[float(block[y][GDP])-float(bg[y][GDP]) for y in range(2026,2056)]
        check(s["signed_own_bg"],sum(gaps))
        check(s["loss_only"],-sum(min(0.,v) for v in gaps))
        check(s["own_above"],sum(v>1e-7 for v in gaps))

        def first(predicate,length):
            for y in range(CUT[risk],2057-length):
                if all(predicate(block[z],bg[z]) for z in range(y,y+length)):
                    return y
            return None

        for label, predicate,length in (
            ("physical_clear_year",lambda a,b:float(a["backlog_real_trn"])<1e-9,1),
            ("gdp_recovery_year",lambda a,b:float(a[GDP])>=.99*float(b[GDP]),3),
            ("household_recovery_year",lambda a,b:float(a["household_real_resources"])>=.99*float(b["household_real_resources"]),3),
            ("fiscal_recovery_year",lambda a,b:float(a["central_uncovered_need"])-float(b["central_uncovered_need"])<=.01
                 and float(a["gg_pb"])-float(b["gg_pb"])>=-.01*float(b["nominal_gdp_trn"]),3)):
            check(s[label],first(predicate,length))
    retained_cells=0
    for file in (out/"Annual_Source").glob("*.csv"):
        old={(r["policy"],r["year"]):r for r in rows(args.base/"Annual"/file.name)}
        for r in rows(file):
            if r["condition"]=="A" and r["policy"]=="N3":
                continue
            previous=old[r["policy"],r["year"]]
            for n,v in r.items():
                assert v==previous.get(n,""),(file.name,r["policy"],r["year"],n)
                retained_cells+=1
    ledger_cells=0
    for kind in ("Investment","Fiscal","Allocation","Recovery"):
        for file in (args.fix/kind).glob("*.csv"):
            merged={(r["policy"],r["year"],r.get("scope")):r for r in rows(out/kind/file.name)}
            for r in rows(file):
                v=merged[r["policy"],r["year"],r.get("scope")]
                for field,value in r.items():
                    if field!="provenance":
                        assert v[field]==value,(file.name,r["year"],field)
                        ledger_cells+=1
    assert native_cells>0
    log=dict(numeric_checks=numeric,maximum_absolute_residual=maximum,
             f1_annual_comparison_cells=native_cells,f1_ledger_exact_cells=ledger_cells,
             retained_exact_source_cells=retained_cells,series_including_fixed_reference=len(data))
    (out/"Aggregation_Validation.json").write_text(json.dumps(log,indent=2)+"\n")
    print(json.dumps(log))


if __name__=="__main__":
    main()
