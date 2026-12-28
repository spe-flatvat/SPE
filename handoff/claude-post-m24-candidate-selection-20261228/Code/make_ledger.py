"""Case ledger, register of reused originals (SHA-256 of real bytes) and file manifest.
usage: make_ledger.py W_DIR OUT_DIR     W_DIR holds r/ (repo clone), at/ (M24at originals), early/plan.csv, early/view"""
import csv, hashlib, re, sys
from pathlib import Path

W, out = map(Path, sys.argv[1:])
COMMITS = {"REUSED_M24at": "9266075115c45552bc2f370f5f7e429e30007606", "REUSED_0ca39fd4": "0ca39fd43afc754a5c7005838d0e7d1d342685ce",
           "REUSED_496e5c84": "496e5c84", "NEW": "this delivery"}
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
jobs = {}
for f in ("Config/Jobs.txt", "Config/Jobs_CB_Rate.txt"):
    for line in (out / f).read_text().splitlines():
        t, *rest = line.split(); jobs[t] = rest
rows, reuse = [], []
for m in csv.DictReader((W / "early/plan.csv").open()):
    g, c, _, p = m["case"].split("_")
    job = f'{m["arm"]}_{m["case"]}'
    row = dict(tag=m["tag"], arm=m["arm"], growth=g, crisis=c, policy=p, origin=m["origin"], source_commit=COMMITS[m["origin"]],
               source_run=m["source"] if m["origin"] != "NEW" else job, status="", last_year="", seconds="", failed_attempts=0,
               extra_settings=" ".join(x for x in jobs.get(job, []) if re.match(r"SPE_(NFC_DIV|CB_|GOV_DELIVERY|BANK_LIQ_MIN)", x)))
    if m["status"] == "AVAILABLE":
        row["status"], row["last_year"] = "COMPLETED", 2055
    fails = sorted((out / "Logs/failed_attempts").glob(job + ".*.log"))
    row["failed_attempts"] = len(fails)
    if m["status"] != "AVAILABLE" and fails:
        head = fails[-1].read_text().splitlines()[0]
        row["status"], row["last_year"] = "NOT_CONVERGED", head.split("last_year=")[-1]
    elif m["status"] != "AVAILABLE":
        row["status"] = "NOT_EXECUTED"
    done = out / "Logs/cases" / (job + ".done")
    if m["origin"] == "NEW" and done.exists():
        row["seconds"] = done.read_text().split("sec=")[-1].strip()
    rows.append(row)
    if m["origin"] != "NEW" and m["status"] == "AVAILABLE":
        src = (W / "early/view" / ("X_" + m["tag"])).resolve()
        rel = str(src).split("/r/", 1)[-1] if "/r/" in str(src) else str(src).split("/at/", 1)[-1]
        for f in sorted(src.glob("*.csv")):
            reuse.append(dict(tag=m["tag"], kind="output", source_commit=COMMITS[m["origin"]], path=f"{rel}/{f.name}", bytes=f.stat().st_size, sha256=sha(f)))
rt = W / "r/handoff/claude-post-m24-integrated-financial-constraints-20261228/Runtime/bank_cb"
for f in sorted(p for p in rt.rglob("*") if p.is_file()):
    reuse.append(dict(tag="", kind="runtime", source_commit=COMMITS["REUSED_0ca39fd4"], path=str(f.relative_to(W / "r")), bytes=f.stat().st_size, sha256=sha(f)))


def write(name, data):
    with (out / name).open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(data[0]), lineterminator="\n"); w.writeheader(); w.writerows(data)


write("Case_Ledger.csv", rows); write("Reuse_Register.csv", reuse)
files = sorted(p for p in out.rglob("*") if p.is_file() and p.name not in ("Manifest.csv", "SHA256SUMS", "Post_Fetch_Verification.md"))
man = [dict(path=str(p.relative_to(out)), bytes=p.stat().st_size, sha256=sha(p)) for p in files]
write("Manifest.csv", man)
(out / "SHA256SUMS").write_text("".join(f'{r["sha256"]}  {r["path"]}\n' for r in man))
from collections import Counter
print(Counter((r["origin"], r["status"]) for r in rows)); print(len(reuse), "reused files;", len(man), "delivery files")
