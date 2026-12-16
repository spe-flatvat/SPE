#!/usr/bin/env python3
# Diagnostic shim: pass everything to real git, except that the fixed legacy risk-price source
# (compound-risk-addon Run.py at its pinned Commit) is returned with one constant replaced (env DIAG_PI).
import os, subprocess, sys
a = sys.argv[1:]
NEEDLE = b"prices[-1]*(1.02+("
KEY = "e6419dff732f978af58eb4f2573fecd13c6c075b:handoff/chatgpt-compound-risk-addon-20261206/Run.py"
if "cat-file" in a and "blob" in a and a[-1] == KEY and os.environ.get("DIAG_PI"):
    data = subprocess.check_output(["/usr/bin/git"] + a)
    assert data.count(NEEDLE) == 1
    out = data.replace(NEEDLE, b"prices[-1]*(" + repr(1 + float(os.environ["DIAG_PI"])).encode() + b"+(")
    with open(os.environ.get("DIAG_LOG", "/tmp/shim.log"), "a") as f: f.write("PATCHED %s\n" % os.environ["DIAG_PI"])
    sys.stdout.buffer.write(out); sys.exit(0)
os.execv("/usr/bin/git", ["git"] + a)
