"""Populate the fixed-byte cache from a local full clone (raw.githubusercontent is not reachable here).
Same commit/path bytes as the fixed URLs; Fetch.py itself is used unmodified (its curl call is replaced by git show)."""
import sys, subprocess, pathlib
sys.path.insert(0, sys.argv[1])
import Fetch
REPO = sys.argv[2]
real = subprocess.check_output
def fake(cmd, *a, **k):
    if cmd[0] == "curl":
        url = cmd[-1].split("/spe-flatvat/SPE/")[1]
        commit, path = url.split("/", 1)
        return real(["git", "-C", REPO, "show", f"{commit}:{path}"])
    return real(cmd, *a, **k)
Fetch.subprocess.check_output = fake
root = pathlib.Path(sys.argv[3]).resolve()
Fetch.prepare(root)
Fetch.fetch(root, "a590a95ce94869bcc0b5464014f6e32b1f08e4df", "handoff/rp024-b11-2-capital-sensitivity-20261217/Cases.json")
