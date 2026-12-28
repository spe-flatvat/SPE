"""Check accepted terminal residuals and the annual iteration ceiling."""
import json
import sys
from pathlib import Path

import pandas as pd

delivery = Path(sys.argv[1])
rows = []
for path in sorted((delivery / "Raw").glob("FINAL*/Iterations.csv")):
    data = pd.read_csv(path, low_memory=False)
    wedge = data.phase.notna() & data.phase.ne("") if "phase" in data else pd.Series(False, index=data.index)
    ordinary = data[~wedge]
    last = ordinary.groupby("year").tail(1)
    residuals = last.residual_vector.map(lambda vector: max(map(abs, json.loads(vector))))
    iterations = ordinary.groupby("year").iteration.max()
    evaluations = iterations.add(data[wedge].groupby("year").size(), fill_value=0)
    rows.append(dict(case=path.parent.name, years=len(last), last_year=last.year.max(),
                     terminal_residual=residuals.max(), C13Y=evaluations.max(),
                     old_C13=data.iteration.max()))
summary = pd.DataFrame(rows)
summary.to_csv(delivery / "Terminal_Residuals.csv", index=False)
if len(summary) == 0 or not ((summary.last_year == 2055) &
                            (summary.terminal_residual <= 1e-8) & (summary.C13Y <= 1800)).all():
    sys.exit("Terminal residual or C13Y gate failed")
for filename in ("Checks_Fixed.csv", "Checks_Switch_Rules.csv", "Self_Checks.csv"):
    table = pd.read_csv(delivery / filename)
    count = "failed" if filename == "Self_Checks.csv" else "failures"
    if filename == "Checks_Fixed.csv":
        table = table[table.check != "C13"]
    bad = table[table[count] > 0]
    if not bad.empty:
        print(bad.to_string(index=False))
        sys.exit(f"Failed {filename}")
