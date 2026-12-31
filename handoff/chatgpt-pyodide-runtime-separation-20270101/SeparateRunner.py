"""Build a separate runner candidate from the pinned common runner."""
import argparse
import ast
import hashlib
from pathlib import Path

SOURCE_SHA256 = "e67627bd08b60204549bfdb1fd5a8d1f1ef54f1e1df832b1a44b642431e56994"


def separate(raw):
    if hashlib.sha256(raw).hexdigest() != SOURCE_SHA256:
        raise ValueError("Fixed common runner differs from the reviewed original")
    source = raw.decode("utf-8")
    classes = [n for n in ast.parse(source).body if isinstance(n, ast.ClassDef) and n.name == "Model"]
    model, = classes
    init, = [n for n in model.body if isinstance(n, ast.FunctionDef) and n.name == "__init__"]
    start, = [i for i, node in enumerate(init.body)
              if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "manifest" for t in node.targets)]
    mapping, loop = init.body[start:start + 2]
    if ast.unparse(loop) != "for name, file in manifest.items():\n    self.blob(name, file)":
        raise ValueError("Unexpected audit collection contract")
    block = source.splitlines(keepends=True)
    audit = "".join(block[mapping.lineno-1:loop.end_lineno])
    replacement = "        self.collect_development_evidence()\n"
    audit_method = "\n    def collect_development_evidence(self):\n" + audit
    block[mapping.lineno-1:loop.end_lineno] = [replacement]
    block[init.lineno-1:init.lineno-1] = [audit_method + "\n"]
    candidate = "".join(block) + """

class PublicExecutionModel(Model):
    \"\"\"Explicit entry for a caller supplying a verified public asset contract.\"\"\"
    def __init__(self, repo, root, checkpoint, *, asset_root, manifest_path, manifest_sha256):
        from hashlib import sha256
        raw = manifest_path.read_bytes()
        if sha256(raw).hexdigest() != manifest_sha256:
            raise ValueError("Public release manifest digest differs")
        manifest = json.loads(raw)
        if manifest["engine"] != "d8ccf8cd3cff2e7d2cd74a2b1fa9724e8518ec74":
            raise ValueError("Public release engine differs")
        checked = {}
        asset_root = asset_root.resolve(strict=True)
        for name, entry in manifest["files"].items():
            path = (asset_root / name).resolve(strict=True)
            if not path.is_relative_to(asset_root) or not path.is_file():
                raise ValueError("Invalid public asset path")
            data = path.read_bytes()
            actual = {"bytes": len(data), "sha256": sha256(data).hexdigest()}
            if actual != entry:
                raise ValueError("Public asset integrity failure: " + name)
            checked[name] = actual
        if not checked:
            raise ValueError("Public release has no assets")
        self.public_execution_evidence = checked
        super().__init__(repo, root, checkpoint)

    def collect_development_evidence(self):
        # The explicit public entry records only the release assets it verified.
        if not self.public_execution_evidence:
            raise ValueError("Missing public release evidence")

"""
    compile(candidate, "<separated-runner>", "exec")
    return candidate


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("original", type=Path)
    parser.add_argument("candidate", type=Path)
    args = parser.parse_args()
    with args.candidate.open("x", encoding="utf-8") as out:
        out.write(separate(args.original.read_bytes()))


if __name__ == "__main__":
    main()
