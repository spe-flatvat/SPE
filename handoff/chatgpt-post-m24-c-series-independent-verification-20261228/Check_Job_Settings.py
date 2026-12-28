"""Identify all actual switches relative to exact fixed B0 case."""
import csv,sys
from pathlib import Path
baseline,deliver=map(Path,sys.argv[1:])
def read(file):
    results={}
    for line in file.read_text().splitlines():
        if line.strip() and not line.startswith("#"):
            tag,pol,*tokens=line.split()
            config=dict(token.split("=",1) for token in tokens if "=" in token)
            results[tag]=(pol,config)
    return results
base=read(baseline)
with (deliver/"Job_Switch_Differences.csv").open("w",newline="") as f:
    w=csv.writer(f,lineterminator="\n")
    w.writerow(["case","baseline","policy","switch","baseline_value","candidate_value"])
    for filename in ("Independent_Jobs.txt","Additional_Sensitivity.txt","Additional_Regression.txt","Remaining_C3_Jobs.txt","Diagnostic_Seed_Jobs.txt"):
        for tag,(pol,config) in read(deliver/"Config"/filename).items():
            condition=tag.split("_",1)[1]
            if condition not in base:
                continue
            base_policy,base_config=base[condition]
            assert base_policy==pol,(tag,base_policy,pol)
            for key in sorted(set(config)|set(base_config)):
                if config.get(key)!=base_config.get(key):
                    w.writerow([tag,condition,pol,key,base_config.get(key,""),config.get(key,"")])
