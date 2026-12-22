import base64,csv,gzip,json,sys
from pathlib import Path
src,annual,status,out=map(Path,sys.argv[1:])
old=src.read_text()
names={"ASQ":"SQ・ROWなし","AF":"F・ROWなし","AN3":"N3共通個人税・ROWなし","ABOTH":"N3置換100%・ROWなし",
       "ARSQ":"SQ・現金15","ARF":"F・現金15","ARN3":"N3共通個人税・現金15","ARBOTH":"N3置換100%・現金15",
       "AR08":"N3置換100%・現金15・0.8","AR09":"N3置換100%・現金15・0.9","AKIND":"N3置換100%・現物15"}
fixed_cases=dict(zip(names, (
 "ROWなし SQ", "ROWなし F", "ROWなし N3 共通個人税", "ROWなし N3 置換100% 1.0",
 "現金15 SQ", "現金15 F", "現金15 N3 共通個人税", "現金15 N3 置換100% 1.0",
 "現金15 N3 置換100% 0.8", "現金15 N3 置換100% 0.9", "現物15 N3 置換100%"
)))
with status.open() as f: cases=list(csv.DictReader(f))
complete={d["case"] for d in cases if d["years"]=="30"}
data=[]
with annual.open() as f:
 for row in csv.DictReader(f):
    case=row.pop("case");row.pop("reference")
    if case not in names or case not in complete: continue
    data.append(dict(series="候補A・"+names[case], origin="CONTRACT_PRIORITY_A",
                     comparator="運転資金・期首申請 "+fixed_cases[case],
                     **{k:float(v) if v else None for k,v in row.items()}))
assert len(data)==30*len(set(names)&complete)
payload=base64.b64encode(gzip.compress(json.dumps(data,ensure_ascii=False,allow_nan=False).encode(),mtime=0)).decode()
assert json.loads(gzip.decompress(base64.b64decode(payload)))==data
insert=(f"const contractPacked='{payload}';\n"
 "const contractBytes=Uint8Array.from(atob(contractPacked),x=>x.charCodeAt(0));\n"
 "data.push(...await new Response(new Blob([contractBytes]).stream().pipeThrough(new DecompressionStream('gzip'))).json());\n")
table="<section><h2>候補A・契約優先（未採用）</h2><ul>"+''.join(
    f"<li>{names[x['case']]}　{'完走' if x['case'] in complete else '未完了・最終確定年 '+str(x['last'] or 'なし')}</li>"
    for x in cases if x["case"] in names)+"</ul></section>"
assert old.count("const sel=document")==1
old_label="'新規｜':'固定｜')+p,p));"
new_label="'新規｜':data.find(r=>r.series===p).origin==='CONTRACT_PRIORITY_A'?'未採用｜':'固定｜')+p,p));"
assert old.count(old_label)==1
new=old.replace(old_label,new_label).replace("const sel=document",insert+"const sel=document").replace("</header>","</header>"+table)
assert new.replace(new_label,old_label).replace(insert,"").replace(table,"")==old
out.write_text(new)
print("fixed HTML unchanged after stripping new content;",len(data),"new CSV rows")
