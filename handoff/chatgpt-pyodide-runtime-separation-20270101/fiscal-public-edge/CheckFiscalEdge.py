"""Run the candidate loader with the real fixed ledger and corrupted bytes."""
import ast
import hashlib
from pathlib import Path
import sys

from BindFiscal import bind

tree = ast.parse(bind(Path(sys.argv[1]).read_bytes()))
node = next(n for n in tree.body if isinstance(n, ast.FunctionDef)
            and n.name == "load_public_fiscal_code")
source = Path(__file__).with_name("assets") / "fiscal-kernel.py"
namespace = {"Path":lambda _:source, "hashlib":hashlib, "sys":sys}
exec(compile(ast.Module(body=[node],type_ignores=[]),"<edge-test>","exec"),namespace)
module = namespace["load_public_fiscal_code"]()
assert module.total(1,2)==3 and module.total(1,None) is None
assert module.SECTORS == ("CENTRAL","LOCAL","SOCIAL_SECURITY")
class Damaged:
    def read_bytes(self):
        return b"damaged"
namespace["Path"] = lambda _:Damaged()
try:
    namespace["load_public_fiscal_code"]()
except ValueError:
    pass
else:
    raise AssertionError("Corrupt fiscal ledger was accepted")
print("PASS: actual fiscal module import and bad-code fail-closed")
