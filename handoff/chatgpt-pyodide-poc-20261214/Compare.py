"""Compare browser or native adapter output with both pinned annual series."""
import csv
import json
import math
from pathlib import Path
import sys

KEY=("scenario","condition","path","risk_case","policy","year")
BASE_FIELDS=("real_gdp_trn","nominal_gdp_trn","tax_revenue_trn","pb","gg_pb",
             "household_resource_nominal_trn","consumption_real_trn","investment_real_trn",
             "central_debt","central_uncovered_need","backlog_real_trn","repairs_real_trn")
CROSS_KEYS=("actual_debt","resolution_converged","resolution_iterations")


def key(row):
    return tuple(str(row[k]) for k in KEY)


def compare(reference,file,output):
    artifact=json.loads(file.read_text())
    calculated=artifact.get("result",artifact)["rows"]
    assert len(calculated)==30 and len({key(r) for r in calculated})==30
    refs=json.loads(reference.read_text())
    rows=[]
    peaks={}
    for label, fixed in refs.items():
        expected={key(r):r for r in fixed}
        assert set(expected)=={key(r) for r in calculated}
        for value in calculated:
            ref=expected[key(value)]
            for field in (*BASE_FIELDS,*CROSS_KEYS):
                a=value[field]
                b=ref.get(field)
                if field in CROSS_KEYS:
                    assert (a is None and b in ("",None)) or str(a)==b,(label,field,key(value))
                    continue
                b=float(b)
                assert math.isfinite(a) and math.isfinite(b)
                absolute=abs(a-b)
                relative=absolute/abs(b) if b else None
                info=peaks.setdefault((label,field),[0.,0.])
                info[0]=max(info[0],absolute)
                if relative is not None:
                    info[1]=max(info[1],relative)
                rows.append(dict(reference=label,**dict(zip(KEY,key(value))),metric=field,
                                 measured=a,fixed=b,absolute=absolute,relative=relative))
    with (output/"Differences.csv").open("w",newline="") as stream:
        writer=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    (output/"Numeric_Summary.json").write_text(json.dumps([
        dict(reference=label,metric=field,max_abs=values[0],max_rel_nonzero=values[1])
        for (label,field),values in peaks.items()],indent=2)+"\n")
    with (output/"Annual.csv").open("w",newline="") as stream:
        writer=csv.DictWriter(stream,fieldnames=list(calculated[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(calculated)


if __name__=="__main__":
    compare(*map(Path,sys.argv[1:]))
