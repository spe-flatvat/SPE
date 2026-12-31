import csv, hashlib, json, sys
from pathlib import Path
index = list(csv.DictReader(open('inputs/Raw_Index.csv', encoding='utf-8-sig')))
out = {}
for arg in sys.argv[1:]:
    case, d = arg.split('=')
    idx = {r['path'].split('/', 2)[2]: r['sha256'] for r in index if r['case'] == case and not r['path'].split('/', 2)[2].startswith('stage/')}
    f = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (Path(d) / 'runs' / ('X_' + case)).glob('*.csv')}
    same = sum(f.get(n) == h for n, h in idx.items())
    out[case] = dict(outputs=len(f), formal=len(idx), identical=same, differ=sorted(n for n, h in idx.items() if f.get(n) != h))
    print(case, len(f), 'identical', same, 'of', len(idx), out[case]['differ'][:5])
Path('work/native.json').write_text(json.dumps(out, indent=1) + '\n')
