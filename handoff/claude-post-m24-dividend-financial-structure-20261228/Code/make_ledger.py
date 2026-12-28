"""Case ledger, register of reused originals (SHA-256 of real bytes).
usage: make_ledger.py VIEW PLAN_CSV OUT_DIR RUNTIME_BASE_DIR"""
import csv, hashlib, sys
from pathlib import Path

view, plan, out, base = map(Path, sys.argv[1:])
COMMITS = {"REUSED_M24at": "9266075115c45552bc2f370f5f7e429e30007606", "REUSED_2b15039": "2b1503947a3eb95e8ba1285eb71396b23c3f2d5f",
           "NEW": "this delivery"}
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
jobs = {}
for f in sorted((out / "Config").glob("Jobs_*.txt")):
    for line in f.read_text().splitlines():
        t, pol, *rest = line.split(); jobs[t] = rest
rows, reuse = [], []
for m in csv.DictReader(plan.open()):
    job = f'{m["arm"]}_{m["case"]}'
    switches = [x for x in jobs.get(job, []) if x.split("=")[0] in ("SPE_NFC_DIV", "SPE_BANK_LIQ_BASIS", "SPE_BANK_GOV_SCREEN",
                "SPE_BANK_IRR_LIMIT", "SPE_BANK_LIQ_MIN", "SPE_DIV_SPEED", "SPE_DIV_TARGET", "SPE_DIV_FLOOR")]
    ok = m["status"] == "AVAILABLE"
    done = out / "Logs/cases" / (job + ".done")
    rows.append(dict(tag=m["tag"], arm=m["arm"], growth=m["growth"], crisis=m["crisis"], policy=m["policy"], origin=m["origin"],
                     source_commit=COMMITS[m["origin"]], source_run=m["source"],
                     status="COMPLETED" if ok else "NOT_AVAILABLE (B3: not converged at 2047 in 2b15039)", last_year=2055 if ok else 2046,
                     seconds=done.read_text().split("sec=")[-1].strip() if m["origin"] == "NEW" and done.exists() else "",
                     switches=" ".join(switches)))
    if m["origin"] != "NEW" and ok:
        src = (view / ("X_" + m["tag"])).resolve()
        rel = "handoff/" + str(src).split("/handoff/", 1)[1]
        for f in sorted(src.glob("*.csv")):
            reuse.append(dict(tag=m["tag"], kind="output", source_commit=COMMITS[m["origin"]], path=f"{rel}/{f.name}",
                              bytes=f.stat().st_size, sha256=sha(f)))
for f in sorted(p for p in base.rglob("*") if p.is_file() and "__pycache__" not in p.parts):
    rel = "handoff/" + str(f.resolve()).split("/handoff/", 1)[1]
    reuse.append(dict(tag="", kind="runtime_base", source_commit=COMMITS["REUSED_2b15039"], path=rel, bytes=f.stat().st_size, sha256=sha(f)))
for name, data in (("Case_Ledger.csv", rows), ("Reuse_Register.csv", reuse)):
    with (out / name).open("w", newline="") as h:
        w = csv.DictWriter(h, fieldnames=list(data[0]), lineterminator="\n"); w.writeheader(); w.writerows(data)
print(len(rows), "cases;", len(reuse), "reused files")
