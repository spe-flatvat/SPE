"""Write the handoff's byte-size and SHA-256 manifests."""
import csv
import hashlib
from pathlib import Path
import sys


def main(root):
    records=[]
    for file in sorted(root.rglob("*")):
        name=file.relative_to(root)
        if not file.is_file() or "__pycache__" in name.parts or name.name in ("Manifest.csv","SHA256SUMS.txt"):
            continue
        data=file.read_bytes()
        records.append((name.as_posix(),len(data),hashlib.sha256(data).hexdigest()))
    manifest=root/"Manifest.csv"
    with manifest.open("w",encoding="utf-8",newline="") as f:
        writer=csv.writer(f,lineterminator="\n")
        writer.writerow(("path","bytes","sha256"))
        writer.writerows(records)
    with (root/"SHA256SUMS.txt").open("w",encoding="utf-8") as f:
        for name,_,sha in records:
            print(f"{sha}  {name}",file=f)
        print(f"{hashlib.sha256(manifest.read_bytes()).hexdigest()}  Manifest.csv",file=f)


if __name__=="__main__":
    main(Path(sys.argv[1]).resolve())
