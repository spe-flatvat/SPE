"""M24o receipt collation.  collate.py RUNS STAGE BEFORE_DIR  (from the delivery root)."""
import csv, hashlib, os, subprocess, sys
R, STAGE, BEFORE = sys.argv[1:4]
new_dir = os.getcwd(); os.chdir(os.path.join(new_dir, "..", ".."))
g = lambda *a: subprocess.run(["/usr/bin/git", *a], capture_output=True)
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
out = []
def chk(i, d, ok, v): out.append([i, d, "PASS" if ok else "FAIL", v])
K = "handoff/claude-m24n-bank-liquidity-credit-response-20261226"; FK = "d3b7b29a8c0f65178bc9785f60c367670164e387"
pairs = [l.split(None, 1) for l in open(f"{K}/SHA256SUMS.txt").read().split("\n") if l.strip()]
bad = [p for h, p in pairs if sha(f"{K}/{p.strip().lstrip('*')}") != h]
chk("RC1", "M24n delivery d3b7b29a: SHA256SUMS of the local originals", not bad, f"{len(pairs)} files, {len(bad)} bad")
r = g("diff", "--exit-code", "--stat", FK, "HEAD", "--", K); w = g("status", "--porcelain", "--", K)
chk("RC2", "M24n folder identical to the fixed commit (HEAD and work tree)", r.returncode == 0 and not w.stdout, f"git diff exit {r.returncode}")
req = "handoff/claude-m24o-central-bank-funding-request-20261226/Request.md"
b = g("show", "5f764481d1f1832bf2af17ddead530372e2c65a0:" + req).stdout
chk("RC3", "request file read at fixed commit 5f764481", bool(b), f"{len(b)} bytes sha256 {hashlib.sha256(b).hexdigest()}")
code = [(f, sha(f"{K}/Overlay/{f}") == sha(f"{BEFORE}/{f}")) for f in ("NativeCredit.py", "fin_credit.py", "NativeLiquidity.py")]
chk("RC4", "code before this change = M24n overlay", all(x for _, x in code), ", ".join(f"{f}:{'same' if x else 'differs'}" for f, x in code))
files = ("NativeCredit.py", "NativeLiquidity.py", "NativeCB.py", "NativeCBOps.py", "AgentYear.py")
same = [(f, sha(f"{STAGE}/{f}") == sha(f"{new_dir}/Overlay/{f}")) for f in files]
chk("RC4b", "delivered Overlay = code used by the final runs", all(x for _, x in same), ", ".join(f"{f}:{'same' if x else 'differs'}" for f, x in same))
rec = {(x["case"], x["file"]): x["sha256"] for x in csv.DictReader(open(f"{K}/Data/Raw_CSV_Hashes_M24n.csv"))}
for t in ("MNRQ", "MNRF", "MNRN"):
    d = f"{R}/X_{t}"; names = [f for f in os.listdir(d) if f.endswith(".csv")]
    nb = sum(sha(f"{d}/{f}") != rec.get((t, f)) for f in names); lost = [f for (c, f) in rec if c == t and f not in names]
    chk(f"RC5_{t}", f"reused raw results of {t} = hashes recorded in M24n", bool(names) and not nb and not lost, f"{len(names)} files, {nb} differ, {len(lost)} missing")
w = csv.writer(open(new_dir + "/Results/Receipt_Collation.csv", "w", newline=""), lineterminator="\n"); w.writerow(["id", "check", "status", "value"]); w.writerows(out)
for x in out: print(*x)
