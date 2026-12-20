import csv
from hashlib import sha256
from pathlib import Path
import subprocess
import sys

root,out=map(Path,sys.argv[1:])
work="8d64c5347aeddfacff22c8b8e914b1f322be17fe"
claude="c13112f09b9da991f834e5cc19a666bffb5b5290"
receipt="faf9a50c5c673a5d99c172e66d25e7df04496dac"
request="f1873510170223d0436d1314f959aaae2d45e36d"
base="handoff/chatgpt-cross-agent-credit-loss-native-integration-20261220/"
rows=[]


def blob(pin,name):
    return subprocess.check_output(["git","-C",str(root/"source"),"cat-file","blob",pin+":"+name])


def verify(pin,name,expected=None,local=None):
    val=blob(pin,name)
    digest=sha256(val).hexdigest()
    if expected:
        assert digest==expected,name
    if local:
        assert local.read_bytes()==val,name
    rows.append((pin,name,len(val),digest,"PASS"))
    return val


custody=verify(receipt,base+"Custody.csv")
for r in csv.DictReader(custody.decode().splitlines()):
    assert r["commit"]==work and r["status"]=="PASS"
    name=base+r["file"]
    assert len(verify(work,name,r["sha256"],root/"inputs"/name))==int(r["bytes"])
cbase="handoff/claude-bank-central-bank-liquidity-20261220/"
for line in verify(claude,cbase+"SHA256SUMS.txt").decode().splitlines():
    digest,name=line.split(maxsplit=1)
    name=cbase+name
    verify(claude,name,digest,root/"inputs"/name)
for label in ("chatgpt-bank-credit-asset-choice-native-integration-20261220",
              "chatgpt-household-consumption-asset-choice-native-integration-20261220"):
    for path in sorted((root/"inputs/handoff"/label/"Code").iterdir()):
        if path.is_file():
            verify(work,path.relative_to(root/"inputs").as_posix(),local=path)
verify(request,"handoff/chatgpt-bank-central-bank-liquidity-native-integration-request-20261220/Request.md")
with out.open("w",newline="") as f:
    w=csv.writer(f)
    w.writerow(["commit","path","bytes","sha256","status"])
    w.writerows(rows)
print(len(rows))
