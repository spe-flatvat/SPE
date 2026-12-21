import csv
import hashlib
import sys
from pathlib import Path

root = Path(sys.argv[1])
books = {"Manifest.csv", "SHA256SUMS.txt"}
files = sorted(p for p in root.rglob("*") if p.is_file() and p.name not in books)

def entry(p):
    return p.relative_to(root).as_posix(), p.stat().st_size, hashlib.sha256(p.read_bytes()).hexdigest()

with (root/"Manifest.csv").open("w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f, lineterminator="\n")
    writer.writerow(["path","bytes","sha256"])
    writer.writerows(map(entry,files))

with (root/"SHA256SUMS.txt").open("w", encoding="utf-8") as f:
    for path, _, digest in map(entry,sorted([*files,root/"Manifest.csv"])):
        f.write(f"{digest}  {path}\n")
