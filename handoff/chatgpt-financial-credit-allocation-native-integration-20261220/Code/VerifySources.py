from pathlib import Path
from hashlib import sha256
import csv, subprocess

root = Path(".")
C = "handoff/claude-financial-credit-allocation-20261220"
L = "handoff/chatgpt-financial-asset-liquidity-native-integration-20261220"
PINS = {
    C: "dc73a5bae28316761e71260c0727f7ec9c732ee7",
    L: "44944fdda2c593f408c739f139f967d61717508c",
    "handoff/chatgpt-external-financial-native-integration-20261220": "f52600d642bbc1aad02154f0ef78377413157431",
    "handoff/chatgpt-credit-repayment-native-fix-20261220": "e5bb02077253140c05b125cec01c4fe79e042a0c",
}
rows = {}


def git(pin, path):
    return subprocess.check_output(["git","-C","source","cat-file","blob",f"{pin}:{path}"])


def verified(pin, path, digest=None, expected_size=None, check_local=True):
    raw = git(pin, path)
    checksum = sha256(raw).hexdigest()
    if check_local:
        p = root / ("inputs" if path.startswith(C+"/") else "source") / path
        assert p.read_bytes() == raw, path
    assert digest is None or digest == checksum, path
    assert expected_size is None or expected_size == len(raw), path
    rows[pin,path] = (pin,path,len(raw),checksum,"PASS")


for directory, pin in PINS.items():
    base = root / ("inputs" if directory == C else "source") / directory
    prefix = directory + "/"
    for line in (base/"SHA256SUMS.txt").read_text().splitlines():
        digest, filename = line.split(maxsplit=1)
        verified(pin,prefix+filename,digest)
    for filename in ("SHA256SUMS.txt","Manifest.csv"):
        verified(pin,prefix+filename)
for entry in csv.DictReader((root/"inputs"/C/"Data/Input_Sources.csv").open()):
    verified(entry["commit"],entry["path"],entry["sha256_git_blob"],int(entry["bytes"]),False)
request="handoff/chatgpt-financial-credit-allocation-native-integration-request-20261220/Request.md"
verified("b1bbc84d98529ae9300d6118be767a01320ce6d6", request)
with (root/"delivery/Data/Verified_Inputs.csv").open("w",newline="") as handle:
    out=csv.writer(handle)
    out.writerow(["commit","path","bytes","sha256","status"])
    out.writerows(sorted(rows.values()))
print(f"verified {len(rows)} fixed original blobs")
