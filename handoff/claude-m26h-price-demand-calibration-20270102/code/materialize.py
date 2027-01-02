#!/usr/bin/env python3
"""materialize.py <repo> <package in repo> <out dir> <run> ...: restore originals from Raw_Index.csv and verify."""
import csv
import hashlib
import subprocess
import sys
from pathlib import Path

repo, package, out, wanted = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3]), set(sys.argv[4:])
count = 0
for r in csv.DictReader(open(repo / package / 'Raw_Index.csv', encoding='utf-8')):
    if r['run'] not in wanted:
        continue
    spec = ('HEAD:%s/%s' % (package, r['stored_path'])) if r['stored_path'] else '%s:%s' % (r['ref_commit'], r['ref_path'])
    data = subprocess.run(['git', '-C', str(repo), 'show', spec], check=True, capture_output=True).stdout
    if hashlib.sha256(data).hexdigest() != r['sha256']:
        raise SystemExit('hash mismatch ' + r['run'] + '/' + r['file'])
    target = out / ('X_' + r['run']) / r['file']
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)
    count += 1
print('restored', count)
