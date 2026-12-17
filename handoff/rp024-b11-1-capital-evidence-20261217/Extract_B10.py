"""Reduce fixed B10-5 Annual OFF CSVs to the columns used in B11-1."""
import csv
from pathlib import Path
import sys

fields = ("condition", "path", "risk_case", "policy", "year", "real_gdp_trn")
source, destination = map(Path, sys.argv[1:3])
destination.mkdir(parents=True, exist_ok=True)
for path in sorted(source.glob("Annual_*_OFF.csv")):
    with path.open(encoding="utf-8", newline="") as f:
        rows = [{name: row[name] for name in fields} for row in csv.DictReader(f)]
    assert len(rows) == 360
    with (destination / path.name).open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
