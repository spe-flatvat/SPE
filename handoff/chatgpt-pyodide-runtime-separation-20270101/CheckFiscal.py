"""Exercise the public fiscal input provider with controlled input bytes."""
import ast
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
from unittest.mock import patch

from SeparateFiscal import build

raw = Path(sys.argv[1]).read_bytes()
tree = ast.parse(build(raw))
original = ast.parse(raw)
def cls(module, name):
    return next(node for node in module.body
                if isinstance(node, ast.ClassDef) and node.name == name)
audit = cls(original, "Inputs")
assert ast.dump(audit) == ast.dump(cls(tree, "Inputs"))
contract = cls(tree, "PublicCalculationInputs")
with tempfile.TemporaryDirectory() as folder:
    path = Path(folder)/"public-assets.json"
    data = b"fixed fiscal input"
    pin = "fixed"
    evidence = {"bytes":len(data), "sha256":hashlib.sha256(data).hexdigest()}
    path.write_text(json.dumps({"engine":"d8ccf8cd3cff2e7d2cd74a2b1fa9724e8518ec74",
                               "files":{"git-blobs/fixed/input.csv":evidence}}))
    js = SimpleNamespace(spePublicManifestDigest=hashlib.sha256(path.read_bytes()).hexdigest())
    with patch.dict(sys.modules, {"js":js}):
        namespace = {"Path":lambda _: path, "hashlib":hashlib, "json":json,
                     "Counter":Counter, "subprocess":SimpleNamespace(check_output=lambda _:data)}
        exec(compile(ast.Module(body=[audit, contract], type_ignores=[]), "<contract>", "exec"),namespace)
        reader = namespace["PublicCalculationInputs"](folder)
        assert reader.raw(pin,"input.csv") == data
        for name, payload in (("not-listed.csv",data),("input.csv",b"changed")):
            namespace["subprocess"].check_output = lambda _, v=payload:v
            try:
                reader.raw(pin,name)
            except ValueError:
                pass
            else:
                raise AssertionError("Invalid fiscal input accepted")
print("PASS: identical audit input provider, verified asset bytes, undeclared and corrupt reads fail closed")
