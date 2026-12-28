"""Prepare the B0 viewer from the byte-verified fixed publication series."""
import csv
import hashlib
import json
import re
import sys
from pathlib import Path

root,out=map(Path,sys.argv[1:])
manifest={r["path"]:r for r in csv.DictReader((root/"Manifest.csv").open())}
for name in ("Public_Baseline_Annual.csv","Case_Ledger.csv","Comparison_M24at.html"):
    b=(root/name).read_bytes()
    assert len(b)==int(manifest[name]["bytes"]) and hashlib.sha256(b).hexdigest()==manifest[name]["sha256"]
html=(root/"Comparison_M24at.html").read_text()
d=json.loads(re.search(r"const D=(.*?);\n",html).group(1))
s=json.loads(re.search(r"const S=(.*?);\n",html).group(1))
def main(tag):
    return re.fullmatch(r"(GM|G0)_(PZ|CP|NA|TW)_P_(SQ|F|N3)",tag)
d["runs"]={key:value for key,value in d["runs"].items() if main(key)}
s["runs"]={key:value for key,value in s["runs"].items() if main(key)}
assert len(d["runs"])==len(s["runs"])==24
start,end=html.index("const D="),html.index("const G=")
def pack(data):
    return json.dumps(data,ensure_ascii=False,separators=(",",":")).replace("</","<\\/")
html=html[:start]+"const D="+pack(d)+";\nconst S="+pack(s)+";\n"+html[end:]
old='["g","c","d","m1","m2"].forEach(i=>$(i).onchange=draw);draw();'
assert html.count(old)==1
html=html.replace(old,'["g","c","d","m1","m2"].forEach(i=>$(i).onchange=draw);\n'
                  '$("g").value="-0.005";$("c").value="COMPOUND";$("m1").value="nominal_gdp";'
                  '$("m2").value="household_accrual_income";draw();')
html=html.replace("公開基準値候補・Owner最終選定待ち","初夢版・現行M24（B0）公開準備")
html=html.replace("基礎出典 9266075115c45552bc2f370f5f7e429e30007606。",
                  "公開基準 41c9527c85c7afd6355f8e0b524db9d84d7c0643。公開承認待ち。")
(out/"Comparison_Hatsuyume_B0.html").write_text(html)
