"""Verify extracted fixed delivery sources against their manifests."""
import csv
import hashlib
from pathlib import Path
import sys

for root in map(Path, sys.argv[1:]):
    with (root / "Manifest.csv").open(newline="") as manifest:
        rows = list(csv.DictReader(manifest))
    for row in rows:
        raw = (root / row["path"]).read_bytes()
        assert (len(raw), hashlib.sha256(raw).hexdigest()) == (
            int(row["bytes"]), row["sha256"]), (root, row["path"])
    print(root.name, len(rows))
