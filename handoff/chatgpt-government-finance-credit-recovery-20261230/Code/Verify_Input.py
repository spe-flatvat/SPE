"""Independently verify retrieved Claude and Work originals against fixed ledgers."""
import csv
import hashlib
from pathlib import Path
import sys

claude, work = map(Path, sys.argv[1:])
sources = (
    (claude, "MANIFEST.csv", "f5384cb069b51712d6b2437bf8cdc3a8a488da8a", False),
    (claude, "Raw_Custody_Ledger.csv", "d0b8543f9dbf0cc3cb7178a9f8f59aeb3f3a5ffb", True),
    (work, "SHA256_Sizes.csv", "3ced21b989e3b4c4ef9696d0be7726ad540730d2", False),
)
writer = csv.writer(sys.stdout)
writer.writerow(("commit", "ledger", "path", "bytes", "sha256", "match"))
for root, ledger, commit, raw in sources:
    with (root / ledger).open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    for row in rows:
        path = root / row["path"]
        expected = int(row["bytes"]), row["sha256"]
        with path.open("rb") as stream:
            actual = path.stat().st_size, hashlib.file_digest(stream, "sha256").hexdigest()
        writer.writerow((commit, ledger, row["path"], *actual, actual == expected))
        if actual != expected:
            raise ValueError((path, actual, expected))
