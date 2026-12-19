#!/usr/bin/env python3
"""Read and verify the integrated fixed ledger from an already fetched Git repository."""
import argparse
import csv
import hashlib
from pathlib import Path
import subprocess

LEDGER = Path(__file__).resolve().parents[1] / "Fixed_Dependencies.csv"


def retrieve(repo, output):
    with LEDGER.open(newline="") as f:
        records = list(csv.DictReader(f))
    seen = set()
    for row in records:
        pin, path = row["source_commit"], row["source_path"]
        relative = Path(path)
        if relative.is_absolute() or ".." in relative.parts or (pin, path) in seen:
            raise ValueError(f"Invalid or duplicate source: {pin}:{path}")
        seen.add((pin, path))
        data = subprocess.check_output(["git", "-C", str(repo), "cat-file", "blob", f"{pin}:{path}"])
        if len(data) != int(row["bytes"]) or hashlib.sha256(data).hexdigest() != row["sha256"]:
            raise ValueError(f"Fixed source mismatch: {pin}:{path}")
        if output:
            dest = output / pin / relative
            dest.parent.mkdir(parents=True, exist_ok=True)
            with dest.open("xb") as f:
                f.write(data)
    print(f"Verified {len(seen)} fixed sources")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("repo", type=Path)
    p.add_argument("--materialize", type=Path)
    a = p.parse_args()
    if a.materialize:
        a.materialize.mkdir()
    retrieve(a.repo, a.materialize)
