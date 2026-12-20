from pathlib import Path
from hashlib import sha256
import csv, subprocess

DATA=Path("gov/Data")
CLAUDE="handoff/claude-government-bond-market-allocation-20261220"
WORK="handoff/chatgpt-financial-credit-allocation-native-integration-20261220"
PINS=("0e3a1b1d491077f3f85e93c7fd10254aa9501a48","57fc912c82362f13df584d382d0ef286fc0af9f3")
rows={}


def check(pin,path,expected=None,size=None,local=None):
    b=subprocess.check_output(["git","-C","source","cat-file","blob",pin+":"+path])
    h=sha256(b).hexdigest()
    assert expected is None or h==expected,path
    assert size is None or len(b)==size,path
    assert local is None or b==local.read_bytes(),path
    rows[pin,path]=(pin,path,len(b),h,"PASS")


for directory,pin,base in zip((CLAUDE,WORK),PINS,(Path("inputs")/CLAUDE,Path("delivery"))):
    for line in (base/"SHA256SUMS.txt").read_text().splitlines():
        h,n=line.split(maxsplit=1)
        check(pin,directory+"/"+n,h,local=base/n)
    check(pin,directory+"/SHA256SUMS.txt",local=base/"SHA256SUMS.txt")
for row in csv.DictReader((Path("inputs")/CLAUDE/"Data/Input_Sources.csv").open()):
    check(row["commit"],row["path"],row["sha256_git_blob"],int(row["bytes"]))
check("555633df504ca062d08be494ef8e536181618e14",
      "handoff/chatgpt-government-bond-market-native-integration-request-20261220/Request.md")
with (DATA/"Verified_Inputs.csv").open("w",newline="") as f:
    w=csv.writer(f);w.writerow(("commit","path","bytes","sha256","status"));w.writerows(sorted(rows.values()))
print(len(rows),"fixed blobs")
