from hashlib import sha256
import csv
from pathlib import Path
import subprocess
import sys

root, out = map(Path,sys.argv[1:3])
sources = [
    ("716f6930a69c407bc55bbb74804ef798cf552ca3","handoff/claude-cross-agent-credit-loss-debt-treatment-20261220",root/"inputs",True),
    ("ef1519c27b742180138c824f91d44868f60ff653","handoff/chatgpt-household-consumption-asset-choice-native-integration-20261220",root/"hh",False),
    ("fc3ce4a7a2b8713fa0028c2f9160fd8c91f31a4d","handoff/chatgpt-bank-credit-asset-choice-native-integration-20261220",root/"bank",False),
]


def git(*args):
    return subprocess.check_output(["git","-C",str(root/"source"),*args])


with (out/"Data/Input_Verification.csv").open("w",newline="") as f:
    w=csv.writer(f)
    w.writerow(("pin","path","bytes","sha256","status"))
    for pin,scope,local,full_path in sources:
        files=git("ls-tree","-r","--name-only",pin,scope).decode().splitlines()
        assert files
        for path in files:
            official=git("cat-file","blob",f"{pin}:{path}")
            working=local/(path if full_path else Path(path).relative_to(scope))
            assert working.read_bytes()==official,path
            w.writerow((pin,path,len(official),sha256(official).hexdigest(),"BYTE_EQUAL"))
    pin="017855f0705aef69b1051e89449fae2a69bcef96"
    path="handoff/chatgpt-cross-agent-credit-loss-native-integration-request-20261220/Request.md"
    b=git("cat-file","blob",f"{pin}:{path}")
    w.writerow((pin,path,len(b),sha256(b).hexdigest(),"FIXED_GIT_BLOB"))
assert (out/"Code/credit_loss.py").read_bytes()==(root/"inputs"/sources[0][1]/"Code/credit_loss.py").read_bytes()
