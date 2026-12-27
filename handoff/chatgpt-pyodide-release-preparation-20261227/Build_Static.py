"""Build conventional same-origin static assets without running a simulation."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent


def identity(data):
    return len(data), hashlib.sha256(data).hexdigest()


def git_blob(repo, ref):
    return subprocess.check_output(['git','-C',str(repo),'cat-file','blob',ref])


def prepare(root, config, kit, stage):
    catalog = (kit/'Input_Catalog.json').read_bytes()
    repo = root/'fiscal-source.git'
    recovered=[]
    for name,size,sha in json.loads(catalog)['files']:
        relative=Path(name)
        expected=(size,sha)
        if relative.parts[0]=='git-blobs':
            data=git_blob(repo,relative.parts[1]+':'+str(Path(*relative.parts[2:])))
        else:
            source = config/relative.name if relative.parts[0]=='config' else root/relative
            if source.is_file():
                data=source.read_bytes()
            elif relative.parts[:3]==('workspace','runtime','cache') and len(relative.parts)>=4:
                pin=relative.parts[3]
                if len(relative.parts)==4 and re.fullmatch(r'[0-9a-f]{40}\.commit',pin):
                    subprocess.run(['git','-C',str(repo),'cat-file','-e',pin[:-7]+'^{commit}'],check=True)
                    data=b''
                    ref=pin[:-7]+'^{commit}'
                elif len(relative.parts)>4 and re.fullmatch(r'[0-9a-f]{40}',pin):
                    ref=pin+':'+str(Path(*relative.parts[4:]))
                    try:
                        data=git_blob(repo,ref)
                    except subprocess.CalledProcessError as error:
                        raise FileNotFoundError(f'{name}: locked Git source {ref} unavailable') from error
                else:
                    raise FileNotFoundError(name)
                recovered.append({'path':name,'source':ref,'bytes':size,'sha256':sha})
            else:
                raise FileNotFoundError(name)
        if identity(data)!=expected:
            raise ValueError(f'Fixed size/SHA-256 mismatch: {name}')
        dest=stage/'inputs'/relative
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes(data)
    (stage/'inputs.json').write_bytes(catalog)
    (stage/'Asset_Recovery.json').write_text(json.dumps(recovered,indent=2)+'\n')


def build(root,config,kit,output,runtime=None):
    if output.exists() or output.is_symlink():
        raise FileExistsError(output)
    pins=json.loads((HERE/'Compatibility.json').read_text())
    for name,digest in pins['prior_files'].items():
        if hashlib.sha256((kit/name).read_bytes()).hexdigest()!=digest:
            raise ValueError(f'Incompatible prior asset: {name}')
    if any(json.loads(path.read_text())['engine']!=pins['engine']
           for path in (kit/'cases.json',HERE/'Standards.json')):
        raise ValueError('Case catalog or standards use a different fixed engine')
    output.parent.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(prefix='.spe-build-',dir=output.parent) as scratch:
        stage=Path(scratch)/'site'
        stage.mkdir()
        (stage/'.nojekyll').touch()
        for name in ('packages.json','cases.json'):
            shutil.copyfile(kit/name,stage/name)
        shutil.copytree(kit/'specs',stage/'specs')
        for name in ('Browser.py','Simulate_Guide.html','Simulate_Source_Guide.html','index.html','style.css','app.js','worker.js','experiment.js','Standards.json'):
            shutil.copyfile(HERE/name,stage/name)
        prepare(root,config,kit,stage)
        if runtime is None:
            subprocess.run([sys.executable,str(kit/'Fetch_Runtime.py'),str(stage)],check=True)
        else:
            for spec in json.loads((kit/'Runtime_Assets.json').read_text()):
                if spec['kind']=='browser':
                    continue
                data=(runtime/spec['path']).read_bytes()
                if identity(data)!=(spec['bytes'],spec['sha256']):
                    raise ValueError(f"Runtime integrity: {spec['path']}")
                path=stage/spec['path']
                path.parent.mkdir(parents=True,exist_ok=True)
                path.write_bytes(data)
        if output.exists() or output.is_symlink():
            raise FileExistsError(output)
        stage.rename(output)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('root','config','kit','output'):
        p.add_argument(name,type=lambda value:Path(value).resolve())
    p.add_argument('--runtime-source',type=lambda value:Path(value).resolve())
    a=p.parse_args()
    build(a.root,a.config,a.kit,a.output,a.runtime_source)
