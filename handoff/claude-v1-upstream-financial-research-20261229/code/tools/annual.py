"""Max absolute difference of the annual files (float columns, aligned by non-float keys). usage: annual.py REF NEW [LASTYEAR]"""
import sys, os, numpy as np, pandas as pd
ref, new = sys.argv[1:3]; last = int(sys.argv[3]) if len(sys.argv) > 3 else None
worst = []
for name in sorted(f for f in os.listdir(ref) if f.endswith(".csv") and ("Annual" in f or "Fiscal" in f or f == "Balance_Sheets.csv")):
    a, b = [pd.read_csv(os.path.join(d, name), keep_default_na=False, na_values=[""], low_memory=False) for d in (ref, new)]
    if last and "year" in a.columns:
        a, b = a[a.year <= last].reset_index(drop=True), b[b.year <= last].reset_index(drop=True)
    if a.shape != b.shape:
        worst.append((float("inf"), name, f"{a.shape} {b.shape}")); continue
    fl = [c for c in a.columns if a[c].dtype.kind == "f" and b[c].dtype.kind in "fiu"]
    d = (a[fl] - b[fl]).abs()
    m = d.max().max() if fl else 0.0
    worst.append((0.0 if pd.isna(m) else float(m), name, d.max().idxmax() if fl and not pd.isna(m) else ""))
worst.sort(reverse=True)
print(len(worst), "files; top", [(n, c, float(f"{m:.3g}")) for m, n, c in worst[:4]])
