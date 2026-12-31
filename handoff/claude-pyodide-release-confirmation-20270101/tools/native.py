"""Run one case from the public assets with native CPython (diagnosis only).
usage: native.py <public simulate dir> <case> <new work dir>
Public files and settings are used byte-for-byte; /spe is a symbolic link to the work dir and only the adapter's ROOT names the real path."""
import json, os, subprocess, sys
from pathlib import Path
pub, case, root = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3]).resolve()
root.mkdir(parents=True, exist_ok=False)
derived = json.loads((pub / 'derived.json').read_text())['files']
names = list(json.loads((pub / 'public-assets.json').read_text())['files'])
data = {n: (pub / ('derived' if n in derived else 'sources') / n.removeprefix('git-blobs/')).read_bytes() for n in names}
def write(rel, b):
    p = root / rel; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(b)
for n, b in data.items(): write(n, b)
layout = json.loads((pub / 'layout.json').read_text())
for a, b in layout['copies']:
    for n in names:
        if (n.startswith(a) if a.endswith('/') else n == a): write(b + n[len(a):] if a.endswith('/') else b, data[n])
for name, target in layout['links']: (root / name).symlink_to(target)
write('public-assets.json', (pub / 'public-assets.json').read_bytes())
# The page hands the ledger digest to Python through the browser's `js` module; supply the same value.
import hashlib
write('js.py', f"spePublicManifestDigest = {hashlib.sha256((pub / 'public-assets.json').read_bytes()).hexdigest()!r}\n".encode())
spec = next(c['spec'] for c in json.loads((pub / 'cases.json').read_text())['cases'] if c['id'] == case)
write('launch.json', (pub / spec).read_bytes())
virtual = Path('/spe')
assert virtual.is_symlink() or not virtual.exists()
if virtual.is_symlink(): virtual.unlink()
virtual.symlink_to(root)
adapter = (pub / 'Browser.py').read_text()
assert adapter.count("ROOT = Path('/spe')") == 1
assert adapter.count('str(p.relative_to(ROOT))') == 1
adapter = adapter.replace('str(p.relative_to(ROOT))', 'str(p.resolve().relative_to(ROOT))')  # output listing only
write('Browser.py', adapter.replace("ROOT = Path('/spe')", f'ROOT = Path({str(root)!r})').encode())
code = f"import sys, json; sys.dont_write_bytecode = True; sys.path.insert(0, {str(root)!r}); from Browser import run; open({str(root / 'result.json')!r}, 'w').write(json.dumps(run()))"
env = {**os.environ, 'OPENBLAS_NUM_THREADS': '1', 'OMP_NUM_THREADS': '1', 'MKL_NUM_THREADS': '1', 'PYTHONDONTWRITEBYTECODE': '1'}
subprocess.run([sys.executable, '-I', '-B', '-c', code], env=env, check=True, stdout=open(str(root) + '.log', 'w'), stderr=subprocess.STDOUT)
r = json.loads((root / 'result.json').read_text())
print(case, 'exit', r['returncode'], 'complete', r['complete'], 'stop', r['stop'], 'err', r['error'], 'sec', round(r['seconds']), 'files', len(r['files']))
