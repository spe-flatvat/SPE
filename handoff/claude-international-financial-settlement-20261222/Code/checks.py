"""usage: python3 -I -B checks.py <inputs_dir> <delivery_dir>"""
import sys, os, csv, subprocess, tempfile, filecmp
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, here)
import common as C
inp, dv = sys.argv[1:3]; R = lambda n: list(csv.DictReader(open(os.path.join(dv, "Results", n), encoding="utf-8")))
res = []; n = float
def add(i, k, t, v=""): res.append([i, k, t, v])
src = list(csv.DictReader(open(os.path.join(dv, "Data", "Input_Sources.csv")))); ok = sum(r["result"] == "IDENTICAL_TO_GIT_BLOB" for r in src)
add("C01", "PASS" if ok == len(src) == len(C.USED) else "FAIL", "fixed inputs identical to git blobs", f"{ok}/{len(src)}")
tl = [open(os.path.join(dv, "Logs", f)).read().strip().split()[-1] for f in ("tests_intl.log", "tests_plan.log", "tests_prev.log")]
add("C02", "PASS" if all(x.split("/")[0] == x.split("/")[1] for x in tl) else "FAIL", "hand-vector tests (intl / plan / prev)", " & ".join(tl))
pairs = (("plan.py", "plan.py"), ("tests_plan.py", "tests_plan.py"), ("expect.py", "expect.py"), ("fundalloc.py", "fundalloc.py"), ("check_inputs.py", "check_inputs.py"), ("tests_prev.py", "tests_prev.py"))
add("C03", "PASS" if all(open(os.path.join(dv, "Code", a), "rb").read() == open(C.path(inp, "pc", "Code/" + b), "rb").read() for a, b in pairs) else "FAIL", "reused code copied byte-identical from b9510a66")
F = R("ROW_Funding_Identity.csv")
add("C04", "PASS" if max(abs(n(r["roll_residual"])) for r in F) <= 1e-9 and len(F) == 120 else "FAIL", "export claim roll: close = open + new - old recovered (120 rows)", f'{max(abs(n(r["roll_residual"])) for r in F):.3g}')
add("C05", "PASS" if all(n(r["bop_auto_funding"]) == 0 for r in F) else "FAIL", "automatic BOP funding exactly 0 (120 rows)")
add("C05b", "INFO", "max ROW model closing deposit across 120 rows (a state, not funding)", f'{max(abs(n(r["row_closing_deposit"])) for r in F):.4g}')
cl = {k: sum(r["structural_class"] == k for r in F) for k in ("OLD_STOCK_EXCEEDS_EXPORT_CASH", "OLD_STOCK_CLEARED_OR_ZERO")}
add("C06", "INFO", "rows where opening unpaid stock exceeds cash ROW allocates to exports (current cash then 0)", str(cl))
late = [r for r in F if int(r["year"]) >= 2031]; mx = max(n(r["current_cash"]) for r in late)
add("C07", "PASS" if mx <= 1e-9 else "FAIL", "current-year export cash is numerically zero in every row from 2031 (max)", f"{mx:.3g}")
W = R("Waterfall_Replay.csv"); d = max(max(n(r["abs_diff_old"]), n(r["abs_diff_current"])) for r in W)
add("C08", "PASS" if d <= 1e-9 and len(W) == 120 else "FAIL", "existing waterfall (old first, current pro rata) replayed by intl.waterfall (120 rows)", f"{d:.3g}")
O = R("Ordering_Comparison.csv"); by = {}
for r in O: by.setdefault((r["policy"], r["year"]), []).append((n(r["total_recovered_by_holder_NFC"]), n(r["closing_unpaid"])))
add("C09", "PASS" if all(max(a for a, b in v) - min(a for a, b in v) <= 1e-9 and max(b for a, b in v) - min(b for a, b in v) <= 1e-9 for v in by.values()) else "FAIL", "alternative orderings leave total recovery and closing stock unchanged when all claims are held by NFC (120 x 3)")
S = R("Setoff_Diagnostic.csv")
add("C10", "PASS" if all(n(r["executed_identified_flags"]) == 0 for r in S) and any(n(r["upper_bound"]) > 0 for r in S) else "FAIL", "setoff executed 0 with unidentified flags; upper bound reported")
P = R("Purchase_Scenario.csv"); add("C11", "PASS" if max(abs(n(r["stock_conservation_residual"])) for r in P) <= 1e-9 else "FAIL", "purchase scenario conserves total claim stock (120 rows)")
bad = [r for r in P if n(r["scenario_purchase_cash"]) > 29.684 + 1e-9]
add("C12", "PASS" if not bad else "FAIL", "scenario purchase never above its artificial cap")
T = R("Trade_Finance_Window.csv"); add("C13", "INFO", "trade-finance advance over claim stock in 2041 (SQ,F,N3,N3rep)", " / ".join(f'{n(r["advance_over_stock"]):.4f}' for r in T if r["year"] == "2041"))
FA = R("Financial_Account_Scale.csv"); rat = [n(r["ratio"]) for r in FA if int(r["year"]) >= 2031]
add("C14", "INFO", "model export-stock increase / observed 2025 net external-asset acquisition, 2031-2055 (min/max)", f"{min(rat):.2f}/{max(rat):.2f}")
SC = R("Scale_Versus_Observed.csv"); add("C15", "INFO", "model export unpaid / observed IIP trade credit asset in 2041 (4 policies)", " / ".join(f'{n(r["ratio"]):.1f}' for r in SC if r["year"] == "2041"))
wk = C.rows(inp, "w5", "Results/Native_Checks.csv"); add("C16", "INFO", "Work native checks rows read (input fact)", str(len(wk)))
tmp = tempfile.mkdtemp(); subprocess.run([sys.executable, "-I", "-B", os.path.join(here, "analyze.py"), inp, tmp], check=True, capture_output=True)
same = all(filecmp.cmp(os.path.join(tmp, f), os.path.join(dv, "Results", f), shallow=False) for f in os.listdir(tmp))
add("C17", "PASS" if same and len(os.listdir(tmp)) == 14 else "FAIL", "analyze.py rerun byte-identical", str(len(os.listdir(tmp))))
with open(os.path.join(dv, "Results", "Checks.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, lineterminator="\n"); w.writerow(["id", "result", "check", "value"]); w.writerows(res)
for r in res: print(*r, sep=" | ")
print({k: sum(r[1] == k for r in res) for k in ("PASS", "INFO", "FAIL")}); sys.exit(1 if any(r[1] == "FAIL" for r in res) else 0)
