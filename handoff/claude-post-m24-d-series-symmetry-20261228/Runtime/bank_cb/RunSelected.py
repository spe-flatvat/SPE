"""Select the M21 SQ route and attach its opt-in staging hook."""
import os
from pathlib import Path
import sys

route, engine, staging, runtime, fixed, out = map(Path, sys.argv[1:])
source = route.read_text()
source = source.replace("RISKS=('BACKGROUND','TAIWAN','NANKAI','COMPOUND')",
                        "RISKS=('BACKGROUND',)")
anchor = "    original_runner=engine.runner"
assert source.count(anchor) == 1
source = source.replace(anchor, """    patched = Path(__import__('os').environ['SPE_AGENT_STAGING']) / "Run.py"
    port = dict(vars(engine))
    exec(compile(patched.read_text(), str(patched), "exec"), port)
    original_runner=port["runner"]""")
os.environ["SPE_AGENT_STAGING"] = str(staging)
sys.argv = [str(route),"--engine",str(engine),"--cache",str(runtime/"cache"),
            "--trees",str(runtime/"trees"),"--fixed",str(fixed),"--work",str(out/"job"),
            "--route",os.environ.get("SPE_AC_ROUTE","C_NEGATIVE_M05")]
exec(compile(source,str(route),"exec"),{"__file__":str(route),"__name__":"__main__"})
