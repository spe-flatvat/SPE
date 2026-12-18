"""F1 part 1: custody of the F1 limited-fix delivery, pinned commits, static review of the patch (no delivered code is imported).
Usage: Check_F1_part1.py REPO F_DIR ENGINE_DIR DIAG_DIR OUT"""
import sys, os, re, csv, hashlib, subprocess, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from Common import *
REPO, F, ENG, DIAG, OUT = sys.argv[1:6]
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
git = lambda *a: subprocess.run(["/usr/bin/git", "-C", REPO, *a], capture_output=True, text=True)
PINS = dict(request="dfeb98d9c6eea50d9430651fdb302a8873233b09", f1fix="876c7e14d3b57adda141117e413edaa4f004bf22", fixreq="a677b11a15b614657370b1fc644fb535cc881761",
            diag="7d3ff905d08bf3d4d4d97d742b25802bc0a3558f", b114="3357cf16337a575635fbfd8dbcb4204b20fb874e", claude_b11="fd12536c2b0c62aec205c057358f58bfeb3e8e67",
            b103="2d4a70abcfcff916b1980c7176d4e1358d06f061", b105="e841d10f4fe7cec66b3bd996be29101a9c3ab445")
for k, v in PINS.items():
    rec(f"C01-{k}", f"pinned commit exists: {k}", "PASS" if git("cat-file", "-t", v).stdout.strip() == "commit" else "FAIL", None, v[:12])
# C02 Manifest / SHA256SUMS against real bytes
files = sorted(os.path.relpath(os.path.join(d, f), F) for d, _, fs in os.walk(F) for f in fs)
rec("C02", "delivered file count", "PASS" if len(files) == 49 else "FAIL", None, f"{len(files)} files (expected 49)")
man = list(csv.DictReader(open(f"{F}/Manifest.csv")))
bad = [r["path"] for r in man if not os.path.exists(f"{F}/{r['path']}") or os.path.getsize(f"{F}/{r['path']}") != int(r["bytes"]) or sha(f"{F}/{r['path']}") != r["sha256"]]
rec("C03", "Manifest.csv rows equal real bytes (size, SHA-256)", "PASS" if not bad else "FAIL", None, f"rows={len(man)} bad={bad[:3]}")
sums = [l.split("  ", 1) for l in open(f"{F}/SHA256SUMS.txt").read().splitlines()]
badS = [p for h, p in sums if not os.path.exists(f"{F}/{p}") or sha(f"{F}/{p}") != h]
rec("C04", "SHA256SUMS.txt lines equal real SHA-256", "PASS" if not badS else "FAIL", None, f"lines={len(sums)} bad={badS[:3]}")
listed = {r["path"] for r in man}; listedS = {p for _, p in sums}
rec("C05", "self-reference: Manifest lists neither ledger; SHA256SUMS lists Manifest and not itself", "PASS" if ("Manifest.csv" not in listed and "SHA256SUMS.txt" not in listed and "Manifest.csv" in listedS and "SHA256SUMS.txt" not in listedS) else "FAIL", None, f"manifest={len(listed)} sums={len(listedS)}; all 49 covered={set(files) == listed | {'Manifest.csv','SHA256SUMS.txt'}}")
# the delivered folder equals the pinned git tree
tree = git("ls-tree", "-r", "--name-only", PINS["f1fix"], "handoff/rp024-b11-f1-limited-fix-20261218").stdout.split("\n")
rec("C06", "extracted F1 folder equals the pinned git tree (file set)", "PASS" if {t.split("/", 2)[2] for t in tree if t} == set(files) else "FAIL", None, f"git files={len([t for t in tree if t])}")
# diagnosis folder ledgers
dman = list(csv.DictReader(open(f"{DIAG}/Manifest.csv")))
dbad = [r["path"] for r in dman if sha(f"{DIAG}/{r['path']}") != r["sha256"] or os.path.getsize(f"{DIAG}/{r['path']}") != int(r["bytes"])]
rec("C07", "causal-diagnosis folder Manifest equals real bytes (reused evidence, same pinned commit)", "PASS" if not dbad else "FAIL", None, f"rows={len(dman)} bad={dbad[:3]}")
# Run_F1.py expected hashes vs pristine B11-4 engine files
src = open(f"{F}/Run_F1.py").read()
for name in ("Run.py", "Fetch.py", "Allocation.py", "git"):
    m = re.search(rf'"{re.escape(name)}": "([0-9a-f]{{64}})"', src)
    rec(f"C08-{name}", f"Run_F1.py expected hash of engine {name} equals pristine B11-4 file", "PASS" if m and m.group(1) == sha(f"{ENG}/{name}") else "FAIL", None, "")
# B11-4 engine itself equals the pinned commit
eb = git("ls-tree", "-r", PINS["b114"], "handoff/rp024-b11-4-integrated-full-series-20261218").stdout.split("\n")
rec("C09", "engine folder file count equals pinned B11-4 tree (202)", "PASS" if len([x for x in eb if x]) == 202 else "FAIL", None, "")
# ---------------- static patch review (S) ----------------
B103 = "handoff/rp024-b10-3-price-nominal-real-dynamics-20261216"
G = git("show", f"{PINS['b103']}:{B103}/Growth.py").stdout; C = git("show", f"{PINS['b103']}:{B103}/Capacity.py").stdout
OLD = "   legacy=(t.get('b5_state') or {}).get('b10_legacy_demand_core',legacy)"
rec("S01", "pre-patch line occurs exactly once in B10-3 Growth.py and inside function n3", "PASS" if G.count(OLD) == 1 and G.index("def n3(") < G.index(OLD) else "FAIL", None, f"count={G.count(OLD)}")
diff = open(f"{F}/Growth_F1.diff").read()
NEW = "   if b6_config.get('legacy_core_state'):\n    legacy=b6_core_native\n   else:\n    legacy=(t.get('b5_state') or {}).get('b10_legacy_demand_core',legacy)"
added = [l[1:] for l in diff.splitlines() if l.startswith("+") and not l.startswith("+++")]; removed = [l[1:] for l in diff.splitlines() if l.startswith("-") and not l.startswith("---")]
rec("S02", "Growth_F1.diff changes exactly one line into a 4-line conditional (original line kept as the else branch)", "PASS" if len(removed) == 1 and len(added) == 4 and "\n".join(added) == NEW and removed[0] == OLD else "FAIL", None, f"removed={len(removed)} added={len(added)}")
# n3 branch is the only function containing the pre-patch text; sq / f paths use other functions
funcs = [m.group(1) for m in re.finditer(r"^def (\w+)\(", G, re.M)]
pos = G.index(OLD); owner = [f for f in funcs if G.index(f"def {f}(") < pos][-1]
rec("S03", "the patched line belongs to function n3 (N3-only hook); other policy functions untouched", "PASS" if owner == "n3" else "FAIL", None, f"owner={owner}; functions={funcs}")
# Capacity.py: b6_core_native saved before the labor correction; correction multiplies coreY after saving
i0 = C.index("  b6_core_native,b6_labor_native=t['coreY'],t['labor']"); i1 = C.index("  if b6_config:\n   t=dict(t,coreY=t['coreY']*b6_factor**par['labor_response']", i0)
ln = C[:i0].count("\n") + 1
rec("S04", "Capacity.py saves b6_core_native BEFORE applying the labor correction (coreY x b6_factor^labor_response)", "PASS" if i0 < i1 and 100 <= ln <= 110 else "FAIL", None, f"save at line {ln}, correction follows at line {C[:i1].count(chr(10))+1}")
j = G.index("legacy=b6_core_native") if "legacy=b6_core_native" in G else -1
rec("S06", "implicit fallback remains: the else branch keeps b5_state.get('b10_legacy_demand_core', coreY) when legacy_core_state is false/absent; `b6_config.get` presumes a dict (guarded by `if production`, which requires b6_config)", "INFO", None, "no new fallback introduced for A; C unchanged")
R103 = git("show", f"{PINS['b103']}:{B103}/Run.py").stdout
rec("S07", "legacy_core_state is set only as `condition==\"A\"` (B10-3 Run.py); condition C gets False, so the new branch cannot fire for C", "PASS" if R103.count('legacy_core_state=condition=="A"') == 1 else "FAIL", None, f"occurrences={R103.count('legacy_core_state=')}")
rec("X00", "code of the delivered Run_F1.py/Compare.py is not imported by this check; only engine file hashes were compared", "INFO", None, "")
save(OUT, "Checks_F1_part1")
