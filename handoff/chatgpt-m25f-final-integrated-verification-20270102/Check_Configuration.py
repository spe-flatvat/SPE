from pathlib import Path
import csv
import hashlib

def config(path):
    return {tok[0]:(tok[1],dict(v.split("=",1) for v in tok[2:]))
            for s in path.read_text().splitlines() if (tok:=s.split())}

def manifest(path):
    return {r["path"]:(int(r["bytes"]),r["sha256"]) for r in csv.DictReader(path.open())}

base={}
for p in Path("inputs").glob("SP_jobs_*.txt"):
    m=manifest(Path("inputs/SP_Manifest.csv"))
    b=p.read_bytes()
    assert (len(b),hashlib.sha256(b).hexdigest())==m[f"settings/{p.name[3:]}"]
    base.update(config(p))
results=[]
for tag,(policy,c) in config(Path("delivery/Executed.txt")).items():
    assert c["SPE_M25C_NORMAL"]==c["SPE_M25C_DAMAGE"]==c["SPE_M25E_DIVSOLVE"]=="1"
    assert c["SPE_M25F_IMPUTED"]=="SEPARATE" and c["SPE_M25F_OWNER_COST"]=="FLOWONLY"
    assert c.get("SPE_M25F_HH_RECON")=="1" and "SPE_M25B_MAXIT" not in c
    assert (c.get("SPE_F_REPAY_FUNDABLE")=="LEDGER")==(policy=="F")
    stem,key=tag.split("_",1)
    prior=("SPC" if stem=="DFC" else "SP")+"_"+key
    before=base.get(prior)
    changed="source job unavailable"
    if before:
        diff=sorted(k for k in c.keys()|before[1].keys() if c.get(k)!=before[1].get(k))
        changed=";".join(diff)
    results.append((tag,policy,prior,changed))
with open("delivery/Configuration.csv","w",newline="") as f:
    w=csv.writer(f)
    w.writerow(("tag","policy","SP_source","changed_settings"))
    w.writerows(results)
