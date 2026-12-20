"""Verify source blobs, dependency identity and previous custody."""
import csv
from hashlib import sha256
from pathlib import Path
import subprocess
import sys

root, delivery = map(Path, sys.argv[1:3])
bank = "fc3ce4a7a2b8713fa0028c2f9160fd8c91f31a4d"
claude = "f0476f1c5d012cb2189a2ece3c8240066fae0340"
stat = "6d68061c02e6774647d1feda4aee35e91d0ce673"
req = "df5e121235d9162970dc296e908f5e0f0229dc97"
hh_path = "handoff/claude-household-consumption-asset-choice-20261220"
bank_path = "handoff/chatgpt-bank-credit-asset-choice-native-integration-20261220"
stat_names = ["sjlong.csv", "2024i5_jp.csv"]


def git(*args):
    return subprocess.check_output(["git", "-C", str(root/"source"), *args])


rows = []
for pin, prefix, local in [(claude, hh_path, root/"inputs"/hh_path), (bank, bank_path, root/"bank")]:
    for path in git("ls-tree","-r","--name-only",pin,prefix).decode().splitlines():
        expected = git("cat-file","blob",f"{pin}:{path}")
        assert expected == (local/Path(path).relative_to(prefix)).read_bytes(),path
        rows.append((pin,path,len(expected),sha256(expected).hexdigest(),"BYTE_EQUAL"))
path = "handoff/chatgpt-household-consumption-asset-choice-native-integration-request-20261220/Request.md"
expected = git("cat-file","blob",f"{req}:{path}")
rows.append((req,path,len(expected),sha256(expected).hexdigest(),"FIXED_GIT_BLOB"))
with (root/"inputs"/hh_path/"Data/Input_Sources.csv").open() as f:
    for row in csv.DictReader(f):
        if row["commit"] != stat:
            continue
        path = row["path"]
        expected = git("cat-file","blob",f"{stat}:{path}")
        assert sha256(expected).hexdigest()==row["sha256_git_blob"]
        assert len(expected)==int(row["bytes"])
        rows.append((stat,path,len(expected),sha256(expected).hexdigest(),"SHA256_AND_SIZE_EQUAL"))
assert (delivery/"Code/household.py").read_bytes() == git("cat-file","blob",f"{claude}:{hh_path}/Code/household.py")
with (delivery/"Data/Input_Verification.csv").open("w",newline="") as f:
    writer=csv.writer(f)
    writer.writerow(["commit","path","bytes","sha256","status"])
    writer.writerows(rows)
