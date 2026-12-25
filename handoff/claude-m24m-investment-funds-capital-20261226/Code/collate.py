"""M24m receipt collation.  collate.py RUNS STAGE BEFORE_AGENTYEAR  (from anywhere)."""
import csv, hashlib, os, subprocess, sys
R, STAGE, BEFORE = sys.argv[1:4]
new_dir = os.getcwd(); os.chdir(os.path.join(new_dir, "..", ".."))
g = lambda *a: subprocess.run(["/usr/bin/git", *a], capture_output=True)
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
out = []
def chk(i, d, ok, v): out.append([i, d, "PASS" if ok else "FAIL", v])
K = "handoff/claude-m24l-row-settlement-trade-credit-20261226"; FK = "fb556604494fb7652a7195629357e3e3e42a2eb1"
pairs = [l.split(None, 1) for l in open(f"{K}/SHA256SUMS.txt").read().split("\n") if l.strip()]
bad = [p for h, p in pairs if sha(f"{K}/{p.strip().lstrip('*')}") != h]
chk("RC1", "M24l delivery fb556604: SHA256SUMS of the local originals", not bad, f"{len(pairs)} files, {len(bad)} bad")
r = g("diff", "--exit-code", "--stat", FK, "HEAD", "--", K); w = g("status", "--porcelain", "--", K)
chk("RC2", "M24l folder identical to the fixed commit (HEAD and work tree)", r.returncode == 0 and not w.stdout, f"git diff exit {r.returncode}")
req = "handoff/claude-m24m-investment-arrears-capital-capacity-request-20261226/Request.md"
b = g("show", "8c075b5094747d40398468334a328aba1f75fc54:" + req).stdout
chk("RC3", "request file read at fixed commit 8c075b50", bool(b), f"{len(b)} bytes sha256 {hashlib.sha256(b).hexdigest()}")
code = []
for f in sorted(os.listdir(f"{K}/Overlay")):
    if f.endswith(".py"): code.append((f, sha(f"{K}/Overlay/{f}") == sha(BEFORE if f == "AgentYear.py" else f"{STAGE}/{f}")))
chk("RC4", "applied engine code before this change = M24l overlay files", bool(code) and all(x for _, x in code), ", ".join(f"{f}:{'same' if x else 'differs'}" for f, x in code))
rec = {}
for f in (f"{K}/Data/Raw_CSV_Hashes_M24l.csv", "handoff/claude-m24h-price-volume-recovery-allocation-20261225/Data/Raw_CSV_Hashes_M24h.csv"):
    for x in csv.DictReader(open(f)): rec[(x["case"], x["file"])] = x["sha256"]
old = [x["case"] for x in csv.DictReader(open(new_dir + "/Config/Reused_Cases.csv"))] + ["H24RQ", "H24RF", "H24RN"]
n = nb = 0; miss = []
for t in old:
    d = f"{R}/X_{t}"; files = [f for f in os.listdir(d) if f.endswith(".csv")]
    for f in files:
        if (t, f) not in rec: miss.append(t + "/" + f); continue
        n += 1; nb += sha(f"{d}/{f}") != rec[t, f]
    miss += [t + "/" + f for (c, f) in rec if c == t and f not in files]
chk("RC5", f"reused raw results ({len(old)} runs) = hashes recorded by M24l / M24h", nb == 0 and not miss and n > 0, f"{n} files, {nb} differ, {len(miss)} unmatched")
w = csv.writer(open(new_dir + "/Results/Receipt_Collation.csv", "w", newline=""), lineterminator="\n"); w.writerow(["id", "check", "status", "value"]); w.writerows(out)
for x in out: print(*x)
if miss: print(miss[:5])
