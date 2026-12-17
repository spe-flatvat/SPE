"""Check fixed candidate parameters, full B11 key space and provenance."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from Analyze import read, val
from Fetch import fetch, pinned, ROUTES
from Integrate import B113_PIN, B113_DIR, RISKS
from Run import OFF, IMPROVED

p=argparse.ArgumentParser(description=__doc__)
for k in ("out","cache","template"):
    p.add_argument("--"+k,type=Path,required=True)
a=p.parse_args()
out=a.out
b113_manifest=fetch(a.cache,B113_PIN,B113_DIR+"/Manifest.csv")
b113_index={r["path"]:r for r in read(b113_manifest)}
for name in ("Allocation.py","B11-4_Candidates.json"):
    original=fetch(a.cache,B113_PIN,B113_DIR+"/"+name)
    row=b113_index[name]
    raw=original.read_bytes()
    assert sha256(raw).hexdigest()==row["sha256"] and len(raw)==int(row["bytes"])
    if name=="Allocation.py":
        assert raw==(out/name).read_bytes()
    else:
        assert json.loads(raw)["cases"]==json.loads((out/"Cases.json").read_text())
b10_index={r["path"]:r for r in read(pinned(a.cache,"b105","Manifest.csv"))}
ui_template=a.template.read_bytes()
assert sha256(ui_template).hexdigest()==b10_index["Comparison.html"]["sha256"]
provenance=read(out/"Provenance.csv")
expected={(m,route,risk) for m in (OFF,IMPROVED) for route in ROUTES for risk in RISKS}
seen=set()
total=0
unconverged=[]
for r in provenance:
    m,route,risk=r["tag"].removesuffix(".csv").split("__")
    assert (m,route,risk) not in seen
    seen.add((m,route,risk))
    assert int(r["rows"])==90
    table=read(out/"Annual"/f"{route}__{m}__{risk}.csv")
    assert len(table)==90
    family,path=route.split("_",1)
    assert {(x["condition"],x["path"],x["risk_case"],x["policy"],int(x["year"])) for x in table}=={
        (family,path,risk,q,y) for q in ("SQ","F","N3") for y in range(2026,2056)}
    assert all(val(x,"real_gdp_trn")==580 and val(x,"nominal_gdp_trn")==600 for x in table if x["year"]=="2026")
    assert all(val(x,"allocation_transfer")==0 for x in table if m==OFF or x["year"]=="2026")
    unconverged.extend((m,route,risk,p) for p in ("SQ","F","N3")
        if any(x["policy"]==p and x["converged"]!="True" for x in table))
    total+=len(table)
assert seen==expected and total==2160
assert len(read(out/"A_Compatibility.csv"))==720
checks=read(out/"Checks.csv")
assert all(int(c["failed"])==0 for c in checks)
repros=[r for r in provenance if r["source"]=="REPRODUCED"]
assert len(repros)==2 and all(float(r["reproduction_max_abs"])<2e-7 for r in repros)
counts={k:sum(int(r["series"]) for r in provenance if r["source"]==k)
        for k in ("NATIVE_NEW","REPRODUCED","B11-2ケース7固定","B11-3固定")}
assert counts=={"NATIVE_NEW":51,"REPRODUCED":6,"B11-2ケース7固定":9,"B11-3固定":6}
summary=dict(parameter_precision="PASS",allocation_source_byte_identity="PASS",
             layout_template_byte_identity="PASS",annual_rows=total,origin=counts,
             reproduction_cells=sum(int(x["reproduction_cells"]) for x in repros),
             reproduction_max_difference=max(float(x["reproduction_max_abs"]) for x in repros),
             native_checks=sum(int(x["n"]) for x in checks),unconverged_series=unconverged,
             A_C_legacy_comparison_rows=720)
(out/"Integration_Validation.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2)+"\n")
print(json.dumps(summary,ensure_ascii=False))
