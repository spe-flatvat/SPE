"""Check files in the simulation directory and its pinned public distribution URLs."""
import argparse
import concurrent.futures
import hashlib
import json
from pathlib import Path
import urllib.request


def digest(data):
    return hashlib.sha256(data).hexdigest()


def check_upstream(asset):
    url = asset["url"]
    request = urllib.request.Request(url, headers={"Origin": "https://spe-flatvat.github.io"})
    with urllib.request.urlopen(request, timeout=90) as response:
        data = response.read()
        cors = response.headers.get("Access-Control-Allow-Origin")
    if (len(data), digest(data)) != (asset["bytes"], asset["sha256"]) or cors not in (
        "*", "https://spe-flatvat.github.io"
    ):
        raise ValueError(f"Unexpected size, SHA-256 or CORS policy: {url}")
    return {"asset": asset["path"], "bytes": len(data), "sha256": digest(data), "cors": cors}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("site", type=Path)
    parser.add_argument("--upstream", action="store_true")
    args = parser.parse_args()
    p = args.site
    manifest = json.loads((p / "inputs.json").read_text())
    by_digest = {key: size for _, size, key in manifest["files"]}
    selected = list((p / "inputs").glob("*/*"))
    for file in selected:
        data = file.read_bytes()
        if len(data) != by_digest[file.name] or digest(data) != file.name:
            raise ValueError(f"Invalid content-addressed model input: {file}")
    result = {"local": {"model_blobs": len(selected), "logical_files": len(manifest["files"]),
                        "model_bytes": sum(f.stat().st_size for f in selected)}}
    if args.upstream:
        lock = json.loads((p / "runtime-lock.json").read_text())
        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
            rows = list(pool.map(check_upstream, lock.values()))
        result.update(assets=rows, decoded_payload_bytes=sum(x["bytes"] for x in rows))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
