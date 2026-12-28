"""Summarize accepted residuals and compare the OFF execution with fixed references."""
import hashlib
import json
import sys
from pathlib import Path

import pandas as pd

base, claude, execution, output = map(Path, sys.argv[1:])
checks = []
sets = (("B0", [base / p.name[4:] for p in claude.glob("ABC_*")]),
        ("Claude", [*claude.glob("ABC_*"), *claude.glob("IRR4_*")]),
        ("Public", list(execution.iterdir())))
for source, paths in sets:
    for directory in sorted(paths):
        t = pd.read_csv(directory / "Iterations.csv", low_memory=False)
        phases = t.phase.notna() & t.phase.ne("") if "phase" in t else pd.Series(False, index=t.index)
        ordinary = t[~phases]
        last = ordinary.groupby("year").tail(1)
        residual = last.residual_vector.map(lambda value: max(map(abs, json.loads(value))))
        primary_count = ordinary.groupby("year").iteration.max()
        wedge_count = t[phases].groupby("year").size().reindex(primary_count.index, fill_value=0)
        checks.append(dict(source=source, case=directory.name, years=len(last),
                           min_year=last.year.min(), max_year=last.year.max(),
                           max_residual=residual.max(), C13_old=t.iteration.max(),
                           C13Y=(primary_count + wedge_count).max(),
                           max_gdp_residual=last.gdp_residual.abs().max(),
                           max_consumption_residual=last.consumption_residual.abs().max(),
                           max_expenditure_residual=last.expenditure_residual.abs().max(),
                           max_price_identity_residual=last.price_identity_residual.abs().max()))
pd.DataFrame(checks).to_csv(output / "Residual_And_Iteration.csv", index=False)

case = "GM_CP_P_SQ"
rows = []
for reference, root in (("B0_fixed", base), ("Claude_OFF", claude)):
    x, y = execution / case, root / case
    paths = sorted(set(p.name for p in x.glob("*.csv")) | set(p.name for p in y.glob("*.csv")))
    for name in paths:
        a, b = x / name, y / name
        local = a.read_bytes() if a.exists() else None
        fixed = b.read_bytes() if b.exists() else None
        rows.append(dict(reference=reference, file=name, identical=local == fixed,
                         local_bytes=len(local) if local is not None else None,
                         reference_bytes=len(fixed) if fixed is not None else None,
                         local_sha256=hashlib.sha256(local).hexdigest() if local is not None else None,
                         reference_sha256=hashlib.sha256(fixed).hexdigest() if fixed is not None else None))
pd.DataFrame(rows).to_csv(output / "OFF_Byte_Comparison.csv", index=False)
