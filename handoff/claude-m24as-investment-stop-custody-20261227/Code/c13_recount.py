"""M24as: recount C13 and C13Y from the raw Iterations.csv of every completed run.
usage: python -I -B c13_recount.py <dir with <tag>/Iterations.csv> <out csv>
C13  = per year, largest value of the "iteration" column; run maximum (definition unchanged since M24ap/aq/ar).
C13Y = per year, largest plain-loop "iteration" + number of wedge-search rows of that year; run maximum (M24ar diagnostic).
The wedge-search rows (column "phase" filled) are numbered len(history)+1 in AgentYear.py, and history spans all years,
so their "iteration" value is a row number counted from 2027, not a count for one year."""
import sys
from pathlib import Path
import pandas as pd

raw, out = Path(sys.argv[1]), Path(sys.argv[2])
rows = []
for d in sorted(p for p in raw.iterdir() if p.is_dir()):
    it = pd.read_csv(d / "Iterations.csv")
    w = it.phase.notna() if "phase" in it else pd.Series(False, index=it.index)
    column = it.groupby("year").iteration.max()
    per_year = it[~w].groupby("year").iteration.max().add(it[w].groupby("year").size(), fill_value=0)
    # the claim about the numbering: every wedge row's value equals its own position in the file
    numbered = bool((it.iteration[w].to_numpy() == (it.index[w].to_numpy() + 1)).all()) if w.any() else None
    cond = d.name.split("_")[2]
    rows.append(dict(run=d.name, main_line_24=cond == "P", c13_max=int(column.max()), c13_year=int(column.idxmax()),
                     c13_result="PASS" if column.max() <= 1800 else "FAIL", c13y_max=int(per_year.max()),
                     c13y_year=int(per_year.idxmax()), c13y_result="PASS" if per_year.max() <= 1800 else "FAIL",
                     wedge_rows=int(w.sum()), wedge_rows_numbered_across_years=numbered))
t = pd.DataFrame(rows)
t.to_csv(out, index=False)
print("runs", len(t), "C13 FAIL", int((t.c13_result == "FAIL").sum()), "C13Y FAIL", int((t.c13y_result == "FAIL").sum()))
m = t[t.main_line_24]
print("main", len(m), "C13 FAIL", list(m.run[m.c13_result == "FAIL"]), "max C13Y", int(m.c13y_max.max()))
print("C13 FAIL", list(t.run[t.c13_result == "FAIL"]))
print("C13Y FAIL", [(r.run, r.c13y_max) for r in t.itertuples() if r.c13y_result == "FAIL"])
print("numbering claim", t.wedge_rows_numbered_across_years.value_counts(dropna=False).to_dict())
