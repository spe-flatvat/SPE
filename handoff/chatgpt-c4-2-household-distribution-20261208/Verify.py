"""Compare fixed C6/C7 controls and quantify the residual-MPC envelope."""
import argparse
import csv
import io
import json
from pathlib import Path
import subprocess

PIN="43113c6b486ab41c5e945948de29f9927ea12022"
BASE="handoff/chatgpt-c6-c7-supply-calibration-20261208/"
KEY=("condition","path","risk_case","mode","policy","year")


def table(csv_text):
    rows={}
    for row in csv.DictReader(io.StringIO(csv_text)):
        k=tuple(row[f] for f in KEY)
        if k in rows:
            raise ValueError(("duplicate",k))
        rows[k]=row
    return rows


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--report",type=Path,required=True)
    p.add_argument("--residual",type=Path,required=True)
    args=p.parse_args()
    root=args.output
    checked={}
    for c in ("A","C"):
        for kind in ("Annual","C5"):
            name=f"{kind}_NONE_{c}.csv"
            raw=subprocess.check_output(["git","-C",str(args.repo),"cat-file","blob",PIN+":"+BASE+name]).decode()
            old=table(raw)
            new=table((root/name).read_text())
            common=old[next(iter(old))].keys() & new[next(iter(new))].keys()
            if old.keys()!=new.keys():
                raise ValueError(("keys",name))
            diffs=[(k,col,old[k][col],new[k][col]) for k in old for col in common if old[k][col]!=new[k][col]]
            if diffs:
                raise ValueError(("fixed projected byte equality",name,diffs[:5]))
            flat=table((root/f"{kind}_COMMON_FLAT_{c}.csv").read_text())
            assert all(flat[k][f]==new[k][f] for k in new for f in new[k] if f!="scenario")
            checked[name]=dict(rows=len(old),identical_common_columns=len(common),common_flat_equal=True)
    result=[]
    for scenario in ("COMMON_CELL","STAT_CELL","SUPPLY_CELL"):
        names=(f"Annual_{scenario}_C.csv",f"Annual_{scenario}.csv")
        path=next(root/n for n in names if (root/n).is_file())
        for row in csv.DictReader(path.open()):
            if row["path"]!="NEGATIVE_M05":
                continue
            flow=float(row["c42_cash_unallocated"])
            result.append(dict(scenario=scenario,policy=row["policy"],year=row["year"],
                unallocated_cash_nominal_trn=flow,
                low_mpc_change_in_weighted_cash_nominal_trn=flow*(.60-.72),
                high_mpc_change_in_weighted_cash_nominal_trn=flow*(.80-.72),
                method="STATIC_RESIDUAL_ONLY_NOT_GDP_RECALCULATION"))
    with args.residual.open("w") as f:
        w=csv.DictWriter(f,fieldnames=list(result[0]),lineterminator="\n")
        w.writeheader()
        w.writerows(result)
    args.report.write_text(json.dumps(dict(fixed=PIN,checked=checked,residual_rows=len(result)),indent=2)+"\n")


if __name__=="__main__":
    main()
