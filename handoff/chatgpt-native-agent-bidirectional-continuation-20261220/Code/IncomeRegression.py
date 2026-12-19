"""Isolate fixed-income replay effects of GFCF normalization and interest timing."""
import argparse
from pathlib import Path
import sys

import pandas as pd

from AgentYear import exact_patch

TOL = 1e-8
SECTORS = ("HH", "NFC", "FIN", "GG", "NPISH")

def normalized(text, target):
    old = f'{target} = {{s: P[s + "_GFCF"] / P["gdp_GFCF"] for s in {SECTORS!r}}}'
    # Upstream uses double quotes in the literal tuple.
    old = old.replace("'", '"')
    new = old.replace('P["gdp_GFCF"]',f'sum(P[q + "_GFCF"] for q in {SECTORS!r})')
    return exact_patch(text, old, new)


def opening_interest(text):
    start = text.index('        inc = par["interest_incremental"]')
    end = text.index("        pr = lambda",start)
    block = text[start:end]
    return (text[:start]+text[end:]).replace('        # ---------- cash flows (ledger) ----------',
                    block+'        # ---------- cash flows (ledger) ----------',1)


def main(args):
    sys.path.insert(0,str(args.claude/"Code"))
    import behavior_run as behavior
    import run_income as income
    from income_model import build_params
    from observed_loader import Obs
    parameters=build_params(Obs(str(args.stats)))
    files=(str(args.base),str(args.claude/"Data/Opening_Balance_Sheet_BOJ2026Q1.csv"),parameters)
    common=dict(h1_wage_is_primary=True,prop_on=True,oth_on=True,ss_cash_share=None)
    income_src=(args.claude/"Code/run_income.py").read_text()
    behavior_src=(args.claude/"Code/behavior_run.py").read_text()
    bf=dict(vars(behavior))
    exec(compile(normalized(behavior_src,"sh_old"),"<normalized behavior>","exec"),bf)

    def inc(src):
        ns=dict(vars(income))
        exec(compile(src,"<income replay>","exec"),ns)
        return pd.DataFrame(ns["IncRun"](*files,common).run().rows).set_index("year")

    def beh(cls, midyear):
        return pd.DataFrame(cls(*files,dict(common,force_new_path=True,
                         legacy_midyear_interest=midyear)).run().rows).set_index("year")

    uncorrected=inc(income_src)
    alloc=inc(normalized(income_src,"sh"))
    aligned=inc(opening_interest(normalized(income_src,"sh")))
    pairs = (
        ("fixed_inputs_original_paths",uncorrected,beh(behavior.BehRun,True)),
        ("normalized_both_legacy_interest",alloc,beh(bf["BehRun"],True)),
        ("normalized_both_opening_interest",aligned,beh(bf["BehRun"],False)),
        ("definition_change_opening_interest",alloc,aligned),
        ("definition_change_normalized_gfcf",uncorrected,alloc),
    )
    details=[]
    for case,left,right in pairs:
        columns=sorted(set(left.select_dtypes("number")) & set(right.select_dtypes("number")))
        for name in columns:
            diff=(left[name]-right[name]).abs()
            details.append((case,name,int(diff.idxmax()),float(diff.max()),float(diff.max())<=TOL))
    table=pd.DataFrame(details,columns=["case","field","year","max_abs_nominal_trn","within_strict_threshold"])
    table.to_csv(args.out,index=False)
    print("GFCF original share sum:",sum(parameters[s+"_GFCF"] for s in SECTORS)/parameters["gdp_GFCF"])
    print(table.groupby("case").max_abs_nominal_trn.max().to_string())


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("claude","base","stats","out"):
        p.add_argument("--"+name,type=Path,required=True)
    main(p.parse_args())
