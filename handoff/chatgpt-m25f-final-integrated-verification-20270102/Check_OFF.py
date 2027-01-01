from pathlib import Path
import hashlib
import pandas as pd
out=[]
for family,tag,prior in [("SP","RG_SPC_ZERO_SQ","SPC_ZERO_SQ"),("HS","RG_HS_M05_SQ","HS_M05_SQ")]:
    p=Path(f"run/runs/X_{tag}")
    if not (p/"Kernel_ON_Annual.csv").exists():
        continue
    refs=pd.read_csv(f"inputs/{family}_Manifest.csv")
    prefix=f"raw/{prior}/"
    wanted={x.path[len(prefix):]:(x.bytes,x.sha256) for x in refs.itertuples() if x.path.startswith(prefix)}
    found={q.name:(q.stat().st_size,hashlib.sha256(q.read_bytes()).hexdigest()) for q in p.glob("*.csv")}
    out.append(dict(case=tag,reference=prior,expected=len(wanted),output=len(found),
                    missing=len(wanted.keys()-found.keys()),extra=len(found.keys()-wanted.keys()),
                    different=sum(wanted[n]!=found[n] for n in wanted.keys()&found.keys())))
pd.DataFrame(out).to_csv("delivery/OFF_Comparison.csv",index=False)
print(out)
