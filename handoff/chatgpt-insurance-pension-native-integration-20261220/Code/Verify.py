from pathlib import Path
from hashlib import sha256
import csv,subprocess

C="handoff/claude-insurance-pension-income-assets-20261220"
K="handoff/chatgpt-financial-sector-central-bank-native-integration-20261220"
pins=("3a48b84da416b1c82871f42dd855c47252e34f4b","f6739ac6f204c25161b09f187c4be6e3797da504")
checked={}


def check(pin,path,digest=None,size=None,local=None):
    b=subprocess.check_output(["git","-C","source","cat-file","blob",f"{pin}:{path}"])
    calculated=sha256(b).hexdigest()
    assert digest is None or calculated==digest,path
    assert size is None or len(b)==size,path
    assert local is None or b==local.read_bytes(),path
    checked[pin,path]=[pin,path,len(b),calculated,"PASS"]


for base,d,pin in ((Path("inputs")/C,C,pins[0]),(Path("k"),K,pins[1])):
    for line in (base/"SHA256SUMS.txt").read_text().splitlines():
        digest,name=line.split(maxsplit=1)
        check(pin,f"{d}/{name}",digest,local=base/name)
    check(pin,d+"/SHA256SUMS.txt",local=base/"SHA256SUMS.txt")
for row in csv.DictReader((Path("inputs")/C/"Data/Input_Sources.csv").open()):
    check(row["commit"],row["path"],row["sha256_git_blob"],int(row["bytes"]))
check("ad13a1ac33ac129a5b9181d8ee61a50482ec898b",
      "handoff/chatgpt-insurance-pension-native-integration-request-20261220/Request.md")
with open("pension/Data/Verified_Inputs.csv","w",newline="") as f:
    out=csv.writer(f);out.writerow(["commit","path","bytes","sha256","status"]);out.writerows(sorted(checked.values()))
print(len(checked),"fixed original blobs")
