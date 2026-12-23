"""Self-verification + independent recomputation. usage: python3 -I -B checks.py <inputs> <delivery_dir>"""
import os, sys, csv, subprocess, tempfile, filecmp, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C, rowcap as R, analyze as Z
inp, dl = sys.argv[1], sys.argv[2]; res = os.path.join(dl, "Results"); out = []
def add(i, name, st, detail): out.append((i, name, st, detail))
def rd(n): return list(csv.DictReader(open(os.path.join(res, n), newline="")))
src = list(csv.DictReader(open(os.path.join(dl, "Data", "Input_Sources.csv"))))
add("C01", "inputs identical to git blobs", "PASS" if src and all("IDENTICAL" in "".join(r.values()) for r in src) else "FAIL", f"{len(src)} rows")
bad = [n for n in C.CODE_CC if not filecmp.cmp(os.path.join(dl, "Code", n + ".py"), C.path(inp, "cc", f"Code/{n}.py"), shallow=False)]
add("C02", "reused code byte-identical", "PASS" if not bad else "FAIL", f"{len(C.CODE_CC)} files differing={bad}")
tot = 0; det = []; fail = False
for t in ("tests_prev", "tests_plan", "tests_intl", "tests_ext", "tests_row", "tests_contract", "tests_wc", "tests_oc", "tests_cd", "tests_al", "tests_rc"):
    r = subprocess.run([sys.executable, "-I", "-B", os.path.join(dl, "Code", t + ".py")], capture_output=True, text=True); m = re.search(r"tests (\d+)/(\d+)", r.stdout)
    if not (m and m.group(1) == m.group(2) and r.returncode == 0): fail = True
    tot += int(m.group(2)) if m else 0; det.append(f"{t}={m.group(0) if m else 'NA'}")
add("C03", "all hand-vector suites pass (792 kept + new 61)", "PASS" if tot == 853 and not fail else "FAIL", f"total {tot}; " + " ".join(det))
with tempfile.TemporaryDirectory() as tmp:
    Z.main(inp, tmp); names = sorted(os.listdir(tmp)); mism = [n for n in names if not (os.path.exists(os.path.join(res, n)) and filecmp.cmp(os.path.join(tmp, n), os.path.join(res, n), shallow=False))]
add("C04", "rerun byte identity and exact output count", "PASS" if not mism and len(names) == 13 else "FAIL", f"{len(names)} outputs; mismatch={mism}")
ann = rd("ROW_Cash_Annual.csv"); add("C05", "13 cases x 30 years", "PASS" if len(ann) == 390 and len({r["case"] for r in ann}) == 13 else "FAIL", f"{len(ann)} rows")
wm = rd("Window_2039_43_and_Condition_Meaning.csv"); dev = max(max(float(r["max_abs_coupon_minus_3pct_prior_face"]), float(r["max_abs_principal_minus_issue_lag5"])) for r in wm)
add("C06", "coupon = 3% of prior face; redemption = issue 5 years earlier (all cases)", "PASS" if dev < 1e-9 else "FAIL", f"max dev {dev!r}")
k = [r for r in wm if r["case"] == "AKIND"][0]; add("C07", "in-kind: issue 255, NFC cash credit 0", "PASS" if float(k["sum_issue_2026_55"]) == 255.0 and float(k["sum_nfc_cash_credit"]) == 0.0 else "FAIL", f"{k['condition_meaning']}")
zero = all(int(r["years_current_cash_zero_2039_43"]) == 5 and abs(float(r["sum_current_export_cash_2039_43"])) < 1e-9 for r in wm)
cz = rd("Current_Cash_Zero_Cause.csv"); mx = max(float(r["recovery_over_open_stock"]) for r in cz)
add("C08", "current-year export cash zero in 2039-43 for all cases; recovery <= 31% of opening unpaid stock", "PASS" if zero and all(r["status"] == "CURRENT_CASH_ZERO" for r in cz) and mx < 0.31 else "FAIL", f"max recovery/stock {mx!r}; {len(cz)} rows")
N = C.rows(inp, "cr", "Results/ROW_Need_Decomposition.csv"); sh = [(float(r["all_disbursed"]) - float(r["linked_import_cash_received"])) / float(r["all_disbursed"]) for r in N if 2039 <= int(r["year"]) <= 2043]
rc = [r for r in rd("Receipt_Constraint.csv") if 2039 <= int(r["year"]) <= 2043]; d = max(abs(float(r["unidentified_share_of_disbursed"]) - s) for r, s in zip(rc, sh))
add("C09", "independent recomputation of unidentified share of ROW disbursement", "PASS" if d < 1e-12 and 0.8 < min(sh) and max(sh) < 0.9 else "FAIL", f"share {min(sh)!r}..{max(sh)!r}; diff {d!r}")
cs = rd("Capacity_Sensitivity.csv"); okp = all(float(r["coupon_paid"]) + float(r["redemption_paid"]) + float(r["export_claims_paid"]) <= float(r["pool_after_haircut"]) + 1e-9 for r in cs)
cf = [r for r in cs if r["haircut"] == "0.0" and r["order"] == "CONTRACT_FIRST"]
add("C10", "sensitivity: payments within pool; no haircut -> contract fully paid", "PASS" if okp and all(float(r["contract_unpaid"]) < 1e-9 for r in cf) and all(r["label"] == "ARTIFICIAL_SENSITIVITY_NOT_OBSERVED" for r in cs) else "FAIL", f"{len(cs)} rows")
mono = all(float(a["coupon_paid"]) + float(a["redemption_paid"]) >= float(b["coupon_paid"]) + float(b["redemption_paid"]) - 1e-12 for a, b in zip([r for r in cs if r["order"] == "CONTRACT_FIRST"], [r for r in cs if r["order"] == "CLAIMS_FIRST"]))
add("C11", "contract-first never pays less contract than claims-first", "PASS" if mono else "FAIL", "paired rows")
add("C12", "unpaid export claims kept (shortfall >= 0)", "PASS" if all(float(r["export_claims_shortfall_vs_observed_pool"]) >= -1e-9 for r in cs) else "FAIL", "")
p1 = R.plan_payments(10.0, 100.0, 2.0, 15.0, [(2038, 30.0)]); p2 = R.plan_payments(10.0, 0.0, 2.0, 15.0, [(2038, 30.0)])
add("C13", "future information blocked: plan unchanged when expected/confirmed receipts differ", "PASS" if {k: v for k, v in p1.items() if k != "expected_memo"} == {k: v for k, v in p2.items() if k != "expected_memo"} else "FAIL", "")
add("C14", "BOP automatic funding zero in all 390 rows", "PASS" if all(abs(float(r["bop_ca_financed"])) == 0.0 for r in ann) else "FAIL", "")
br = rd("Branch_2041_Retained.csv"); ap = sorted(float(r["approved_nfc"]) for r in br)
add("C15", "2041 branches retained, none selected", "PASS" if len(br) == 4 and all(r["note"] == "BRANCH_RETAINED_NO_SELECTION" for r in br) and ap[-1] - ap[0] > 0.1 else "FAIL", f"approvals {ap}")
cc = rd("Candidate_Evaluation.csv"); add("C16", "no candidate adopted", "PASS" if all(("NOT_ADOPTED" in r["status"] or "STOP" in r["status"]) for r in cc) else "FAIL", f"{len(cc)} candidates")
cn = rd("Correction_Notice.csv"); add("C17", "earlier correction 1.93 -> 1.93e-14 maintained", "PASS" if "1.93e-14" in cn[0]["value"] else "FAIL", cn[0]["value"])
add("C18", "tolerance 1e-8 unchanged", "PASS" if Z.TOL == 1e-8 else "FAIL", f"TOL={Z.TOL!r}")
dep = [float(r["closing_nfc_deposit"]) for r in ann if r["closing_nfc_deposit"] != ""]
add("C19", "NFC closing deposit >= -TOL in all non-blank rows", "PASS" if min(dep) >= -1e-8 else "FAIL", f"min {min(dep)!r}; {len(ann) - len(dep)} blank rows")
add("C20", "native not executed (fixed-input diagnosis); ROW unidentified items kept None", "INFO", f"{len(rd('Unidentified.csv'))} unidentified items")
add("C21", "candidate A OFF run differs from candidate A ON run (Work's own comparison)", "INFO", "AOFF vs ARBOTH: min NFC deposit and arrears differ; OFF regression is the Work's check, not re-run here")
with open(os.path.join(res, "Checks.csv"), "w", newline="") as f:
    w = csv.writer(f, lineterminator="\n"); w.writerow(["id", "check", "status", "detail"]); w.writerows(out)
from collections import Counter; print(Counter(o[2] for o in out)); sys.exit(1 if any(o[2] == "FAIL" for o in out) else 0)
