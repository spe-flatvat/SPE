"""Largest absolute residual of the last (accepted) iteration row of each year.  usage: terminal_residual.py OUT.csv label=rawdir ..."""
import json, sys
from pathlib import Path
import pandas as pd

rows = []
for spec in sys.argv[2:]:
    label, path = spec.split("=", 1)
    t = pd.read_csv(Path(path) / "Iterations.csv", low_memory=False)
    last = t.groupby("year", sort=True).tail(1)
    vec = last.residual_vector.map(lambda s: max(map(abs, json.loads(s))) if isinstance(s, str) and s.startswith("[") else float("nan"))
    rows.append(dict(run=label, years=len(last), max_abs_residual_vector=vec.max(),
                     max_abs_gdp_residual=last.gdp_residual.abs().max(), max_abs_consumption_residual=last.consumption_residual.abs().max(),
                     max_iteration=t.iteration.max()))
pd.DataFrame(rows).to_csv(sys.argv[1], index=False)
