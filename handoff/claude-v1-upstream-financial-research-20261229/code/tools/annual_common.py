"""Like annual.py, on the columns common to both sides; extra columns must be empty/zero up to LASTYEAR. usage: annual_common.py REF NEW LASTYEAR"""
import sys, os, pandas as pd
ref, new, last = sys.argv[1], sys.argv[2], int(sys.argv[3])
worst, extra_nonzero, rows_bad, n = 0.0, [], [], 0
for name in sorted(f for f in os.listdir(ref) if f.endswith(".csv") and ("Annual" in f or "Fiscal" in f or f == "Balance_Sheets.csv")):
    a, b = [pd.read_csv(os.path.join(d, name), keep_default_na=False, na_values=[""], low_memory=False) for d in (ref, new)]
    if "year" in a.columns:
        a, b = a[a.year <= last].reset_index(drop=True), b[b.year <= last].reset_index(drop=True)
    n += 1
    if len(a) != len(b):
        rows_bad.append((name, len(a), len(b))); continue
    for c in set(b.columns) - set(a.columns):
        v = pd.to_numeric(b[c], errors="coerce").fillna(0)
        if v.abs().max() > 1e-8: extra_nonzero.append((name, c, float(v.abs().max())))
    for c in a.columns.intersection(b.columns):
        if a[c].dtype.kind == "f" and b[c].dtype.kind in "fiu":
            m = (a[c] - b[c]).abs().max()
            if pd.notna(m): worst = max(worst, float(m))
print(n, "files; max abs diff on common columns", worst, "; extra nonzero columns", extra_nonzero[:5], "; row count differences", rows_bad)
