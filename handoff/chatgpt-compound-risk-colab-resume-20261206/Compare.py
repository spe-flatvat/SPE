"""Compare a full resumed run to the immutable Work Git blobs."""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys

from Resume import FOLDER, PIN

KEY = ("condition","path","risk_case","mode","policy","year")


def table(data,key):
    rows={}
    for row in csv.DictReader(io.StringIO(data.decode(),newline="")):
        k=tuple(row[col] for col in key)
        if k in rows:
            raise ValueError(("duplicate key",k))
        rows[k]=row
    return rows


def compare(repo,output):
    run=lambda *args:subprocess.check_output(["git","-C",str(repo),*args])
    pinned=run("ls-tree","--name-only",PIN+":"+FOLDER.rstrip("/")).decode().splitlines()
    files={n for n in pinned if n.startswith(("Annual_","C5_")) or n in
           ("Cumulative.csv","Focus_Years.csv","Comparison.html","Validation.json")}
    if files!={p.name for p in output.iterdir()}:
        raise ValueError("Output filenames differ")
    records={}
    totals={"annual":0,"c5":0}
    for name in sorted(files):
        prior=run("cat-file","blob",PIN+":"+FOLDER+name)
        actual=(output/name).read_bytes()
        record=dict(bytes_identical=actual==prior,sha256=hashlib.sha256(actual).hexdigest())
        if name.endswith(".csv"):
            key=KEY if name!="Cumulative.csv" else (*KEY[:-1],"first_year","last_year")
            expected,observed=table(prior,key),table(actual,key)
            differences=[]
            for k in sorted(expected.keys()|observed.keys()):
                a,b=expected.get(k),observed.get(k)
                if a is None or b is None:
                    differences.append(dict(key=k,issue="missing in one dataset"))
                else:
                    for c in sorted(a.keys()|b.keys(),key=str):
                        if a.get(c)!=b.get(c):
                            differences.append(dict(key=k,column=c,fixed=a.get(c),resumed=b.get(c)))
            record.update(rows=len(observed),different_cells=len(differences),examples=differences[:10])
            if name.startswith("Annual_"):
                totals["annual"]+=len(observed)
            if name.startswith("C5_"):
                totals["c5"]+=len(observed)
        if name=="Validation.json":
            record["decoded_equal"]=json.loads(prior)==json.loads(actual)
        records[name]=record
    return dict(fixed=PIN,totals=totals,all_bytes_identical=all(r["bytes_identical"] for r in records.values()),
                files=records)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--report",type=Path,required=True)
    args=parser.parse_args()
    result=compare(args.repo,args.output)
    args.report.write_text(json.dumps(result,indent=2,ensure_ascii=False)+"\n")
    sys.exit(0 if result["all_bytes_identical"] and result["totals"]==dict(annual=4950,c5=4950) else 1)
