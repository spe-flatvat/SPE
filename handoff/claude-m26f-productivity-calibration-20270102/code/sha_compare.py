"""sha_compare.py <runs dir> <Raw_Index.csv> <new run>=<original run> ...: compare by recorded SHA-256."""
import csv, hashlib, sys
from pathlib import Path

runs, index = Path(sys.argv[1]), sys.argv[2]
table = {}
for r in csv.DictReader(open(index, encoding="utf-8")):
    table.setdefault(r["run"], {})[r["file"]] = r["sha256"]
for pair in sys.argv[3:]:
    new, old = pair.split("=")
    folder = runs / ("X_" + new)
    have = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in folder.iterdir() if p.is_file()}
    ref = table[old]
    same = [f for f in ref if have.get(f) == ref[f]]
    diff = [f for f in ref if f in have and have[f] != ref[f]]
    print(f"{new} vs {old}: identical {len(same)}/{len(ref)}; differ {len(diff)} {diff[:12]}; "
          f"missing {[f for f in ref if f not in have][:6]}; extra {[f for f in have if f not in ref][:6]}")
