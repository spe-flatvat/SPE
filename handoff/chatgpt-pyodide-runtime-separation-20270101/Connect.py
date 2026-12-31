"""Connect the separated runner to a verified, explicitly reviewed Worker input set."""
import argparse
import hashlib
import json
from pathlib import Path

from SeparateRunner import separate

WORKER = "b29edb26a487e3613d0a1b145f7a889443c9d06b4c181808ba7e9a0a611c0346"
PARENT = "ae8ff58be5c02aa7561ee655329ebbff2cfb4c1adec6050b20102ca60d752630"


def fixed(raw, expected):
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError("Unexpected fixed source")
    return raw.decode()


def change(source, old, new):
    if source.count(old) != 1:
        raise ValueError("Unexpected fixed source anchor")
    return source.replace(old, new)


def connect_parent(raw):
    source = fixed(raw, PARENT)
    source = change(source, "class Model(integrated.Model):", "class Model(integrated.PublicExecutionModel):")
    source = change(source, "super().__init__(repo, root, checkpoint)",
        """from js import spePublicManifestDigest
                super().__init__(repo, root, checkpoint, asset_root=Path("/spe"),
                                 manifest_path=Path("/spe/public-assets.json"),
                                 manifest_sha256=str(spePublicManifestDigest))""")
    compile(source, "<public-parent>", "exec")
    return source


def connect_worker(raw):
    source = fixed(raw, WORKER)
    source = change(source, 'const [catalog, manifest, packages, adapter, experiment]',
                    'const [catalog, manifest, packages, adapter, experiment, contract]')
    source = change(source, 'SPERelease.read(release, "experiment.js")',
        '''SPERelease.read(release, "experiment.js"),
      SPERelease.read(release, "public-assets.json")''')
    source = change(source, '    const script = URL.createObjectURL',
        '''    const publicAssets = JSON.parse(new TextDecoder().decode(contract));
    if (catalog.cases.length !== 1 || data.caseId !== "G0_CP_FINAL50_SQ" ||
        publicAssets.engine !== release.engine ||
        Object.keys(publicAssets.files).length !== manifest.files.length ||
        manifest.files.some(([path, bytes, sha256]) => {
          const asset = publicAssets.files[path];
          return !asset || asset.bytes !== bytes || asset.sha256 !== sha256 ||
                 release.inputPayloads[sha256] !== bytes;
        })) throw Error("Public assets differ from the verified mount contract");
    const script = URL.createObjectURL''')
    return change(source, '    py.FS.writeFile("/spe/Browser.py"',
        '''    py.FS.writeFile("/spe/public-assets.json", new Uint8Array(contract));
    self.spePublicManifestDigest = release.files["public-assets.json"].sha256;
    py.FS.writeFile("/spe/Browser.py"''')


def contract_for(manifest):
    """Serialize a reviewed mount table. This function does not select or approve inputs."""
    entries = {}
    for name, size, digest in manifest["files"]:
        path = Path(name)
        if (path.is_absolute() or ".." in path.parts or str(path) != name or
            name in entries or name in {"Browser.py", "launch.json", "public-assets.json"} or
            any(ord(c) < 32 for c in name)):
            raise ValueError("Invalid or duplicate public mount path")
        entries[name] = {"bytes": size, "sha256": digest}
    return json.dumps({"engine":manifest["engine"],"files":entries}, sort_keys=True)+"\n"


def main():
    parser = argparse.ArgumentParser()
    for name in ("worker", "common", "parent", "target"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    generated = {
        "worker.js": connect_worker(args.worker.read_bytes()),
        "CommonRunner.candidate.py": separate(args.common.read_bytes()),
        "DerivedRunner.candidate.py": connect_parent(args.parent.read_bytes()),
    }
    args.target.mkdir()
    for name, source in generated.items():
        (args.target / name).write_text(source, encoding="utf-8")


if __name__ == "__main__":
    main()
