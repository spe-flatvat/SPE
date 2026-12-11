"""Render Reports from ReportSrc/*.md by substituting {{T_name}} with tables from Results/Report_Tables.md.
Usage: python3 -I Build_Reports.py SRC_DIR TABLES_MD OUT_DIR   (SRC file names are kept)"""
import re, sys
from pathlib import Path
src, tab, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
out.mkdir(parents=True, exist_ok=True)
T = {}
cur = None
for line in tab.read_text(encoding="utf-8").splitlines():
    if line.startswith("## "):
        cur = line[3:].strip(); T[cur] = []
    elif cur:
        T[cur].append(line)
T = {k: "\n".join(v).strip() for k, v in T.items()}
for f in sorted(src.glob("*.md")):
    s = f.read_text(encoding="utf-8")
    missing = [m for m in re.findall(r"\{\{(T_[A-Za-z0-9_]+)\}\}", s) if m not in T]
    if missing: raise SystemExit(f"{f.name}: missing tables {missing}")
    s = re.sub(r"\{\{(T_[A-Za-z0-9_]+)\}\}", lambda m: T[m.group(1)], s)
    (out / f.name).write_text(s, encoding="utf-8")
    print("built", f.name)
