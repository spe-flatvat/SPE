"""Shared helpers for the independent B10-5 check. B11 independent check helpers; does not import any delivered Run.py/Analyze.py/Integrate.py."""
import csv, json, os, sys
import numpy as np, pandas as pd

TOL_ABS, TOL_REL = 1e-6, 1e-9   # declared before any run
PATHS = ("A_NEGATIVE_M05", "C_NEGATIVE_M05", "C_BASE_1PCT")
RISKS = ("BACKGROUND", "TAIWAN", "NANKAI", "COMPOUND")
POL = ("SQ", "F", "N3")
MODE2 = ("B113_uniform", "B113_reallocation")
MODES = ("B9", "OFF", "ON")
RESULTS = []

def rec(i, name, status, maxdiff=None, detail=""):
    RESULTS.append(dict(id=i, name=name, status=status, max_abs_diff=maxdiff, detail=detail))
    print(f"{i:8s} {status:6s} {'' if maxdiff is None else f'{maxdiff:.3g}':>10s}  {name}  {detail}")

def close(a, b, atol=TOL_ABS, rtol=TOL_REL):
    a = np.asarray(a, float); b = np.asarray(b, float)
    if a.ndim == 0: a = np.full(b.shape, float(a))
    if b.ndim == 0: b = np.full(a.shape, float(b))
    m = ~(np.isnan(a) | np.isnan(b))
    if m.sum() == 0: return True, 0.0, 0
    d = np.abs(a[m] - b[m]); tol = atol + rtol * np.abs(b[m])
    return bool((d <= tol).all()), float(d.max()), int(m.sum())

def chk(i, name, a, b, atol=TOL_ABS, rtol=TOL_REL, note=""):
    ok, mx, n = close(a, b, atol, rtol)
    rec(i, name, "PASS" if ok else "FAIL", mx, f"n={n} {note}".strip())
    return ok

def load(T):
    A = {}
    for p in PATHS:
        for m in MODES:
            A[(p, m)] = pd.read_csv(f"{T}/Annual_{p}_{m}.csv")
    return A

def save(out, name="Checks"):
    pd.DataFrame(RESULTS).to_csv(f"{out}/{name}.csv", index=False)
    s = pd.DataFrame(RESULTS).status.value_counts().to_dict()
    json.dump(s, open(f"{out}/{name}_summary.json", "w"))
    print("SUMMARY", s)
