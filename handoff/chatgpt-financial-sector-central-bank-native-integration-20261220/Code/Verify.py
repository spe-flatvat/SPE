from pathlib import Path
from hashlib import sha256
import csv, subprocess

C="handoff/claude-financial-sector-central-bank-20261220"
G="handoff/chatgpt-government-bond-market-native-integration-20261220"
pins=("30ad84939d49b1521db933be8e64b1caaa2ea5e5","224d43583ea0a8601a41e9624b5acca0b27560de")
rows={}


def test(pin,path,digest=None,n=None,local=None):
    b=subprocess.check_output(["git","-C","source","cat-file","blob",pin+":"+path])
    h=sha256(b).hexdigest()
    assert digest is None or digest==h,path
    assert n is None or n==len(b),path
    assert local is None or local.read_bytes()==b,path
    rows[pin,path]=[pin,path,len(b),h,"PASS"]


for base,d,pin in ((Path("inputs")/C,C,pins[0]),(Path("gov"),G,pins[1])):
    for line in (base/"SHA256SUMS.txt").read_text().splitlines():
        h,name=line.split(maxsplit=1)
        test(pin,d+"/"+name,h,local=base/name)
    test(pin,d+"/SHA256SUMS.txt",local=base/"SHA256SUMS.txt")
for r in csv.DictReader((Path("inputs")/C/"Data/Input_Sources.csv").open()):
    test(r["commit"],r["path"],r["sha256_git_blob"],int(r["bytes"]))
test("cb1bbe87ed2ba5b9b43a40c10c630277513477a1",
     "handoff/chatgpt-financial-sector-central-bank-native-integration-request-20261220/Request.md")
with open("k/Data/Verified_Inputs.csv","w",newline="") as f:
    w=csv.writer(f);w.writerow(["commit","path","bytes","sha256","status"]);w.writerows(sorted(rows.values()))
print(len(rows),"fixed originals")
