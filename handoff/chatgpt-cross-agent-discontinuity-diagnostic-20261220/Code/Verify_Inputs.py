"""Verify the new fixed inputs and compare reused originals to remote Git objects."""
import csv
from io import BytesIO
import pandas as pd
from hashlib import sha256
from pathlib import Path
import subprocess
import sys

root, path = map(Path, sys.argv[1:3])
rows = []


def git(repo, *args):
    return subprocess.check_output(["git","-C",str(root / repo),*args])


def verify(repo, pin, remote, local=None, expected=None):
    actual = git(repo,"cat-file","blob",f"{pin}:{remote}")
    digest = sha256(actual).hexdigest()
    if expected:
        assert digest == expected, remote
    if local:
        assert (root / local).read_bytes() == actual, local
    rows.append((pin,remote,len(actual),digest,"LOCAL_BYTES_MATCH" if local else
                 "PINNED_BLOB_AND_FIXED_SHA256_MATCH" if expected else "PINNED_BLOB_READ"))
    return actual


request = "6977a0f6b209205fdbb90e8f9fa1308ff1e90c65"
verify("source",request,"handoff/chatgpt-cross-agent-discontinuity-diagnostic-request-20261220/Request.md")
claude = "37f2ff689e52b16e2a3da9f086a418528cd0480b"
base = "handoff/claude-cross-agent-economic-validity-20261220/"
sums = verify("source",claude,base+"SHA256SUMS.txt")
for line in sums.decode().splitlines():
    if line.strip():
        digest, name = line.split(maxsplit=1)
        verify("source",claude,base+name.removeprefix("./"),expected=digest)
row = "26659ef171cc4ba986e493c5bbc569fa2d5f2ace"
base = "handoff/chatgpt-external-sector-native-integration-20261220/"
for name in ("Report.md","Results/Annual_Comparison.csv","Results/Checks.csv","Results/Repeat_Identity.csv",
             "Code/Stage.sh","Code/AgentYear.patch","Code/NativeROW.py","Code/Finance.patch","Code/CashBridge.patch",
             "Code/NativeExternal.patch","Code/ext_sector.py"):
    verify("custody-row-native.git",row,base+name,base+name)
for case in ("C1E1","C2E1"):
    actual=verify("custody-row-native.git",row,base+f"Results/{case}/Assigned_Claims_Annual.csv",
                  base+f"Results/{case}/Assigned_Claims_Annual.csv")
    pd.testing.assert_frame_equal(pd.read_csv(BytesIO(actual)),
                                  pd.read_csv(root/f"row-runs/{case}/External_Annual.csv"),
                                  rtol=1e-12,atol=1e-12)
ss = "c1d318cafa5c217e1036609c303048f83a4ad8ab"
base = "handoff/chatgpt-public-social-security-funds-native-integration-20261220/"
for c in ("C1S2","C2S2"):
    for name in ("Government_Market.csv","accounting_journal.csv","repayments.csv"):
        actual=verify("custody-public-ss.git",ss,base+f"Results/{c}/{name}")
        pd.testing.assert_frame_equal(pd.read_csv(BytesIO(actual)),
                                      pd.read_csv(root/f"ss-runs/{c}/{name}"),rtol=1e-12,atol=1e-12)
with path.open("w",newline="") as out:
    writer=csv.writer(out)
    writer.writerow(["commit","path","bytes","sha256","status"])
    writer.writerows(rows)
print(f"verified {len(rows)} fixed originals")
