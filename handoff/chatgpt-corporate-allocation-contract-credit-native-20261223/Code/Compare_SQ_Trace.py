"""Extract comparable SQ residuals and one-sided finite-difference diagnostics."""
import csv
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

trace, fixed, out = map(Path, sys.argv[1:])
records = [json.loads(line) for line in trace.read_text().splitlines()]
labels = records[0]["labels"]
iteration = [item for item in records if item["kind"] == "iteration"][-1]
old = pd.concat([pd.read_csv(p) for p in sorted(fixed.glob("SQ_DIAG_2042_Iterations_*.csv"))])
old = old.iloc[-1]
new = dict(zip(labels, iteration["residual"]))
with (out / "SQ_2042_Residuals.csv").open("w", newline="") as f:
    writer = csv.writer(f)
    writer.writerow(["equation", "fixed_OFF", "candidate_A", "fixed_iteration", "candidate_iteration"])
    writer.writerows((label, old["r." + label], new[label], old.iteration, iteration["iteration"])
                     for label in labels)

fields = ["h", "rank", "smallest", "left_null_residual_norm", "phase", "case"]
ref = pd.read_csv(fixed / "Jacobian_Summary.csv")
rows = ref.loc[ref["case"].eq("SQ_DIAG") & ref.year.eq(2042), fields].to_dict("records")
for item in records:
    if item["kind"] != "jacobian":
        continue
    jac = (np.asarray(item["left"]) + np.asarray(item["right"])) / 2
    u, s, _ = np.linalg.svd(jac)
    rank = item["rank"]
    rows.append(dict(h=item["h"], rank=rank, smallest=s[-1], phase=item["phase"], case="ASQ_TRACE",
                     left_null_residual_norm=np.linalg.norm(u[:, rank:].T @ item["center"])))
pd.DataFrame(rows, columns=fields).to_csv(out / "SQ_2042_Jacobian.csv", index=False)
pd.DataFrame([iteration["active"]]).to_csv(out / "SQ_2042_Active.csv", index=False)
