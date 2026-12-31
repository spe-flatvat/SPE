"""Test the separated runner's evidence boundary without economic execution."""
import ast
import hashlib
import json
import sys
import tempfile
from pathlib import Path

from SeparateRunner import separate

source = Path(sys.argv[1]).read_bytes()
candidate = ast.parse(separate(source))
model = next(n for n in candidate.body if isinstance(n, ast.ClassDef) and n.name == "Model")
public = next(n for n in candidate.body if isinstance(n, ast.ClassDef) and n.name == "PublicExecutionModel")
audit = next(n for n in model.body if getattr(n, "name", None) == "collect_development_evidence")
module = ast.parse("""class Model:
    def __init__(self, *args):
        self.collect_development_evidence()
""")
module.body[0].body.append(audit)
module.body.append(public)
ns = {"json": json}
exec(compile(module, "<evidence-contract>", "exec"), ns)
seen = []
ns["Model"].blob = lambda _, name, file: seen.append((name,file))
ns["Model"](None,None,None)
assert len(seen) == 15
def missing(*args):
    raise FileNotFoundError
ns["Model"].blob = missing
try:
    ns["Model"](None,None,None)
except FileNotFoundError:
    pass
else:
    raise AssertionError("Audit missing input was accepted")
with tempfile.TemporaryDirectory() as folder:
    root = Path(folder)
    asset = root / "model.csv"
    asset.write_bytes(b"test")
    manifest = root / "release.json"
    manifest.write_text(json.dumps({"engine":"d8ccf8cd3cff2e7d2cd74a2b1fa9724e8518ec74","files":{"model.csv":{"bytes":4,"sha256":hashlib.sha256(b"test").hexdigest()}}}))
    def start(pin):
        return ns["PublicExecutionModel"](None,None,None,asset_root=root,manifest_path=manifest,manifest_sha256=pin)
    pin = hashlib.sha256(manifest.read_bytes()).hexdigest()
    assert list(start(pin).public_execution_evidence) == ["model.csv"]
    def reject(pin, expected):
        try:
            start(pin)
        except expected:
            return
        raise AssertionError("Invalid public asset contract was accepted")
    reject("0"*64, ValueError)
    asset.write_bytes(b"fail")
    reject(pin, ValueError)
    asset.unlink()
    reject(pin, FileNotFoundError)
print("PASS: 15 audit reads, audit missing input stops; public receipt, mixed pin, corrupt and missing asset checks")
