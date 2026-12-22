import csv,hashlib,sys
from pathlib import Path
w=csv.writer(sys.stdout);w.writerow(["comparison","path","reference_sha256","observed_sha256","match"])
def d(p):return {f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in p.glob("*.csv")}
for case,left,right in (("OFF","cv/runs/N3_REPEAT","ca/runs/AOFF"),
                        ("ON_REPEAT","ca/runs/ARBOTH","ca/runs/AREPEAT")):
 a,b=d(Path(left)),d(Path(right))
 for name in sorted(a.keys()|b.keys()):
    w.writerow([case,name,a.get(name),b.get(name),a.get(name)==b.get(name)])
