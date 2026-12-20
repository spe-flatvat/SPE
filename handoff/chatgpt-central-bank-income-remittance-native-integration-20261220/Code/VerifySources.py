import csv
from hashlib import sha256
from pathlib import Path
import subprocess

C="handoff/claude-central-bank-income-remittance-20261220"
P="handoff/chatgpt-insurance-pension-native-integration-20261220"
pins=("59167fc343f51fbbd7fec15c3a3bc488cc80b807","fa1bacd41704d41c20236cadc39c82ddbd4c8896")
checks={}


def compare(pin,path,digest=None,expected_size=None,local=None):
    b=subprocess.check_output(["git","-C","source","cat-file","blob",pin+":"+path])
    h=sha256(b).hexdigest()
    assert digest is None or h==digest,path
    assert expected_size is None or len(b)==expected_size,path
    assert local is None or local.read_bytes()==b,path
    checks[pin,path]=(pin,path,len(b),h,"PASS")


for base,dir,pin in ((Path("inputs")/C,C,pins[0]),(Path("pension"),P,pins[1])):
    for line in (base/"SHA256SUMS.txt").read_text().splitlines():
        digest,n=line.split(maxsplit=1)
        compare(pin,dir+"/"+n,digest,local=base/n)
    compare(pin,dir+"/SHA256SUMS.txt",local=base/"SHA256SUMS.txt")
for row in csv.DictReader((Path("inputs")/C/"Data/Input_Sources.csv").open()):
    compare(row["commit"],row["path"],row["sha256_git_blob"],int(row["bytes"]))
compare("fcbc347ebbdc8ff60aed1096a45beace29dab6ec",
        "handoff/chatgpt-central-bank-income-remittance-native-integration-request-20261220/Request.md")
with open("cb/Data/Verified_Inputs.csv","w",newline="") as stream:
    w=csv.writer(stream);w.writerow(("commit","path","bytes","sha256","status"));w.writerows(sorted(checks.values()))
print(len(checks),"fixed Git originals")
