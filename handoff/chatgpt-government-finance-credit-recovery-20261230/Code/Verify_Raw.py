"""Check a runtime original against the indexed byte count and SHA-256."""
import csv
import hashlib
from pathlib import Path
import sys

runtime, manifest = map(Path, sys.argv[1:])
with manifest.open(newline="") as stream:
    entries = list(csv.DictReader(stream))
for row in entries:
    path = runtime / row["path"]
    with path.open("rb") as content:
        size, sha256 = path.stat().st_size, hashlib.file_digest(content, "sha256").hexdigest()
    if (size, sha256) != (int(row["bytes"]), row["sha256"]):
        raise ValueError(("Raw original mismatch", path))
print(f"{len(entries)} live raw originals verified")
