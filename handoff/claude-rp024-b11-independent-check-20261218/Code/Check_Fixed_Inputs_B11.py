"""Custody of the delivered B11-4 folder and of every pinned dependency (own code). Usage: Check_Fixed_Inputs_B11.py REPO PRISTINE_T OUT
REPO = full clone (all branches); PRISTINE_T = `git archive` extraction of the B11-4 folder at the target commit."""
import sys, os, csv, json, hashlib, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from Common import rec, save
REPO, T, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
sh = lambda b: hashlib.sha256(b).hexdigest()
git = lambda *a: subprocess.check_output(["git", "-C", REPO, *a])
TARGET = "3357cf16337a575635fbfd8dbcb4204b20fb874e"; REQ = "65bc170a9baa39f576cf8883562ccac65896e51a"
files = {}
for d, _, fs in os.walk(T):
    for f in fs: files[os.path.relpath(os.path.join(d, f), T)] = os.path.join(d, f)
rec("F01", "target folder file count = 202 (git archive of the fixed commit)", "PASS" if len(files) == 202 else "FAIL", None, f"{len(files)}")
man = {r["path"]: r for r in csv.DictReader(open(f"{T}/Manifest.csv", encoding="utf-8"))}
sums = {}
for l in open(f"{T}/SHA256SUMS.txt", encoding="utf-8"):
    if l.strip(): h, p = l.rstrip("\n").split("  ", 1); sums[p] = h
bad = [p for p, r in man.items() if p not in files or sh(open(files[p], "rb").read()) != r["sha256"] or os.path.getsize(files[p]) != int(r["bytes"])]
rec("F02", "Manifest.csv: every listed file has the real SHA-256 and size", "PASS" if not bad else "FAIL", None, f"listed={len(man)} bad={bad[:3]}")
bad = [p for p, h in sums.items() if p not in files or sh(open(files[p], "rb").read()) != h]
rec("F03", "SHA256SUMS.txt: every listed file has the real SHA-256", "PASS" if not bad else "FAIL", None, f"listed={len(sums)} bad={bad[:3]}")
allf = set(files); rec("F04", "self-reference: Manifest lists neither itself nor SHA256SUMS; SHA256SUMS lists Manifest but not itself", "PASS" if ("Manifest.csv" not in man and "SHA256SUMS.txt" not in man and "Manifest.csv" in sums and "SHA256SUMS.txt" not in sums) else "FAIL", None, "")
rec("F05", "coverage: every file except the two ledgers is in Manifest; every file except SHA256SUMS is in SHA256SUMS", "PASS" if (allf - {"Manifest.csv", "SHA256SUMS.txt"}) == set(man) and (allf - {"SHA256SUMS.txt"}) == set(sums) else "FAIL", None, f"unlisted(manifest)={sorted((allf-{'Manifest.csv','SHA256SUMS.txt'})-set(man))[:3]}")
for c in (TARGET, REQ):
    try: t = git("cat-file", "-t", c).decode().strip()
    except Exception: t = "missing"
    rec(f"F06-{c[:8]}", f"commit {c[:12]} present in the full clone", "PASS" if t == "commit" else "FAIL", None, t)
fx = json.load(open(f"{T}/Fixed_Inputs.json"))
for k, c in fx.items():
    if isinstance(c, str) and len(c) == 40:
        try: t = git("cat-file", "-t", c).decode().strip()
        except Exception: t = "missing"
        rec(f"F07-{k}", f"Fixed_Inputs commit {k} = {c[:12]} exists", "PASS" if t == "commit" else "FAIL", None, t)
# pinned folders: ledgers vs real bytes at their commits
PINS = [("B11-3", "8e3ac9bd030403e68df8d290a34cbf175df55be1", "handoff/rp024-b11-3-capital-reproduction-20261217"), ("B11-2", "a590a95ce94869bcc0b5464014f6e32b1f08e4df", "handoff/rp024-b11-2-capital-sensitivity-20261217"),
        ("B11-1", "36969610f527a84b3f754653bf37cdfd99d9ac14", "handoff/rp024-b11-1-capital-evidence-20261217"), ("B10-5", "e841d10f4fe7cec66b3bd996be29101a9c3ab445", "handoff/rp024-b10-5-integrated-full-series-20261216"),
        ("B10-check", "67bbc8cf06c5f8822b40fb46c637e9d30d12bb27", "handoff/claude-rp024-b10-independent-check-20261216"), ("B9", "9ce5e961a153a96f6ee30fc6cec694d63d44e377", "handoff/rp024-b9-integrated-full-series-20261216")]
for name, c, d in PINS:
    try: m = list(csv.DictReader(git("show", f"{c}:{d}/Manifest.csv").decode().splitlines()))
    except Exception as e: rec(f"F08-{name}", f"{name} Manifest readable at pin", "FAIL", None, str(e)[:80]); continue
    bad = []
    for r in m:
        try: b = git("show", f"{c}:{d}/{r['path']}")
        except Exception: bad.append(r["path"]); continue
        if sh(b) != r["sha256"] or len(b) != int(r["bytes"]): bad.append(r["path"])
    rec(f"F08-{name}", f"{name} pinned folder: all Manifest entries match the real bytes at {c[:8]}", "PASS" if not bad else "FAIL", None, f"entries={len(m)} bad={bad[:3]}")
# manifest of fixed runner dependencies actually fetched
save(OUT, "Checks_B11_fixed_inputs")
