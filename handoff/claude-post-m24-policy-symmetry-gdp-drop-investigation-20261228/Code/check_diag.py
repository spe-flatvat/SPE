"""Run the fixed M24at case checks (checks_ar.py one, tolerances unchanged) on the control and diagnostic runs.
usage: check_diag.py M24AT_DELIVERY RUNS_DIR WORK_DIR OUT_DIR"""
import json, os, subprocess, sys
from pathlib import Path
import pandas as pd

at, runs, work, out = map(Path, sys.argv[1:])
rows = []
for run in sorted(p for p in runs.iterdir() if p.is_dir() and p.name.startswith(("X_CTL", "X_D"))):
    parts = run.name[2:].split("_"); name, cond, pol = parts[0], parts[1], parts[-1]
    tag = f"GM_{cond}_P_{pol}"
    d = work / name / "runs"; s = work / name / "store"
    d.mkdir(parents=True, exist_ok=True); s.mkdir(parents=True, exist_ok=True)
    link = d / ("X_" + tag)
    if not link.exists():
        os.symlink(run.resolve(), link)
    r = subprocess.run([sys.executable, "-I", "-B", str(at / "Code/checks_ar.py"), "one", str(d), tag, str(s)],
                       capture_output=True, text=True)
    res = s / (tag + ".check.json")
    if r.returncode or not res.exists():
        rows.append(dict(run=run.name[2:], check="CHECK_SCRIPT", rows="", failures="", max_value="", note=r.stderr[-300:]))
        continue
    rows.append((run.name[2:], json.loads(res.read_text())))
flat = []
for item in rows:
    if isinstance(item, dict):
        flat.append(item); continue
    name, j = item
    for cid, v in sorted(j["agg"].items()):
        flat.append(dict(run=name, check=cid, rows=v[0], failures=v[1], max_value=v[2], note=""))
    flat.append(dict(run=name, check="C01_last_year", rows=1, failures=int(j["last_year"] != 2055), max_value=j["last_year"], note=""))
for run in sorted(p for p in runs.iterdir() if p.is_dir() and p.name.startswith(("X_CTL", "X_D"))):
    eq = pd.read_csv(run / "Credit_Annual.csv").query("year>=2027").equity_close.min()
    flat.append(dict(run=run.name[2:], check="C29_bank_equity_min", rows=29, failures=int(eq < -1e-6), max_value=eq, note="minimum year-end bank equity"))
pd.DataFrame(flat).to_csv(out / "Diagnostic_Checks.csv", index=False)
