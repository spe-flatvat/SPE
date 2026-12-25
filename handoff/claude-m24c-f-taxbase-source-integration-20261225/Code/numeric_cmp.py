"""Numeric comparison of two run directories (same file set): max absolute difference per file over numeric non-boolean columns; text/bool columns must match.
Usage: numeric_cmp.py RUN_A RUN_B [skip_file:column ...]"""
import os, sys
import pandas as pd, numpy as np
a, b = sys.argv[1:3]; skip = set(sys.argv[3:])
worst, bad = [], []
for f in sorted(x for x in os.listdir(b) if x.endswith(".csv")):
    if not os.path.exists(f"{a}/{f}"): continue
    x = pd.read_csv(f"{a}/{f}", low_memory=False); y = pd.read_csv(f"{b}/{f}", low_memory=False)
    if x.shape != y.shape or list(x.columns) != list(y.columns): bad.append((f, "structure")); continue
    m, mc = 0.0, ""
    for c in x.columns:
        if f"{f}:{c}" in skip: continue
        nx = pd.api.types.is_numeric_dtype(x[c]) and not pd.api.types.is_bool_dtype(x[c]); ny = pd.api.types.is_numeric_dtype(y[c]) and not pd.api.types.is_bool_dtype(y[c])
        if nx and ny:
            d = (x[c] - y[c]).abs().to_numpy(dtype=float); v = float(np.nanmax(d)) if len(d) and not np.all(np.isnan(d)) else 0.0
            if v > m: m, mc = v, c
        elif not x[c].astype(str).equals(y[c].astype(str)): bad.append((f, c))
    worst.append((m, f, mc))
worst.sort(reverse=True)
print("files compared", len(worst), "structure/text mismatches", bad)
for m, f, c in worst[:6]: print(f"{m:.3e} {f} {c}")
