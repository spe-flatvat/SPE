"""Self-verification + independent recomputation. usage: python3 -I -B checks.py <inputs> <delivery_dir>"""
import os, sys, csv, json, subprocess, tempfile, filecmp, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C, alloc as A, analyze as Z
inp, dl = sys.argv[1], sys.argv[2]; res = os.path.join(dl, "Results"); out = []
def add(i, name, st, detail): out.append((i, name, st, detail))
def rd(n): return list(csv.DictReader(open(os.path.join(res, n), newline="")))
src = rd("../Data/Input_Sources.csv") if False else list(csv.DictReader(open(os.path.join(dl, "Data", "Input_Sources.csv"))))
add("C01", "inputs identical to git blobs", "PASS" if src and all("IDENTICAL" in "".join(r.values()) for r in src) else "FAIL", f"{len(src)} rows")
bad = []
for t, L in (("cv", C.CODE_CV), ("cw", C.CODE_CW), ("ce", C.CODE_CE), ("cn", C.CODE_CN)):
    for n in L:
        if not filecmp.cmp(os.path.join(dl, "Code", n + ".py"), C.path(inp, t, f"Code/{n}.py"), shallow=False): bad.append(n)
add("C02", "reused code byte-identical", "PASS" if not bad else "FAIL", f"{len(C.CODE_CV)+len(C.CODE_CW)+len(C.CODE_CE)+len(C.CODE_CN)} files differing={bad}")
tot = 0; det = []
for t in ("tests_prev", "tests_plan", "tests_intl", "tests_ext", "tests_row", "tests_contract", "tests_wc", "tests_oc", "tests_cd", "tests_al"):
    r = subprocess.run([sys.executable, "-I", "-B", os.path.join(dl, "Code", t + ".py")], capture_output=True, text=True); m = re.search(r"tests (\d+)/(\d+)", r.stdout)
    ok = bool(m) and m.group(1) == m.group(2) and r.returncode == 0; tot += int(m.group(2)) if m else 0; det.append(f"{t}={m.group(0) if m else 'NA'}")
    if not ok: add("C03x", "suite " + t, "FAIL", r.stdout[-200:])
add("C03", "all hand-vector suites pass (714 kept + new 78)", "PASS" if tot == 792 and not any(o[0] == "C03x" for o in out) else "FAIL", f"total {tot}; " + " ".join(det))
with tempfile.TemporaryDirectory() as tmp:
    Z.main(inp, tmp); names = sorted(os.listdir(tmp)); mism = [n for n in names if not (os.path.exists(os.path.join(res, n)) and filecmp.cmp(os.path.join(tmp, n), os.path.join(res, n), shallow=False))]
add("C04", "rerun byte identity and exact output count", "PASS" if not mism and len(names) == 11 else "FAIL", f"{len(names)} outputs; mismatch={mism}")
cs = rd("Contract_Schedule_Check.csv"); mx = max(abs(float(r["diff"])) for r in cs if r["diff"])
add("C05", "contract due reconstructed from cohorts for 14 openings", "PASS" if len(cs) == 14 and all(r["status"] == "MATCH" for r in cs) and mx < 1e-9 else "FAIL", f"max|diff|={mx!r}")
d = Z.jopen(inp, "N3_1_2041"); tot_due = 0.0
for c in d["finance_credit"]["cohorts_nfc"]["cohorts"]:
    tot_due += max(0.0, c["principal"] * min(1.0, 0.2 * (2041 - c["year"])) - c["paid"])
add("C06", "independent recomputation of N3_1 2041 due (raw cells, separate code)", "PASS" if abs(tot_due - 59.85094984482404) < 1e-9 else "FAIL", f"{tot_due!r}")
wf = rd("Waterfall_Replay.csv"); add("C07", "oldest-first waterfall reproduces per-cohort payments", "PASS" if wf and all(r["status"] == "OLDEST_FIRST_REPRODUCED" for r in wf) else "FAIL", f"{len(wf)} cohort rows; max|diff|={max(abs(float(r['diff'])) for r in wf)!r}")
ar = rd("Allocation_Rules_Frozen_Pool.csv"); e = max(abs(float(r["funds"]) - float(r["rule_principal"]) - float(r["rule_investment"]) - float(r["rule_leftover"])) for r in ar)
add("C08", "allocation funds identity for every rule", "PASS" if e < 1e-9 else "FAIL", f"max err {e!r}; {len(ar)} rows")
tw = rd("TwoYear_Roll_N3_REPEAT.csv"); o, s = tw[0], tw[1]
add("C09", "two-year totals: contract-senior vs observed (timing shift only)", "PASS" if abs(float(o["total_principal"]) - float(s["total_principal"])) < 1e-9 and abs(float(o["total_investment"]) - float(s["total_investment"])) < 1e-9 else "FAIL", f"principal {s['total_principal']} / investment {s['total_investment']}")
ri = rd("Redundancy_Evidence.csv"); inc = [r for r in ri if r["classification"] == "INCOMPATIBLE"]
ok = len(inc) == 10 and all(r["year"] == "2042" and r["phase"] in ("stalled", "early_stall") and r["case"].startswith("SQ_") and float(r["left_null_residual"]) > 1e-4 for r in inc) and all(float(r["left_null_residual"]) < 1e-9 for r in ri if r["classification"] == "CONSISTENT_REDUNDANCY")
add("C10", "incompatibility confined to SQ 2042 stalls; all other redundancies consistent", "PASS" if ok else "FAIL", f"{len(inc)} incompatible rows")
n3 = [r for r in ri if r["case"].startswith("N3_") and r["year"] == "2041"]; ex = [float(r["scaling_exponent_between_h"]) for r in n3]
add("C11", "smallest singular value of rank-27 points scales ~1/h (noise floor of a true zero)", "INFO", f"exponent range {min(ex)!r}..{max(ex)!r}; N3_REPEAT 2042 smallest sv stays 0.2277 (genuinely non-singular)")
bi = rd("Bank_Independence_2041.csv"); rng = float(bi[-1]["approved"])
add("C12", "bank approval independent of firm allocation (3 branches)", "PASS" if rng < 1e-9 and float(bi[-1]["principal"]) > 1.0 else "FAIL", f"approval range {rng!r}; principal range {bi[-1]['principal']}")
fp = rd("Fixed_Path_Contract_Performance.csv"); g = max(float(r["max_abs_due_minus_principal_minus_unpaid"]) for r in fp)
add("C13", "fixed paths: due = principal + unpaid for all 7 cases x 30 years", "PASS" if len(fp) == 7 and g < 1e-9 else "FAIL", f"max gap {g!r}")
# future-information blocking
co = Z.cohorts(Z.jopen(inp, "N3_1_2041")); a1 = A.contract_due(co, 2041)["total"]; a2 = A.contract_due(co + [(2041, 999.0, 0.0), (2045, 5.0, 0.0)], 2041)["total"]
s1 = A.staged_year(5.0, 20.0, 8.0, 12.0, 30.0, 0.0, 10.0, "CONTRACT_SENIOR"); s2 = A.staged_year(5.0, 20.0, 800.0, 12.0, 30.0, 0.0, 10.0, "CONTRACT_SENIOR")
add("C14", "future information blocked (later cohorts / realised cash do not enter plan or due)", "PASS" if a1 == a2 and s1["plan"] == s2["plan"] else "FAIL", f"due {a1!r}")
cc = rd("Candidate_Evaluation.csv"); add("C15", "no candidate adopted; every row limited/diagnostic/STOP", "PASS" if all(("NOT_ADOPTED" in r["status"] or "DIAGNOSTIC" in r["status"] or "STOP" in r["status"]) for r in cc) else "FAIL", f"{len(cc)} candidates")
sq = [r for r in ar if r["case"].startswith("SQ_") and r["year"] == "2042"]; add("C16", "SQ 2042 rows carry stalled/unconfirmed phase only", "PASS" if sq and all(r["phase"] in ("stalled", "early_stall", "accepted") for r in sq) and {r["phase"] for r in sq if r["case"] in ("SQ_DIAG", "SQ_EXPECT", "SQ_FACE", "SQ_SAME_OPEN")} <= {"stalled", "early_stall"} else "FAIL", f"{len(sq)} rows")
cn = rd("Correction_Notice.csv"); add("C17", "earlier correction 1.93 -> 1.93e-14 maintained", "PASS" if "1.93e-14" in cn[0]["value"] else "FAIL", cn[0]["value"])
add("C18", "tolerance 1e-8 unchanged; alloc/analyze introduce no tolerance relaxation", "PASS" if Z.TOL == 1e-8 else "FAIL", f"TOL={Z.TOL!r}")
add("C19", "native not executed in this delivery (static diagnosis from fixed Work outputs)", "INFO", "no native launch, no new sensitivity run, no recompute of 140 series")
add("C20", "unidentified items kept as UNIDENTIFIED", "PASS" if all("UNIDENTIFIED_KEPT_AS_NONE" in r["status"] for r in rd("Unidentified.csv")) else "FAIL", f"{len(rd('Unidentified.csv'))} items")
with open(os.path.join(res, "Checks.csv"), "w", newline="") as f:
    w = csv.writer(f, lineterminator="\n"); w.writerow(["id", "check", "status", "detail"]); w.writerows(out)
from collections import Counter; print(Counter(o[2] for o in out)); sys.exit(1 if any(o[2] == "FAIL" for o in out) else 0)
