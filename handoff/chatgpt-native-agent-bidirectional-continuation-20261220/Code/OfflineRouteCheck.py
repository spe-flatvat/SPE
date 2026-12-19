"""Check that the scoped patch emits the exact existing M21 OFF runner."""
import argparse
from pathlib import Path
import os
import sys
from tempfile import TemporaryDirectory

from StageHook import prepare


def main(engine, cache):
    sys.path.insert(0,str(engine))
    import Run as original
    settings=original.configure(cache)[original.IMPROVED]
    settings=dict(settings,id=original.IMPROVED)
    with TemporaryDirectory() as area:
        root=Path(area)
        prepare(engine,root/"staged")
        patched=dict(vars(original))
        source=root/"staged/Run.py"
        exec(compile(source.read_text(),str(source),"exec"),patched)
        first=root/"before"
        second=root/"after"
        first.mkdir()
        second.mkdir()
        os.environ["SPE_AGENT_MODE"]="OFF"
        args=("C_NEGATIVE_M05",("BACKGROUND",),settings,cache)
        a=original.runner(*args,first).read_bytes()
        b=patched["runner"](*args,second).read_bytes()
        assert a==b
        os.environ["SPE_AGENT_MODE"]="ON"
        c=patched["runner"](*args,second).read_bytes()
        assert c!=b and b"stage_common_dispatch" in c
        import hashlib
        print("OFF scoped native engine emitted byte-identical entry",len(a),hashlib.sha256(a).hexdigest())
        print("Explicit ON emitted scoped dispatch hook")


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine",type=lambda v:Path(v).resolve(),required=True)
    parser.add_argument("--cache",type=lambda v:Path(v).resolve(),required=True)
    args=parser.parse_args()
    main(args.engine,args.cache)
