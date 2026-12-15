"""Fixed-runner reproduction comparison: re-run outputs (rebuild dir) vs the delivered B9 originals.
Per file: byte identity, and if not identical, cell-level numeric comparison (max abs diff, differing-cell count)."""
import csv, hashlib, sys, json
from pathlib import Path
import pandas as pd, numpy as np
ORIG, NEW, OUT = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
rows = []
for f in sorted(NEW.iterdir()):
    if not f.is_file(): continue
    o = ORIG / f.name
    if not o.exists():
        rows.append(dict(file=f.name, status="not in original", identical_bytes="", cells=0, differing_cells=0, max_abs_diff="")); continue
    bn, bo = f.read_bytes(), o.read_bytes()
    ident = bn == bo
    cells = diffs = 0; mx = 0.0
    if not ident and f.suffix == ".csv":
        a, b = pd.read_csv(o), pd.read_csv(f)
        if a.shape == b.shape and list(a.columns) == list(b.columns):
            for c in a.columns:
                if a[c].dtype.kind in "fi" and b[c].dtype.kind in "fi":
                    d = np.abs(a[c].values - b[c].values); nanm = a[c].isna().values != b[c].isna().values
                    d = np.where(np.isnan(d), 0, d); cells += len(d); diffs += int((d > 0).sum() + nanm.sum()); mx = max(mx, float(d.max()) if len(d) else 0)
                else:
                    cells += len(a); diffs += int((a[c].astype(str) != b[c].astype(str)).sum())
        else:
            diffs = -1
    elif ident and f.suffix == ".csv":
        a = pd.read_csv(o); cells = a.size
    rows.append(dict(file=f.name, status="IDENTICAL" if ident else "DIFFERENT", identical_bytes=ident, bytes_new=len(bn), bytes_orig=len(bo),
                     sha256_new=hashlib.sha256(bn).hexdigest(), sha256_orig=hashlib.sha256(bo).hexdigest(), cells=cells, differing_cells=diffs, max_abs_diff=mx))
pd.DataFrame(rows).to_csv(OUT / "Rerun_Comparison.csv", index=False)
print(pd.DataFrame(rows)[["file", "status", "differing_cells", "max_abs_diff"]].to_string())
