"""Case status for the viewer: every job ID, its end state and its failed checks.  usage (delivery directory): python -I -B Code/status_at.py"""
import json, re
from pathlib import Path

runs = {}
for line in open("Config/Jobs.txt", encoding="utf-8"):
    if not line.strip():
        continue
    t = line.split()[0]
    if t.split("_")[2] == "M":   # regression cases are not comparison cases
        continue
    done, chk = Path(f"Logs/cases/{t}.done"), Path(f"Results/Case_Checks/{t}.check.json")
    driver = done.read_text().strip() if done.exists() else ""
    if not driver:
        runs[t] = dict(state="NOT_RUN", note="未実行")
    elif " exit=0 " not in driver or not chk.exists():
        runs[t] = dict(state="STOP", note=driver)
    else:
        v = json.loads(chk.read_text())
        if v["last_year"] != 2055:
            runs[t] = dict(state="STOP", note=f"{v['last_year']}年で停止")
        else:
            runs[t] = dict(state="OK", fails=sorted(k for k, a in v["agg"].items() if a[1]))
json.dump(dict(runs=runs), open("Data/UI_Status.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
print(len(runs), {s: sum(r["state"] == s for r in runs.values()) for s in ("OK", "STOP", "NOT_RUN")}, {t: r["fails"] for t, r in runs.items() if r.get("fails")})
