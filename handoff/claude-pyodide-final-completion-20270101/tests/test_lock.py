"""TEST COPY ONLY: point the two pure wheels at the locally rebuilt test files.  usage: test_lock.py <site> <cache>"""
import hashlib, json, sys
from pathlib import Path
site, cache = Path(sys.argv[1]), Path(sys.argv[2])
lock = json.loads((site / 'runtime-lock.json').read_text())
for n in lock:
    if n.startswith(('openpyxl-', 'et_xmlfile-')):
        d = (cache / n).read_bytes(); lock[n].update(bytes=len(d), sha256=hashlib.sha256(d).hexdigest()); print('TEST OVERRIDE', n)
(site / 'runtime-lock.json').write_text(json.dumps(lock, separators=(',', ':')) + '\n')
r = json.loads((site / 'release.json').read_text()); d = (site / 'runtime-lock.json').read_bytes()
r['files']['runtime-lock.json'] = {'bytes': len(d), 'sha256': hashlib.sha256(d).hexdigest()}
(site / 'release.json').write_text(json.dumps(r, ensure_ascii=False, separators=(',', ':')) + '\n')
