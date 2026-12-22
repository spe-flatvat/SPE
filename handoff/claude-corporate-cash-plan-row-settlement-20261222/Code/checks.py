"""usage: python3 -I -B checks.py <inputs_dir> <delivery_dir>"""
import sys, os, csv, subprocess, tempfile, filecmp
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, here)
import common as C
inp, dv = sys.argv[1:3]; R = lambda n: list(csv.DictReader(open(os.path.join(dv, "Results", n), encoding="utf-8")))
res = []; n = float
def add(i, k, t, v=""): res.append([i, k, t, v])
src = list(csv.DictReader(open(os.path.join(dv, "Data", "Input_Sources.csv")))); ok = sum(r["result"] == "IDENTICAL_TO_GIT_BLOB" for r in src)
add("C01", "PASS" if ok == len(src) == len(C.USED) else "FAIL", "fixed inputs identical to git blobs", f"{ok}/{len(src)}")
tl = [open(os.path.join(dv, "Logs", f)).read().strip().split()[-1] for f in ("tests_plan.log", "tests_prev.log")]
add("C02", "PASS" if all(x.split("/")[0] == x.split("/")[1] for x in tl) else "FAIL", "hand-vector tests (new plan.py / previous 106)", " & ".join(tl))
same = all(open(os.path.join(dv, "Code", a), "rb").read() == open(C.path(inp, "pc", "Code/" + b), "rb").read() for a, b in (("expect.py", "expect.py"), ("fundalloc.py", "fundalloc.py"), ("check_inputs.py", "check_inputs.py"), ("tests_prev.py", "tests.py")))
add("C03", "PASS" if same else "FAIL", "reused code copied byte-identical (expect.py, fundalloc.py, check_inputs.py, tests_prev.py)")
FR = R("Funds_Reconciliation.csv")
add("C04", "PASS" if max(abs(n(r["bridge_residual"])) for r in FR) <= 1e-9 else "FAIL", "NFC deposit bridge: closing = opening + cash_net + repayment_net + financing_net (30)", f'{max(abs(n(r["bridge_residual"])) for r in FR):.3g}')
add("C05", "PASS" if max(abs(n(r["r2_recon_minus_table"])) for r in FR) <= 1e-9 else "FAIL", "R2 funds = deposit_eval + add-back - draw reproduced (30)")
cl = {k: sum(r["funds_class"] == k for r in FR) for k in ("FLOOR_FUNDS_EQ_PRINCIPAL", "DUE_MET_SLACK", "OTHER")}
add("C06", "INFO", "R2 funds classes (floor: funds == principal by construction)", str(cl))
ER = R("Export_Settlement_Trace.csv"); z = sum(n(r["export_cash_paid"]) == 0 for r in ER)
add("C07", "INFO", "case-years with ROW export cash exactly 0 / total; invoice terms all UNIDENTIFIED", f'{z}/{len(ER)}; {set(r["terms"] for r in ER)}')
add("C08", "PASS" if all(0 <= n(r["export_cash_paid"]) <= n(r["export_accrued"]) + 1e-9 for r in ER) else "FAIL", "export cash paid within [0, accrued] (no automatic ROW funding)")
add("C09", "PASS" if all(n(r["offset_upper_bound_linked"]) <= min(n(r["export_accrued"]) - n(r["export_cash_paid"]), n(r["nfc_to_row_import_content_of_exports_paid"])) + 1e-9 for r in ER) else "FAIL", "linked offset upper bound <= min(unpaid export, NFC payment to ROW for import content)")
PL = R("Plan_vs_Realised.csv"); bad = 0
for r in PL:
    if not r["planned_repay"]: continue
    if abs(n(r["planned_internal_investment"]) + n(r["planned_credit"]) + n(r["unfunded_wanted"]) - n(r["wanted_investment_nominal"])) > 1e-9 or n(r["planned_repay"]) > n(r["contract_due_known_at_opening"]) + 1e-9 or n(r["planned_credit"]) > max(0.0, n(r["opening_credit_cap"])) + 1e-9: bad += 1
add("C10", "PASS" if bad == 0 else "FAIL", "ex-ante plan: wanted = internal + credit + unfunded; repay <= due; credit <= opening cap (48 rows)")
CO = R("Contract_Order_Sensitivity.csv"); keyed = {}
for r in CO: keyed.setdefault((r["case"], r["year"]), []).append(n(r["unpaid_total"]))
add("C11", "PASS" if all(max(v) - min(v) <= 1e-9 for v in keyed.values()) and max(abs(n(r["unpaid_minus_table"])) for r in CO) <= 1e-9 else "FAIL", "contract unpaid total independent of payment order and equal to table closing overdue (30 x 3)")
per = [r for r in PL if r["operating_cash_rule"] == "PERSIST"]; pr_eq = sum(abs(n(r["planned_repay"]) - n(r["contract_due_known_at_opening"])) <= 1e-9 for r in per)
rp = sum(abs(n(r["realised_principal_paid"]) - n(r["contract_due_known_at_opening"])) <= 1e-6 for r in per)
add("C12", "INFO", "PERSIST plan repays full due / native realised principal equals due (24 case-years)", f"{pr_eq} / {rp}")
neg = sum(n(r["expected_operating_cash"]) < 0 for r in PL if r["operating_cash_rule"] == "SCALE_BOTH")
add("C13", "INFO", "SCALE_BOTH on invoice receipts/disbursements gives negative expected operating cash (definition rejected)", f"{neg}/24")
SM = {r["case"]: r for r in R("Summary_2041.csv")}
add("C14", "INFO", "2041 linked offset upper bound / contract shortfall for SQ,F,BOTH08,BOTH09", " / ".join(f'{n(SM[c]["linked_offset_upper_bound"]) / max(1e-12, n(SM[c]["contract_due"]) - n(SM[c]["realised_principal_paid"])):.2f}' for c in ("TIME_SQ", "TIME_F", "TIME_BOTH08", "TIME_BOTH09")))
wk = C.rows(inp, "w4", "Results/Fixed_Evidence_Checks.csv"); add("C15", "PASS" if all(r["passed"] == "True" for r in wk) else "FAIL", "Work fixed-evidence checks passed (input fact)", str(len(wk)))
ee = open(os.path.join(dv, "Results", "Unidentified.csv"), encoding="utf-8").read()
add("C16", "PASS" if "expectation-to-operating-cash" in ee and "export payment terms" in ee else "FAIL", "unidentified items listed with resolution conditions")
tmp = tempfile.mkdtemp(); subprocess.run([sys.executable, "-I", "-B", os.path.join(here, "analyze.py"), inp, tmp], check=True, capture_output=True)
same = all(filecmp.cmp(os.path.join(tmp, f), os.path.join(dv, "Results", f), shallow=False) for f in os.listdir(tmp))
add("C17", "PASS" if same and len(os.listdir(tmp)) == 11 else "FAIL", "analyze.py rerun byte-identical", str(len(os.listdir(tmp))))
with open(os.path.join(dv, "Results", "Checks.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, lineterminator="\n"); w.writerow(["id", "result", "check", "value"]); w.writerows(res)
for r in res: print(*r, sep=" | ")
print({k: sum(r[1] == k for r in res) for k in ("PASS", "INFO", "FAIL")}); sys.exit(1 if any(r[1] == "FAIL" for r in res) else 0)
