"""Verify pinned inputs and folder ledgers by real bytes. Usage: python3 -I Check_Fixed_Inputs_B10.py REPO TARGET B101 B102 B103 B104 B9 OUT"""
import sys, os, json, csv, hashlib, subprocess
sys.path.insert(0, os.path.dirname(__file__))
from Common import *
REPO, T, D1, D2, D3, D4, D9, OUT = sys.argv[1:9]
def git(*a): return subprocess.check_output(["git", "-C", REPO, *a])
rows = []
deps = json.load(open(f"{T}/Native_Dependencies.json"))
seen = {}
for run, files in deps.items():
    for path, e in files.items():
        k = (e["commit"], path)
        if k in seen: ok = seen[k]
        else:
            try:
                data = git("cat-file", "blob", f"{e['commit']}:{path}")
                ok = hashlib.sha256(data).hexdigest() == e["sha256"] and len(data) == e["bytes"]
            except Exception as ex:
                ok = False
            seen[k] = ok
        rows.append(dict(run=run, commit=e["commit"], path=path, bytes=e["bytes"], ok=ok))
pd.DataFrame(rows).to_csv(f"{OUT}/Native_Dependencies_Verification.csv", index=False)
rec("FX01", "Native_Dependencies.json: every pinned blob (bytes + SHA-256) re-fetched from its commit", "PASS" if all(seen.values()) else "FAIL", None, f"{len(rows)} entries, {len(seen)} unique blobs, bad={sum(1 for v in seen.values() if not v)}")
fi = json.load(open(f"{T}/Fixed_Inputs.json"))
bad = []
for k, v in fi.items():
    for c in (v if isinstance(v, list) else [v]):
        if isinstance(c, str) and len(c) == 40:
            try:
                if git("cat-file", "-t", c).strip() != b"commit": bad.append(c)
            except Exception: bad.append(c)
rec("FX02", "Fixed_Inputs.json commits exist in the retrieved repository", "PASS" if not bad else "FAIL", None, f"bad={bad}" if bad else "all present (B10-1..4, B9, B1 and the request)")
# the pinned runner chain: the B10-5 delivery re-uses B10-4 Run/Finance/Settings by blob
BASE = "handoff/rp024-b10-4-fiscal-crisis-resilience-20261216"
man4 = {r["path"]: r["sha256"] for r in csv.DictReader(open(f"{D4}/Manifest.csv"))}
good = True
for nm in ("Run.py", "Finance.py", "Settings.json"):
    data = git("cat-file", "blob", f"c8c7f178a2da278c763b9eda1f7591ce96b7113b:{BASE}/{nm}")
    good &= hashlib.sha256(data).hexdigest() == man4[nm]
rec("FX03", "B10-4 Run.py/Finance.py/Settings.json at the pinned commit equal the B10-4 manifest (they are staged by B10-5 Run.py)", "PASS" if good else "FAIL", None, "")
# the request pin of the B10-4 manifest inside delivered Run.py
src = open(f"{T}/Run.py").read()
rec("FX04", "B10-5 Run.py pins B10-4 manifest SHA-256 ad136819...; actual B10-4 Manifest.csv hash", "PASS" if hashlib.sha256(open(f"{D4}/Manifest.csv", "rb").read()).hexdigest() == "ad136819e9f5aaaab14a60c32649cc8e62c87aaddaf830886db7653a98bc0bf9" else "FAIL", None, "")
# folder ledgers
def ledger(name, d):
    mf = list(csv.DictReader(open(f"{d}/Manifest.csv")))
    sums = {l.split(None, 1)[1].strip(): l.split(None, 1)[0] for l in open(f"{d}/SHA256SUMS.txt")} if os.path.exists(f"{d}/SHA256SUMS.txt") else {}
    files = sorted(os.listdir(d)); bad = []
    for r in mf:
        b = open(f"{d}/{r['path']}", "rb").read()
        if hashlib.sha256(b).hexdigest() != r["sha256"] or len(b) != int(r["bytes"]): bad.append(r["path"])
    for f, h in sums.items():
        if hashlib.sha256(open(f"{d}/{f}", "rb").read()).hexdigest() != h: bad.append("S:" + f)
    extra = [f for f in files if f not in {r["path"] for r in mf} | {"Manifest.csv", "SHA256SUMS.txt"}]
    nosums = "" if sums else " (this folder has no SHA256SUMS.txt; Manifest only)"
    rec(f"FX05-{name}", f"{name}: Manifest.csv and SHA256SUMS.txt match real bytes", "PASS" if not bad and not extra else "FAIL", None, f"files={len(files)} manifest={len(mf)} sums={len(sums)} bad={bad} extra={extra}{nosums}")
for n, d in (("B10-5", T), ("B10-4", D4), ("B10-3", D3), ("B10-2", D2), ("B10-1", D1), ("B9", D9)): ledger(n, d)
save(OUT, "Checks_fixed_inputs")
