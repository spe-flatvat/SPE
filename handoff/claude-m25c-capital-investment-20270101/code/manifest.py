"""Manifest.csv: relative path, size, SHA-256 of every delivered file except itself.  usage: manifest.py DIR"""
import csv
import hashlib
import sys
from pathlib import Path

root = Path(sys.argv[1])
files = sorted(p for p in root.rglob('*') if p.is_file() and p != root / 'Manifest.csv')
with open(root / 'Manifest.csv', 'w', newline='') as h:
    w = csv.writer(h, lineterminator='\n')
    w.writerow(['path', 'bytes', 'sha256'])
    for p in files:
        w.writerow([p.relative_to(root).as_posix(), p.stat().st_size, hashlib.sha256(p.read_bytes()).hexdigest()])
print(len(files), sum(p.stat().st_size for p in files))
