"""Run the DELIVERED Analyze.py / Integrate.py / UI.py (unmodified) on my own re-execution output and compare every regenerated
file with the delivered one byte by byte. Usage: Regenerate_And_Compare_B11.py PRISTINE_T CACHE WORK B10UI_DIR OUT
The curl shim (PATH) must serve raw.githubusercontent.com bytes from a local clone when the host is unreachable."""
import sys, os, subprocess, hashlib, csv, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from Common import rec, save
T, CACHE, WORK, UI, OUT = sys.argv[1:6]
nat, outp = f"{OUT}/regen_native", f"{OUT}/regen_output"
for d in (nat, outp): shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
def run(*a):
    r = subprocess.run(["python3", "-B", *a], capture_output=True, text=True, env=env); print(" ".join(a[:1]), r.returncode, r.stdout.strip()[-200:], r.stderr.strip()[-200:]); return r.returncode
rc = run(f"{T}/Analyze.py", "--cache", CACHE, "--work", WORK, "--out", nat) | run(f"{T}/Integrate.py", "--cache", CACHE, "--work", WORK, "--native", nat, "--out", outp, "--ui", UI) | run(f"{T}/UI.py", "--out", outp, "--template", f"{UI}/Comparison.html")
def files(root):
    o = {}
    for d, _, fs in os.walk(root):
        for f in fs: o[os.path.relpath(os.path.join(d, f), root)] = os.path.join(d, f)
    return o
a, b = files(T), files(outp); h = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
rows = [(k, os.path.getsize(b[k]), os.path.getsize(a[k]) if k in a else "", int(k in a and h(b[k]) == h(a[k])), "" if k in a else "not in delivered") for k in sorted(b)]
with open(f"{OUT}/Regeneration_Byte_Comparison_B11.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["path", "regenerated_bytes", "delivered_bytes", "byte_identical", "note"]); w.writerows(rows)
notregen = sorted(k for k in a if k not in b)
with open(f"{OUT}/Not_Regenerated_Delivered_Files_B11.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["path"]); [w.writerow([k]) for k in notregen]
print(f"regenerated={len(b)} identical={sum(r[3] for r in rows)} not_regenerated={len(notregen)} rc={rc}")
ident = sum(r[3] for r in rows)
rec("RG01", "delivered Analyze.py/Integrate.py/UI.py re-run on my re-execution: exit status 0", "PASS" if rc == 0 else "FAIL", None, f"rc={rc}")
rec("RG02", "regenerated files that are byte-identical to the delivered file", "PASS" if ident == len(rows) else "FAIL", None, f"{ident}/{len(rows)}; differing={[r[0] for r in rows if not r[3]][:5]}")
rec("RG03", "delivered files NOT regenerated (code, docs, ledgers, logs, schedules, validations) (INFO)", "INFO", None, f"{len(notregen)} files; listed in Not_Regenerated_Delivered_Files_B11.csv")
save(OUT, "Checks_B11_regen")
