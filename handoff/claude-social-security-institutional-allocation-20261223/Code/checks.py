"""Self-verification + independent recomputation. usage: python3 -I -B checks.py <inputs> <delivery_dir>"""
import os, sys, csv, subprocess, tempfile, filecmp, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C, ssalloc as S, analyze as Z
inp, dl = sys.argv[1], sys.argv[2]; res = os.path.join(dl, "Results"); out = []
def add(i, name, st, detail): out.append((i, name, st, detail))
def rd(n): return list(csv.DictReader(open(os.path.join(res, n), newline="")))
src = list(csv.DictReader(open(os.path.join(dl, "Data", "Input_Sources.csv"))))
add("C01", "inputs identical to git blobs", "PASS" if src and all("IDENTICAL" in "".join(r.values()) for r in src) else "FAIL", f"{len(src)} rows")
bad = [n for n in C.CODE_CR if not filecmp.cmp(os.path.join(dl, "Code", n + ".py"), C.path(inp, "cr", f"Code/{n}.py"), shallow=False)]
add("C02", "reused code byte-identical", "PASS" if not bad else "FAIL", f"{len(C.CODE_CR)} files differing={bad}")
tot = 0; det = []; fail = False
for t in ("tests_prev", "tests_plan", "tests_intl", "tests_ext", "tests_row", "tests_contract", "tests_wc", "tests_oc", "tests_cd", "tests_al", "tests_rc", "tests_ss"):
    r = subprocess.run([sys.executable, "-I", "-B", os.path.join(dl, "Code", t + ".py")], capture_output=True, text=True); m = re.search(r"tests (\d+)/(\d+)", r.stdout)
    if not (m and m.group(1) == m.group(2) and r.returncode == 0): fail = True
    tot += int(m.group(2)) if m else 0; det.append(f"{t}={m.group(0) if m else 'NA'}")
add("C03", "all hand-vector suites pass (853 kept + new 63)", "PASS" if tot == 916 and not fail else "FAIL", f"total {tot}; " + " ".join(det))
with tempfile.TemporaryDirectory() as tmp:
    Z.main(inp, tmp); names = sorted(os.listdir(tmp)); mism = [n for n in names if not (os.path.exists(os.path.join(res, n)) and filecmp.cmp(os.path.join(tmp, n), os.path.join(res, n), shallow=False))]
add("C04", "rerun byte identity and exact output count", "PASS" if not mism and len(names) == 13 else "FAIL", f"{len(names)} outputs; mismatch={mism}")
st = rd("Stop_Trace.csv"); ss = [r for r in st if r["stop_kind"] == "SS_SCHEME_RULE_MISSING"]; nc = [r for r in st if r["stop_kind"] == "NONCONVERGENCE_1800"]
add("C05", "stop trace: 2 SS-rule STOPs (RRSQ, RKIND) at 2040 with 14 committed years; 4 nonconvergence at 2054 with 28", "PASS" if sorted(r["case"] for r in ss) == ["RKIND", "RRSQ"] and all(r["stop_year"] == "2040" and r["committed_years"] == "14" for r in ss) and len(nc) == 4 and all(r["stop_year"] == "2054" and r["committed_years"] == "28" for r in nc) and sum(1 for r in st if r["stop_kind"] == "NONE") == 16 else "FAIL", f"{len(st)} cases")
def raw(case):
    d = {}
    for r in C.rows(inp, "w11", f"Results/Transactions/{case}.csv"):
        if r["payer"].startswith("SS") and r["payee"] == "ROW": d[(int(r["year"]), r["payer"])] = (float(r["accrued"]), float(r["cash"]))
    return d
a, b = raw("RRSQ"), raw("RSQ"); mx = max(max(abs(a[k][0] - b[k][0]), abs(a[k][1] - b[k][1])) for k in a if k in b)
add("C06", "independent recomputation: RRSQ SS import settlement equals RSQ in all years through 2039", "PASS" if mx < 1e-9 and len([k for k in a if k in b]) == 39 else "FAIL", f"max diff {mx!r}")
im = rd("SS_Import_Settlement.csv"); add("C07", "SS import cash never exceeds accrual (no cash created)", "PASS" if all(float(r["cash"]) <= float(r["accrued"]) + 1e-9 for r in im) else "FAIL", f"{len(im)} rows")
P = C.rows(inp, "ps", "Results/C1S2/Public_SS_Annual.csv"); P = [r for r in P if r["scheme"] in S.SCHEMES]
e = max(abs(float(r["deposit_open"]) + float(r["financing_existing"]) + float(r["cash_received"]) - float(r["cash_paid"]) - float(r["deposit_close"])) for r in P); ub = max(float(r["cash_paid"]) - float(r["finite_payment_upper"]) for r in P)
add("C08", "scheme cash identity (raw columns) and payment <= finite upper", "PASS" if e < 1e-8 and ub < 1e-8 else "FAIL", f"cash identity max {e!r}; paid-upper max {ub!r}; {len(P)} rows")
add("C09", "scheme deposits never negative beyond tolerance", "PASS" if min(float(r["deposit_close"]) for r in P) >= -1e-8 else "FAIL", f"min {min(float(r['deposit_close']) for r in P)!r}")
ci = rd("Cross_Scheme_Isolation.csv"); add("C10", "cross-scheme netting forbidden in all years (MED/LTC idle vs PEN/OTH unpaid)", "PASS" if len(ci) == 30 and all("FORBIDDEN" in r["rule"] for r in ci) else "FAIL", f"{len(ci)} years")
ex = {r["rule"]: r for r in rd("Excess_Rule_Evaluation.csv")}
add("C11", "excess rules: no cash created; population ratio refused; shares conserve amount", "PASS" if ex["POPULATION_RATIO"]["note"] == "REFUSED" and all(float(ex[k]["cash_created"]) == 0.0 for k in ("UNALLOCATED", "OBSERVED_SHARE", "ARTIFICIAL_SHARE")) and float(ex["UNALLOCATED"]["unallocated"]) == float(ex["UNALLOCATED"]["amount"]) else "FAIL", "")
L = S.TrialLedger(); L.stage("X", [("a", 1.0)]); L.discard(); L.stage("Y", [("a", 2.0)]); L.commit()
add("C12", "trial discard leaves no entry; accepted trial committed once", "PASS" if L.committed() == [("a", 2.0)] else "FAIL", "")
add("C13", "module default OFF", "PASS" if S.ENABLED is False else "FAIL", "")
cc = rd("Candidate_Evaluation.csv"); add("C14", "no candidate adopted; forbidden ones marked", "PASS" if all(("NOT_ADOPTED" in r["status"] or "FORBIDDEN" in r["status"]) for r in cc) else "FAIL", f"{len(cc)} candidates")
cn = rd("Correction_Notice.csv"); add("C15", "earlier correction 1.93 -> 1.93e-14 maintained", "PASS" if "1.93e-14" in cn[0]["value"] else "FAIL", cn[0]["value"])
add("C16", "tolerance 1e-8 unchanged", "PASS" if Z.TOL == 1e-8 else "FAIL", f"TOL={Z.TOL!r}")
add("C17", "native not executed; no STOP release or endogenous GDP effect claimed", "INFO", "fixed-input diagnosis and pure functions only")
add("C18", "unidentified items kept None", "INFO", f"{len(rd('Unidentified.csv'))} items")
add("C19", "N3 replacement 100% cash-15 2054 nonconvergence kept as separate issue (not re-run)", "INFO", f"{len(nc)} cases stop at 2054 after 28 committed years")
with open(os.path.join(res, "Checks.csv"), "w", newline="") as f:
    w = csv.writer(f, lineterminator="\n"); w.writerow(["id", "check", "status", "detail"]); w.writerows(out)
from collections import Counter; print(Counter(o[2] for o in out)); sys.exit(1 if any(o[2] == "FAIL" for o in out) else 0)
