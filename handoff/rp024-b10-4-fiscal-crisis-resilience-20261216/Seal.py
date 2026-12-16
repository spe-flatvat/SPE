"""Create byte manifests for the handoff's individual files."""
import csv
import hashlib
from pathlib import Path

folder = Path(__file__).resolve().parent
records = []
for path in sorted(folder.iterdir()):
    if path.is_file() and path.name not in ("Manifest.csv","SHA256SUMS.txt"):
        data = path.read_bytes()
        records.append((path.name,len(data),hashlib.sha256(data).hexdigest()))
with (folder/"Manifest.csv").open("w",newline="") as manifest:
    writer = csv.writer(manifest,lineterminator="\n")
    writer.writerow(("path","bytes","sha256"))
    writer.writerows(records)
manifest_hash = hashlib.sha256((folder/"Manifest.csv").read_bytes()).hexdigest()
lines = [f"{digest}  {name}\n" for name,_,digest in records]
(folder/"SHA256SUMS.txt").write_text("".join(lines)+f"{manifest_hash}  Manifest.csv\n")
