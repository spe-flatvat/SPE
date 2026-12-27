"""Assemble the same-origin static site from a checked, fixed SPE workspace."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys

from Prepare import prepare


def build(root, config, output, runtime_source=None):
    here = Path(__file__).resolve().parent
    output.mkdir(parents=True, exist_ok=False)
    (output/'.nojekyll').touch()
    originals = ('index.html', 'style.css', 'app.js', 'worker.js',
                 'Browser.py', 'packages.json', 'cases.json')
    for name in originals:
        shutil.copyfile(here/name, output/name)
    shutil.copytree(here/'specs', output/'specs')
    prepare(root, config, output)
    for file in (output/'inputs').rglob('*'):
        if file.is_symlink():
            source = file.resolve(strict=True)
            file.unlink()
            shutil.copyfile(source, file)
    if runtime_source is None:
        subprocess.run([sys.executable, str(here/'Fetch_Runtime.py'), str(output)], check=True)
    else:
        for spec in json.loads((here/'Runtime_Assets.json').read_text()):
            if spec['kind'] == 'browser':
                continue
            src = runtime_source/spec['path']
            dst = output/spec['path']
            dst.parent.mkdir(parents=True, exist_ok=True)
            with src.open('rb') as file:
                digest = hashlib.file_digest(file,'sha256').hexdigest()
            if (src.stat().st_size,digest) != (spec['bytes'],spec['sha256']):
                raise ValueError(f"Runtime asset differs: {spec['path']}")
            shutil.copyfile(src,dst)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('root', 'config', 'output'):
        p.add_argument(name, type=lambda path: Path(path).resolve())
    p.add_argument('--runtime-source',type=lambda path: Path(path).resolve())
    args = p.parse_args()
    build(args.root, args.config, args.output, args.runtime_source)
