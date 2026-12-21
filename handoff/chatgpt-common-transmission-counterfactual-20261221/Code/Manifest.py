"""Make byte-exact checksums for a completed delivery directory."""
from hashlib import sha256
from pathlib import Path
import csv
import sys

root = Path(sys.argv[1])
manifest = root / "Manifest.csv"
checksums = root / "SHA256SUMS"
files = [path for path in sorted(root.rglob("*")) if path.is_file() and path not in (manifest, checksums)]
with manifest.open("w",newline="") as stream:
    writer = csv.writer(stream,lineterminator="\n")
    writer.writerow(["path","bytes","sha256"])
    for path in files:
        data = path.read_bytes()
        writer.writerow([path.relative_to(root).as_posix(),len(data),sha256(data).hexdigest()])
with checksums.open("w") as stream:
    for path in sorted([*files,manifest]):
        stream.write(f"{sha256(path.read_bytes()).hexdigest()}  {path.relative_to(root).as_posix()}\n")
