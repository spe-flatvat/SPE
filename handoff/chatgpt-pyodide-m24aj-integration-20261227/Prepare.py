"""Build the read-only input catalog from a verified M22/M24aj workspace."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess


def prepare(root, config, output):
    here = Path(__file__).resolve().parent
    catalog = here / 'Input_Catalog.json'
    expected = json.loads(catalog.read_text()) if catalog.exists() else None
    inputs = output / 'inputs'
    inputs.mkdir(exist_ok=False)
    records = []

    def add(name, source=None, blob=None):
        path = inputs / name
        path.parent.mkdir(parents=True, exist_ok=True)
        if blob is not None:
            path.write_bytes(blob)
        else:
            path.symlink_to(source.resolve())
        with path.open('rb') as stream:
            digest = hashlib.file_digest(stream, 'sha256').hexdigest()
        records.append([name, path.stat().st_size, digest])

    def add_fixed_blob(spec):
        pin, name = spec.split(':', 1)
        data = subprocess.check_output(['git', '-C', str(root/'fiscal-source.git'),
                                        'cat-file', 'blob', spec])
        add(f'git-blobs/{pin}/{name}', blob=data)

    if expected is not None:
        for name, size, digest in expected['files']:
            source = Path(name)
            if source.parts[0] == 'git-blobs':
                add_fixed_blob(source.parts[1]+':'+str(Path(*source.parts[2:])))
            elif source.parts[0] == 'config':
                add(name, config/source.name)
            else:
                add(name, root/source)
            if records[-1] != [name, size, digest]:
                raise ValueError(f'Fixed input differs: {name}')
    else:
        for folder in ('workspace', 'stages', 'source', 'inputs', 'Code'):
            for path in sorted((root / folder).rglob('*')):
                if path.is_file() and '.git' not in path.parts and path.suffix != '.pyc':
                    add(str(path.relative_to(root)), path)
        for path in sorted(config.glob('*.csv')):
            add('config/' + path.name, path)
        for spec in (here/'Git_Inputs.txt').read_text().splitlines():
            add_fixed_blob(spec)

    links = [['handoff', 'source/handoff'],
             ['cb', 'handoff/chatgpt-central-bank-income-remittance-native-integration-20261220']]
    (output/'inputs.json').write_text(json.dumps(dict(files=sorted(records), links=links),
                                                 separators=(',', ':'))+'\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('root', 'config', 'output'):
        parser.add_argument(name, type=lambda value: Path(value).resolve())
    args = parser.parse_args()
    prepare(args.root, args.config, args.output)
