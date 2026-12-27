"""Compare before/after endpoint switching under the same M24aq job inputs."""
import csv
import hashlib
import json
import sys
from pathlib import Path

import pandas as pd

runs, evidence = map(Path, sys.argv[1:3])
jobs = (evidence / "Solver_Jobs.txt").read_text().splitlines()
cases = sorted({line.split()[0].rsplit("_", 1)[0] for line in jobs})
w = csv.writer(sys.stdout)
w.writerow(["case", "before_last_year", "after_last_year", "before_C13", "after_C13",
            "before_C13Y", "after_C13Y", "before_residual", "after_residual", "hash_matches",
            "hash_differences", "largest_core_delta", "column", "year", "missing_core_fields", "after_source"])
columns = {
    "Volume_Measure_Annual": ["real_gdp_constant_price", "gdp_nominal", "market_volume_constant_price"],
    "Kernel_ON_Annual": ["I_firm", "HH_disposable", "gg_debt"],
    "Credit_Annual": ["executed_nfc", "loans_nfc_close", "arrears_nfc_close"],
}

for case in cases:
    tags = [case + "_" + state for state in ("BEFORE", "AFTER")]
    if case == "GM_CP_PS4_F" and not (evidence / "cases" / (tags[1] + ".json")).exists():
        additional = (evidence / "Additional_Jobs.txt").read_text().splitlines()
        solver_after = next(line.split()[1:] for line in jobs if line.split()[0] == tags[1])
        same = next(line.split()[1:] for line in additional if line.split()[0] == case)
        if set(solver_after) != set(same):
            raise ValueError("The M24ar after-reuse job differs from the paired job")
        tags[1] = case
    results = []
    for tag in tags:
        p = evidence / "cases" / (tag + ".json")
        results.append(json.loads(p.read_text()) if p.exists() else {})
    largest = (-1., "", "")
    missing = []
    different = 0
    matches = 0
    before, after = [runs / ("X_" + tag) for tag in tags]
    a, b = ({p.name: hashlib.sha256(p.read_bytes()).digest() for p in directory.glob("*.csv")}
            for directory in (before, after))
    for name in a.keys() | b.keys():
        if a.get(name) == b.get(name):
            matches += 1
        else:
            different += 1
    for table, keys in columns.items():
        paths = [directory / (table + ".csv") for directory in (before, after)]
        if not all(p.exists() for p in paths):
            missing.extend(keys)
            continue
        old, new = [pd.read_csv(p).set_index("year").reindex(range(2027, 2056)) for p in paths]
        for key in keys:
            if key not in old or key not in new:
                missing.append(key)
                continue
            delta = (old[key] - new[key]).abs()
            if delta.isna().any():
                missing.append(key)
            if delta.notna().any() and delta.max() > largest[0]:
                largest = (float(delta.max()), key, int(delta.idxmax()))

    def maximum(result, label):
        return result.get("checks", {}).get(label, {}).get("maximum", "")

    w.writerow([case, *(r.get("last_year", "") for r in results),
                *(maximum(r, c) for c in ("C13", "C13Y", "Accepted annual original residual vector") for r in results),
                matches, different, *(largest if largest[0] >= 0 else ("", "", "")), "|".join(missing), tags[1]])
