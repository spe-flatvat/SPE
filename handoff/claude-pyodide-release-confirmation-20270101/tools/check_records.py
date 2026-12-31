#!/usr/bin/env python3
"""Judge the verification records saved by the page on a real device.

usage: python3 -I -B check_records.py <record.json>...   (expected.json must sit next to this script)
A record with the published release id and a completed run shows that the pinned runtime files and both pinned
wheels were used: the page rejects any runtime file whose size or SHA-256 differs."""
import json
import sys
from pathlib import Path

expected = json.loads((Path(__file__).resolve().parent / "expected.json").read_text())
seen, failed = set(), False
for name in sys.argv[1:]:
    r = json.loads(Path(name).read_text())
    case = r.get("case")
    e = expected["cases"].get(case)
    if e is None:
        print(name, "NG: unexpected case", case)
        failed = True
        continue
    rows = {row[0]: row[1:] for row in r["rows"]}
    problems = []
    if r["release"] != expected["release"]:
        problems.append("release id differs: " + r["release"])
    if r["engine"] != expected["engine"]:
        problems.append("engine differs")
    if r["csv_missing"] or r["csv_total"] != e["csv_total"]:
        problems.append("internal CSV missing")
    if sorted(rows) != list(range(2026, 2056)):
        problems.append("years incomplete")
    gap = None
    if not problems:
        gap = max(abs(rows[y][i] - v) for y, *vs in e["rows"] for i, v in enumerate(vs))
        if gap > 1e-9:
            problems.append(f"annual values differ from the desktop test run by {gap:.3g}")
        if r["csv_identical"] != e["csv_identical"]:
            problems.append(f"internal CSV match {r['csv_identical']}, desktop test run had {e['csv_identical']}")
    failed |= bool(problems)
    seen.add(case)
    print(name, case, "NG: " + "; ".join(problems) if problems else "OK", "| formal gap GDP %.3g income %.3g | CSV %d/%d | %ss | %s" % (
        r["max_gap_gdp"], r["max_gap_income"], r["csv_identical"], r["csv_total"], r["seconds"], r["user_agent"][:80]))
missing = sorted(set(expected["cases"]) - seen)
if missing:
    print("not yet submitted:", ", ".join(missing))
sys.exit(1 if failed or missing else 0)
