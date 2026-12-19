"""Fetch exact GitHub revision bytes for the limited diagnosis."""
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess
import sys

REPO = "https://raw.githubusercontent.com/spe-flatvat/SPE"
PINS = {
    "b105": ("e841d10f4fe7cec66b3bd996be29101a9c3ab445", "rp024-b10-5-integrated-full-series-20261216"),
    "b104": ("c8c7f178a2da278c763b9eda1f7591ce96b7113b", "rp024-b10-4-fiscal-crisis-resilience-20261216"),
    "b103": ("2d4a70abcfcff916b1980c7176d4e1358d06f061", "rp024-b10-3-price-nominal-real-dynamics-20261216"),
    "b111": ("36969610f527a84b3f754653bf37cdfd99d9ac14", "rp024-b11-1-capital-evidence-20261217"),
    "audit": ("67bbc8cf06c5f8822b40fb46c637e9d30d12bb27", "claude-rp024-b10-independent-check-20261216"),
}
ROUTES = ("C_NEGATIVE_M05","A_NEGATIVE_M05","C_BASE_1PCT")


def fetch(root, commit, path, expected=None):
    target=root/commit/path
    if not target.exists():
        target.parent.mkdir(parents=True, exist_ok=True)
        data=subprocess.check_output(["curl","-fsSL","--retry","2","--max-time","35",f"{REPO}/{commit}/{path}"])
        temporary=target.with_suffix(target.suffix+f".{__import__('os').getpid()}.download")
        temporary.write_bytes(data)
        temporary.replace(target)
    data=target.read_bytes()
    if expected and (len(data)!=expected["bytes"] or hashlib.sha256(data).hexdigest()!=expected["sha256"]):
        raise ValueError(f"Fixed byte mismatch {commit}:{path}")
    return target


def pinned(root, key, name):
    commit,folder=PINS[key]
    return fetch(root,commit,f"handoff/{folder}/{name}")


def prepare(root):
    dependencies=json.loads(pinned(root,"b105","Native_Dependencies.json").read_text())
    jobs={(v["commit"],p):(root,v["commit"],p,v) for route,d in dependencies.items()
          if route.endswith("_OFF") for p,v in d.items()}
    sets={
        "b105":["Run.py","Manifest.csv","Policy_VAT_Trace.csv",*[f"{k}_{r}_{m}.csv" for r in ROUTES
                for k,m in (("Annual","OFF"),("Capital","OFF"),("Recovery","OFF"),("Fiscal","OFF"),("Annual","B9"))]],
        "b104":["Run.py","Finance.py","Settings.json"],
        "b103":["Run.py","Settings.json","Transmission.py","Income.py","Patch.py","Capacity.py",
                "Price.py","Resilience.py","Growth.py","SQ_Core_Reference.csv"],
        "b111":["Calibration_Candidates.json","Report.md"],
        "audit":["Report.md"],
    }
    for key,names in sets.items():
        pin,folder=PINS[key]
        for name in names:
            path=f"handoff/{folder}/{name}"
            jobs[pin,path]=(root,pin,path)
    with ThreadPoolExecutor(max_workers=14) as pool:
        futures=[pool.submit(fetch,*args) for args in jobs.values()]
        for future in futures:
            future.result()
    print(f"Pinned files prepared: {len(jobs)+1}")


if __name__=="__main__":
    prepare(Path(sys.argv[1]).resolve())
