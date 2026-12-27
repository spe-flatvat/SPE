"""Fetch the exact tested Pyodide, library and optional test browser assets."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import urllib.request

HERE=Path(__file__).resolve().parent


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("stage",type=Path)
    p.add_argument("--browser-package",action="store_true")
    a=p.parse_args()
    pins=json.loads((HERE/"Runtime_Assets.json").read_text())
    def fetch(r):
        if r["kind"]=="browser" and not a.browser_package:
            return
        f=a.stage/r["path"]
        f.parent.mkdir(parents=True,exist_ok=True)
        b=urllib.request.urlopen(r["url"],timeout=180).read()
        if (len(b),hashlib.sha256(b).hexdigest())!=(r["bytes"],r["sha256"]):
            raise ValueError(f"Runtime asset differs: {r['path']}")
        f.write_bytes(b)
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(fetch,pins))
    (a.stage/"packages.json").write_bytes((HERE/"packages.json").read_bytes())


if __name__=="__main__":
    main()
