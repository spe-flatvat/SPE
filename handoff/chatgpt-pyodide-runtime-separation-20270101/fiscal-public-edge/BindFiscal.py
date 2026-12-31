"""Bind the fixed separated SQ fiscal runner to the public ledger code ABI."""
from hashlib import sha256
from pathlib import Path
import sys

CANDIDATE_SHA = "c69f6848c8f9bc48d40ad49da2a33fa922c126bcbe2bb03b8f6b44a49f13cd94"
CODE_SHA = "b39252ba0eb4e51faccf1496eaec77953053629abfa8b2101a4eba71e6345472"

def bind(candidate):
    if sha256(candidate).hexdigest() != CANDIDATE_SHA:
        raise ValueError("Wrong fixed separated fiscal runner")
    code = candidate.decode()
    start = code.index('    spec = importlib.util.spec_from_file_location("sq_prior_fiscal_runtime"')
    end = code.index("    gfs, bridge = read_gfs(src)", start)
    loader = f"""
def load_public_fiscal_code():
    import types
    path = Path("/spe/public-code/fiscal-kernel.py")
    raw = path.read_bytes()
    if len(raw) != 7640 or hashlib.sha256(raw).hexdigest() != "{CODE_SHA}":
        raise ValueError("Fixed public fiscal code identity differs")
    name = "sq_prior_fiscal_runtime"
    module = types.ModuleType(name)
    module.__file__ = str(path)
    sys.modules[name] = module
    try:
        exec(compile(raw, str(path), "exec"), module.__dict__)
    except BaseException:
        sys.modules.pop(name, None)
        raise
    return module

"""
    code = code[:start] + "    rt = load_public_fiscal_code()\n" + code[end:]
    insert = code.index("\ndef run(root, out):")
    result = code[:insert] + loader + code[insert:]
    compile(result, "<bound-fiscal-runner>", "exec")
    return result

if __name__ == "__main__":
    print(bind(Path(sys.argv[1]).read_bytes()), end="")
