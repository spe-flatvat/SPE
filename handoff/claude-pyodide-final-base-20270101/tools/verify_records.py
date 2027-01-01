#!/usr/bin/env python3
"""Recheck device verification records against the formal annual table and the desktop test records.

usage: python3 -I -B verify_records.py <repo clone> <device record dir> <out.json>
Formal table and desktop records are read from fixed commits of the repository."""
import csv, hashlib, io, json, subprocess, sys
from pathlib import Path

repo, folder, out = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
FORMAL = ("fe09cb5fd21de88af6df832cdb941cc21f6db590", "handoff/chatgpt-v7-main-install-finalization-20261231/data/Annual.csv",
          "7d3bc5bff3bd6edc74aa12114478916d0744463013719642616baa10ce6108ec")
DESKTOP = ("9f7cec8904c3b04e1a9ff7c8784f64caec5f4c05", "handoff/claude-pyodide-final-completion-20270101/evidence/records/")
RELEASE = "bb0f5c0b34001fe366e6f5d3b82283d00ba4b37ca9402b36ca164c59e56c6001"


def blob(commit, path):
    return subprocess.run(["git", "-C", repo, "cat-file", "blob", f"{commit}:{path}"], check=True, capture_output=True).stdout


raw = blob(*FORMAL[:2])
assert hashlib.sha256(raw).hexdigest() == FORMAL[2], "formal table differs"
formal = list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))
result = {}
for case, policy, growth in (("ZERO_SQ", "SQ", 0.0), ("M05_F", "F", -0.005), ("ZERO_N3", "N3", 0.0)):
    data = (folder / f"SPE_{case}_verification.json").read_bytes()
    r, d = json.loads(data), json.loads(blob(DESKTOP[0], DESKTOP[1] + case + ".json"))
    ref = {int(x["year"]): (float(x["real_gdp"]), float(x["household_income_real"]))
           for x in formal if x["policy"] == policy and abs(float(x["growth"]) - growth) < 1e-12}
    rows = {y: (a, b) for y, a, b in r["rows"]}
    assert r["case"] == case and sorted(rows) == sorted(ref) == list(range(2026, 2056))
    gaps = [max(abs(rows[y][i] - ref[y][i]) for y in ref) for i in (0, 1)]
    checks = {
        "release_id": r["release"] == RELEASE,
        "reported_gdp_gap_recomputed": abs(gaps[0] - r["max_gap_gdp"]) < 1e-12,
        "reported_income_gap_recomputed": abs(gaps[1] - r["max_gap_income"]) < 1e-12,
        "csv_counts_add_up": r["csv_identical"] + len(r["csv_differ"]) == r["csv_total"] and not r["csv_missing"],
        "annual_60_values_bit_identical_to_desktop": r["rows"] == d["rows"],
        "csv_match_and_differ_list_equal_desktop": (r["csv_identical"], r["csv_differ"]) == (d["csv_identical"], d["csv_differ"]),
    }
    result[case] = {"record_bytes": len(data), "record_sha256": hashlib.sha256(data).hexdigest(), "checks": checks,
                    "max_gap_gdp": gaps[0], "max_gap_income": gaps[1], "csv": f"{r['csv_identical']}/{r['csv_total']}",
                    "gdp_2055": rows[2055][0], "income_2055": rows[2055][1], "device_seconds": r["seconds"],
                    "desktop_seconds": d["seconds"], "finished_at": r["finished_at"], "user_agent": r["user_agent"]}
    print(case, "all pass" if all(checks.values()) else [k for k, v in checks.items() if not v],
          "gap %.3g/%.3g csv %s sec %d/%d" % (gaps[0], gaps[1], result[case]["csv"], r["seconds"], d["seconds"]))
out.write_text(json.dumps(result, indent=1) + "\n")
