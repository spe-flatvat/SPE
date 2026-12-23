"""Append only confirmed complete series to the fixed standalone UI."""
import base64
import csv
import gzip
import json
from pathlib import Path
import sys

prior, annual, execution, output = map(Path,sys.argv[1:])
names = dict(zip("SSQ SF SN3 SBOTH SRSQ SRF SRN3 SRBOTH SR08 SR09 SKIND".split(), (
    "SQ・ROWなし","F・ROWなし","N3共通個人税・ROWなし","N3置換100%・ROWなし",
    "SQ・現金15","F・現金15","N3共通個人税・現金15","N3置換100%・現金15",
    "N3置換100%・現金15・0.8","N3置換100%・現金15・0.9","N3置換100%・現物15",
)))
with execution.open() as f:
    cases={r["case"]:r for r in csv.DictReader(f)}
complete={k for k in names if cases[k]["status"]=="COMPLETE"}
rows=[]
# Only user-facing metrics. String states are in the execution panel.
omit={"mode"}
with annual.open() as f:
    for row in csv.DictReader(f):
        case=row.pop("case")
        row.pop("comparator")
        if case in complete:
            rows.append(dict(series="社会保障S1・"+names[case],
                             comparator=("ROW支払能力・" if case in {"SSQ","SF","SN3","SBOTH","SRF","SRN3"} else "候補A・")+names[case],
                             origin="SS_INSTITUTION_NATIVE",**{k:float(v) if v else None
                                                          for k,v in row.items() if k not in omit}))
assert len(rows)==30*len(complete)
packed=base64.b64encode(gzip.compress(json.dumps(rows,ensure_ascii=False,allow_nan=False).encode(),
                                     mtime=0)).decode()
assert json.loads(gzip.decompress(base64.b64decode(packed)))==rows
addon=f"const ssInstPacked='{packed}';\n"
addon+="const ssInstBytes=Uint8Array.from(atob(ssInstPacked),x=>x.charCodeAt(0));\n"
addon+="data.push(...await new Response(new Blob([ssInstBytes]).stream().pipeThrough(new DecompressionStream('gzip'))).json());\n"
panel="<section><h2>社会保障制度別決済S1・未採用</h2><p>制度帰属のない支出は発生メモに保持。現金15は人工購入希望条件。</p><ul>"
for k,n in names.items():
    panel+="<li>"+n+"　"+("完走" if k in complete else "最終確定年 "+(cases[k]["last"] or "なし"))+"</li>"
panel+="</ul></section>"
old=prior.read_text()
anchor="const sel=document"
mark="'未採用｜':'固定｜')+p,p));"
new_mark="'未採用｜':data.find(r=>r.series===p).origin==='SS_INSTITUTION_NATIVE'?'未採用｜':'固定｜')+p,p));"
assert old.count(anchor)==old.count(mark)==1
new=old.replace(anchor,addon+anchor).replace("</header>","</header>"+panel).replace(mark,new_mark)
assert new.replace(addon,"").replace(panel,"").replace(new_mark,mark)==old
output.write_text(new)
print("PASS fixed UI restored byte for byte without additions;",len(complete),"new series;",len(rows),"new annual rows")
