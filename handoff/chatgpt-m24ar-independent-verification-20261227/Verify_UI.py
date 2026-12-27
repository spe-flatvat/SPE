"""Compare all embedded years, metadata, and table definitions to fixed CSVs."""
import itertools
import json
import math
import re
import sys
from pathlib import Path

import pandas as pd

fixed = Path(sys.argv[1])
html = fixed / "UI/Comparison_M24ar.html"
data = json.loads(re.search(r"const D=(.*?);\n", html.read_text()).group(1))
annual = pd.read_csv(fixed / "Data/Public_Candidate_Annual.csv").set_index(["run", "year"])
summary = pd.read_csv(fixed / "Data/Public_Candidate_Comparison.csv").set_index(["run", "metric"])
main = pd.read_csv(fixed / "Data/Mainline_24.csv")
counts = dict(values=0, maximum_absolute_difference=0, missing_reference=0,
              missing_ui=0, outside_rounding=0, metric_definition_mismatch=0,
              maximum_cumulative_difference=0, cumulative_outside_rounding=0,
              maximum_end_year_difference=0, end_year_outside_rounding=0)
for tag, run in data["runs"].items():
    for metric in data["metrics"]:
        name = metric["metric"]
        values = run["values"][name]
        for year, value in zip(data["years"], values, strict=True):
            target = float(annual.loc[(tag, year), name])
            if pd.isna(target):
                counts["missing_reference"] += value is not None
                continue
            if value is None:
                counts["missing_ui"] += 1
                continue
            delta = abs(value - target)
            counts["values"] += 1
            counts["maximum_absolute_difference"] = max(counts["maximum_absolute_difference"], delta)
            counts["outside_rounding"] += delta > 5.0000001e-5
        record = summary.loc[tag, name]
        counts["metric_definition_mismatch"] += any(metric[k] != record[k] for k in ("label", "unit", "kind"))
        if metric["kind"] == "flow":
            actual = math.fsum(v for v in values[1:] if v is not None)
            delta = abs(actual - float(record.sum_2027_2055))
            counts["maximum_cumulative_difference"] = max(counts["maximum_cumulative_difference"], delta)
            counts["cumulative_outside_rounding"] += delta > 29 * 5.0000001e-5
        if values[-1] is not None:
            delta = abs(values[-1] - float(record.value_2055))
            counts["maximum_end_year_difference"] = max(counts["maximum_end_year_difference"], delta)
            counts["end_year_outside_rounding"] += delta > 5.0000001e-5
profile = json.loads((fixed / "Config/Public_Candidate_Profile.json").read_text())
jobs = {parts[0]: dict(item.split("=", 1) for item in parts[2:])
        for parts in (line.split() for line in (fixed / "Config/Jobs.txt").read_text().splitlines())}
differences = {}
for growth, scenario, policy in itertools.product(profile["growth"], profile["scenario"], profile["policy"]):
    tag = f"{growth}_{scenario}_P_{policy}"
    condition = profile["common"] | profile["policy"][policy] | profile["growth"][growth] | profile["scenario"][scenario]
    diff = sorted(k for k in jobs[tag].keys() | condition.keys() if jobs[tag].get(k) != condition.get(k))
    if diff:
        differences[tag] = {key: [jobs[tag].get(key), condition.get(key)] for key in diff}
print(json.dumps({"embedded_data": counts, "mainline_cases_present": int(main.run.isin(data["runs"]).sum()),
                  "profile_job_differences": differences,
                  "PS4_N3_present": "GM_PZ_PS4_N3" in data["runs"]}, ensure_ascii=False))
