"""Retain process outcomes and the explicit failure reason without copying unrelated logs."""
import csv
from pathlib import Path
import re
import sys

root, dest=map(Path,sys.argv[1:])
rows=[]
for path in sorted((root/"logs").glob("*.log")):
    case=path.stem
    state=path.read_text().strip()
    values=re.search(r"exit=(\d+) elapsed_sec=([\d.]+)",state)
    if not values:
        continue
    source=list((root/"runs"/case/"job"/"staged").glob("*/Execution.log"))
    raw=source[0].read_text(errors="replace") if len(source)==1 else ""
    notes=[line for line in raw.splitlines() if line.startswith(("STOP ", "Committed ", "KeyError:", "ValueError:", "RuntimeError:"))]
    notes=[line.split(": {",1)[0] if line.startswith(("STOP nonconvergence","STOP unaccepted")) else line for line in notes]
    rows.append([case,*values.groups()," | ".join(notes)])
with (dest/"Run_Execution.csv").open("w",newline="") as f:
    a=csv.writer(f); a.writerow(["case","exit_code","elapsed_sec","native_status"]);a.writerows(rows)
