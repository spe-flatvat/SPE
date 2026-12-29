import sys,re
base={l.split()[1]:l.split()[2:] for l in open('/home/claude/h4/jobs/join50.txt') if l.strip()}
NEW=dict(FX=["SPE_RESEARCH_FX=0.63","SPE_RESEARCH_FX_INCOME=1.0"],
         REC=["SPE_RESEARCH_WRITEOFF=3","SPE_NFC_DIV=LINTNER"])
def job(var,pol,end):
    env=[e for e in base[pol] if not e.startswith(("END=","SPE_RESEARCH_END="))]
    add=[]
    if var in("ALL","FX"): add+=NEW["FX"]
    if var in("ALL","REC"): add+=NEW["REC"]
    return " ".join([f"{var}{end%100}_{pol}",pol]+env+[f"END={end}",f"SPE_RESEARCH_END={end}"]+add)
for spec in sys.argv[1:]:
    v,p,e=spec.split(':'); print(job(v,p,int(e)))
