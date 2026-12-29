"""Record original bytes and make an index of the individual workspace originals."""
from pathlib import Path
import csv
import hashlib
import sys

delivery, runtime, index = (Path(x).resolve() for x in sys.argv[1:])
raw = list(csv.DictReader((delivery / "Raw_Manifest.csv").open()))
with index.open("x") as handle:
    handle.write("# SPE 共通金融循環の個別原本\n\nリンクは実行環境にある元ファイルを開く。作業環境を離れる場合は必要な原本を個別に取得する。サイズとSHA-256は Raw_Manifest.csv に掲載。\n")
    group = ""
    for row in raw:
        f = runtime / row["path"]
        b = f.read_bytes()
        if len(b) != int(row["bytes"]) or hashlib.sha256(b).hexdigest() != row["sha256"]:
            raise ValueError(f"Original bytes differ: {row['path']}")
        case = f.relative_to(runtime).parts[0]
        if case != group:
            handle.write(f"\n## {case}\n\n")
            group = case
        handle.write(f"- [{f.name}](sandbox:{f})\n")
files = [p for p in sorted(delivery.rglob("*")) if p.is_file()]
with (delivery / "SHA256_Sizes.csv").open("x") as handle:
    writer = csv.writer(handle)
    writer.writerow(("path", "bytes", "sha256"))
    for f in files:
        b = f.read_bytes()
        writer.writerow((f.relative_to(delivery), len(b), hashlib.sha256(b).hexdigest()))
print(f"Verified {len(raw)} raw files and recorded {len(files)} delivery files")
