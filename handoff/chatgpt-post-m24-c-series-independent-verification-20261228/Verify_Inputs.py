"""Verify fixed source bytes and prior independent comparators."""
import csv, hashlib, subprocess, sys
from pathlib import Path
root=Path(sys.argv[1])
destination=Path(sys.argv[2])
source="75b0db52fbfcf05fb54066fda741d075300a54ab"
prior="e82196b1b5090fc305cba56c11797c3f647e49c1"
baseline="41c9527c85c7afd6355f8e0b524db9d84d7c0643"
base_raw="9266075115c45552bc2f370f5f7e429e30007606"
prefix="handoff/"+root.name
old="handoff/chatgpt-post-m24-independent-verification-publication-20261228"
base="handoff/chatgpt-m24at-final-independent-verification-20261228"
b3root="post-run/runs"
out=[]
def verify(commit,path,expected=None,local=None):
    with subprocess.Popen(["git","-C","spe","cat-file","blob",f"{commit}:{path}"],stdout=subprocess.PIPE) as proc:
        data=proc.stdout.read()
        if proc.wait():
            raise ValueError((commit,path))
    actual=(len(data),hashlib.sha256(data).hexdigest())
    if local is not None:
        b=Path(local).read_bytes()
        assert b==data,(commit,path,"local")
    if expected is not None:
        assert actual==expected,(commit,path,"manifest")
    out.append((commit,path,*actual,"MATCH"))
    return data
comparators=("C3_GM_CP_P_F","C3_GM_NA_P_SQ","C3P_GM_CP_P_SQ","C3R_GM_CP_P_SQ",
                 "C3_G0_PZ_P_N3","C3NF_GM_CP_P_N3","C3NF_GM_PZ_P_N3")
wanted={f"Raw/{tag}/{name}.csv" for tag in comparators for name in
            ("Iterations","Credit_Annual","Dividend_Rule_Annual","Corporate_Funding_Plan","Sector_Book","Volume_Measure_Annual")}
for row in csv.DictReader((root/"Manifest.csv").open()):
    path=row["path"]
    local=root/path
    if local.is_file() or path in wanted:
        verify(source,prefix+"/"+path,(int(row["bytes"]),row["sha256"]),local if local.is_file() else None)
for fn in ("Candidate_Annual.csv","Case_Ledger.csv","Report.md","Independent_Checks.csv"):
    verify(prior,old+"/"+fn,local="post-bundle/post/"+fn)
verify(baseline,base+"/Public_Baseline_Annual.csv",
       local="post-fixed/"+base+"/Public_Baseline_Annual.csv")
at="handoff/claude-m24at-final-credit-closure-20261227"
for local in sorted(Path("post-fixed",at,"Config").glob("*")):
    if local.is_file():
        verify(base_raw,f"{at}/Config/{local.name}",local=local)
verify(base_raw,f"{at}/Repro_Code/repro.sh",local=f"post-fixed/{at}/Repro_Code/repro.sh")
# In the prior Work output, verify the independently preserved B3/B3CBP data used for the BOJ correction.
for tag in sorted(Path(b3root).glob("X_B3*")):
    label=tag.name[2:]
    if not (tag/"Sector_Book.csv").is_file():
        continue
    ledger=Path("post-bundle/post/Raw",label,"Independent_Raw_Hashes.csv")
    if not ledger.is_file():
        continue
    data=verify(prior,f"{old}/Raw/{label}/Independent_Raw_Hashes.csv",local=ledger)
    ref={r["file"]:r for r in csv.DictReader(data.decode().splitlines())}
    for name in ("Sector_Book.csv","Credit_Annual.csv","enterprise_profit.csv","Corporate_Funding_Plan.csv","F_Rebate_Annual.csv","Native_Government_Cash.csv"):
        p=tag/name
        if name not in ref or not p.is_file():
            continue
        b=p.read_bytes()
        digest=hashlib.sha256(b).hexdigest()
        assert (int(ref[name]["bytes"]),ref[name]["sha256"])==(len(b),digest)
        out.append((prior,f"{old}/Raw/{label}/Independent_Raw_Hashes.csv#{name}",len(b),digest,"MATCH_VIA_FIXED_HASH"))
with (destination/"Reuse_and_Input_Verification.csv").open("w",newline="") as f:
    writer=csv.writer(f,lineterminator="\n")
    writer.writerow(["fixed_commit","path","bytes","sha256","result"])
    writer.writerows(out)
print(len(out),"fixed input checks")
