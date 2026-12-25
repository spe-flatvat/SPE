"""M24n receipt collation.  collate.py RUNS STAGE BEFORE_DIR  (from the delivery root)."""
import csv, hashlib, os, subprocess, sys
R, STAGE, BEFORE = sys.argv[1:4]
new_dir = os.getcwd(); os.chdir(os.path.join(new_dir, "..", ".."))
g = lambda *a: subprocess.run(["/usr/bin/git", *a], capture_output=True)
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
out = []
def chk(i, d, ok, v): out.append([i, d, "PASS" if ok else "FAIL", v])
K = "handoff/claude-m24m-investment-funds-capital-20261226"; FK = "e0e98d488d758c02f9d43c7554f15c7fb3e53565"
pairs = [l.split(None, 1) for l in open(f"{K}/SHA256SUMS.txt").read().split("\n") if l.strip()]
bad = [p for h, p in pairs if sha(f"{K}/{p.strip().lstrip('*')}") != h]
chk("RC1", "M24m delivery e0e98d48: SHA256SUMS of the local originals", not bad, f"{len(pairs)} files, {len(bad)} bad")
r = g("diff", "--exit-code", "--stat", FK, "HEAD", "--", K); w = g("status", "--porcelain", "--", K)
chk("RC2", "M24m folder identical to the fixed commit (HEAD and work tree)", r.returncode == 0 and not w.stdout, f"git diff exit {r.returncode}")
req = "handoff/claude-m24n-bank-liquidity-credit-response-request-20261226/Request.md"
b = g("show", "0d3fbddff71945d275363b8e6bb2199cf1003971:" + req).stdout
chk("RC3", "request file read at fixed commit 0d3fbddf", bool(b), f"{len(b)} bytes sha256 {hashlib.sha256(b).hexdigest()}")
code = [(f, sha(f"{K}/Overlay/{f}") == sha(f"{BEFORE}/{f}")) for f in ("AgentYear.py", "InvestFunds.py")]
chk("RC4", "AgentYear.py / InvestFunds.py before this change = M24m overlay", all(x for _, x in code), ", ".join(f"{f}:{'same' if x else 'differs'}" for f, x in code))
same = [(f, sha(f"{STAGE}/{f}") == sha(f"{new_dir}/Overlay/{f}")) for f in ("NativeCredit.py", "fin_credit.py", "NativeLiquidity.py")]
chk("RC4b", "delivered Overlay = code used by the runs", all(x for _, x in same), ", ".join(f"{f}:{'same' if x else 'differs'}" for f, x in same))
def recorded(path):
    return {(x["case"], x["file"]): x["sha256"] for x in csv.DictReader(open(path))}
rec = recorded("handoff/claude-m24l-row-settlement-trade-credit-20261226/Data/Raw_CSV_Hashes_M24l.csv")
for k_, v in recorded(f"{K}/Data/Raw_CSV_Hashes_M24m.csv").items(): rec.setdefault(k_, v)
for t in ("MLBQ", "MLBF", "MLBN", "MMLQ"):
    d = f"{R}/X_{t}"; files = [f for f in os.listdir(d) if f.endswith(".csv")]
    have = [f for f in files if (t, f) in rec]
    nb = sum(sha(f"{d}/{f}") != rec[t, f] for f in have)
    lost = [f for (c, f) in rec if c == t and f not in files]
    chk(f"RC5_{t}", f"reused raw results of {t} = hashes recorded earlier", bool(have) and not nb and not lost and len(have) == len(files), f"{len(have)} of {len(files)} files matched, {nb} differ, {len(lost)} missing")
w = csv.writer(open(new_dir + "/Results/Receipt_Collation.csv", "w", newline=""), lineterminator="\n"); w.writerow(["id", "check", "status", "value"]); w.writerows(out)
for x in out: print(*x)
