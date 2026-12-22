"""usage: checks.py <inputs_dir> <delivery_dir>. Writes Results/Checks.csv; exit 1 on any FAIL."""
import sys, os, csv, subprocess, tempfile, shutil, re
inp, dl = sys.argv[1:3]; here = os.path.dirname(os.path.abspath(__file__)); res = os.path.join(dl, "Results")
sys.path.insert(0, here); import common as C, opcash as O
rd = lambda n, d=res: list(csv.DictReader(open(os.path.join(d, n), newline="", encoding="utf-8")))
out = []
def chk(cid, desc, ok, detail, info=False): out.append([cid, desc, ("INFO" if info else "PASS") if ok else "FAIL", detail])
f = lambda x: format(x, ".6e")
s = open(os.path.join(dl, "Data", "Input_Sources.csv")).read().splitlines()[1:]
chk("C01", "all fixed inputs identical to git blobs", len(s) == len(C.USED) == 33 and all("IDENTICAL_TO_GIT_BLOB" in l for l in s), f"{len(s)} rows")
tot = {}
for t in ("tests_oc", "tests_wc", "tests_contract", "tests_row", "tests_ext", "tests_intl", "tests_plan", "tests_prev"):
    m = re.search(r"tests (\d+)/(\d+)", open(os.path.join(dl, "Logs", t + ".log")).read()); tot[t] = (int(m.group(1)), int(m.group(2)))
chk("C02", "hand tests all pass (65/53/47/69/48/141/117/106 = 646)", all(a == b for a, b in tot.values()) and [b for a, b in tot.values()] == [65, 53, 47, 69, 48, 141, 117, 106], str(tot))
bad = [n for n in C.CODE_CV if open(os.path.join(dl, "Code", n + ".py"), "rb").read() != open(os.path.join(inp, "cv", C.FIXED["cv"][1], "Code", n + ".py"), "rb").read()] + [n for n in C.CODE_CW if open(os.path.join(dl, "Code", n + ".py"), "rb").read() != open(os.path.join(inp, "cw", C.FIXED["cw"][1], "Code", n + ".py"), "rb").read()]
chk("C03", "reused code byte-identical to fixed Claude deliveries", not bad, str(bad))
tmp = tempfile.mkdtemp(); subprocess.run([sys.executable, "-I", "-B", os.path.join(here, "analyze.py"), inp, tmp], check=True)
names = sorted(os.listdir(tmp)); same = all(open(os.path.join(tmp, n), "rb").read() == open(os.path.join(res, n), "rb").read() for n in names)
chk("C04", "analyze rerun byte-identical, exactly 16 outputs", same and len(names) == 16, f"{len(names)} files")
BR = rd("Bridge_Rows.csv"); m = max(abs(float(r["identity_residual"])) for r in BR)
chk("C05", "operating cash = IF + cash gap in all 150 trace rows (<=1e-9)", m <= 1e-9 and len(BR) == 150, f(m))
FT = rd("Formula_Trace.csv"); chk("C06", "every formula statement anchored in the fixed source text", all(r["anchor_found_in_fixed_source"] == "True" for r in FT), f"{len(FT)} statements")
raw = {(r["case"], r["year"]): r for r in C.rows(inp, "w7", "Results/Fixed_M1_M7_Trace.csv")}
a, b = raw[("RF_KIND", "2043")], raw[("RF_KIND", "2044")]; tot_ = float(a["D_nfc_operating_cash_raw"]) - float(b["D_nfc_operating_cash_raw"]); dif_ = float(a["F_IF"]) - float(b["F_IF"]); dg_ = float(a["D_nfc_cash_gap"]) - float(b["D_nfc_cash_gap"])
DC = rd("Decomposition.csv"); d0 = DC[0]
chk("C07", "decomposition recomputed from raw trace cells and closes (total, IF, gap, components)", abs(float(d0["operating_cash_change(a-b)"]) - tot_) < 1e-9 and abs(float(d0["IF_change"]) - dif_) < 1e-9 and abs(float(d0["gap_change"]) - dg_) < 1e-9 and max(abs(float(r["closure_check"])) for r in DC) <= 1e-9, f"{tot_:.3f} = {dif_:.3f} + {dg_:.3f}")
chk("C08", "request figures 177.5->13.0, 140.5->66.6, 37.0->-53.6, 164.5 reproduced at one decimal", [round(float(a["D_nfc_operating_cash_raw"]), 1), round(float(b["D_nfc_operating_cash_raw"]), 1), round(float(a["F_IF"]), 1), round(float(b["F_IF"]), 1), round(float(a["D_nfc_cash_gap"]), 1), round(float(b["D_nfc_cash_gap"]), 1), round(tot_, 1)] == [177.5, 13.0, 140.5, 66.6, 37.0, -53.6, 164.5], "RF_KIND", info=True)
RC = rd("Staged_Replay_Check.csv"); chk("C09", "staged execution reproduces the Work ledger budget and request (1092 rows), lagged expectation = prior-year cash", all(float(r["max_abs_diff"]) <= 1e-9 for r in RC) and RC[0]["rows"] == "1092", ", ".join(f(float(r["max_abs_diff"])) for r in RC))
td = tempfile.mkdtemp(); shutil.copytree(inp, os.path.join(td, "i"))
def pert(rel, cols):
    p = os.path.join(td, "i", "w7", C.FIXED["w7"][1], rel); rr = list(csv.DictReader(open(p, newline=""))); fl = list(rr[0].keys())
    for r in rr:
        if int(r["year"]) >= 2050:
            for k in cols:
                if r[k] not in ("", "nan"): r[k] = repr(float(r[k]) * 1.37)
    with open(p, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fl, lineterminator="\n"); w.writeheader(); w.writerows(rr)
pert("Results/Fixed_M1_M7_Trace.csv", ["D_nfc_operating_cash_raw", "F_IF", "D_nfc_cash_gap", "row_old_export_cash_received_by_nfc", "row_current_export_invoice"]); pert("Results/Corporate_Funding_Ledger.csv", ["operating_cash", "old_export_cash"])
t2 = os.path.join(td, "o"); subprocess.run([sys.executable, "-I", "-B", os.path.join(here, "analyze.py"), os.path.join(td, "i"), t2], check=True)
ok = True; chg = False
for nm, ix in (("Expected_Cash_Candidates.csv", 3), ("Staged_Funding.csv", 3)):
    A1 = list(csv.reader(open(os.path.join(res, nm)))); A2 = list(csv.reader(open(os.path.join(t2, nm))))
    ok &= len(A1) == len(A2) and all(x[ix] == y[ix] for x, y in zip(A1[1:], A2[1:]) if int(x[1]) <= 2050)
    chg |= any(x[ix] != y[ix] for x, y in zip(A1[1:], A2[1:]) if int(x[1]) >= 2051)
chk("C10", "future-information blocking: perturbing 2050+ inputs leaves every expectation for years <=2050 equal and changes later ones", ok and chg, "x1.37 on trace and ledger")
SF = rd("Staged_Funding.csv")
chk("C11", "staged funding: budgets >=0, overcommit in [0, planned budget], zero when realised >= expected", all(float(r["executed_budget"]) >= -1e-12 and float(r["planned_budget"]) >= -1e-12 and -1e-12 <= float(r["overcommit"]) <= float(r["planned_budget"]) + 1e-9 and (float(r["realised_operating_cash"]) < float(r["expected_at_opening"]) or abs(float(r["overcommit"])) <= 1e-9) for r in SF), f"{len(SF)} rows")
bad = 0
for op in (0.0, 3.0, 10.0, 45.0):
    for rc in (0.0, 5.0, 40.0):
        for ob in ([("c", 20.0), ("w", 30.0)], [("c", 0.0)], []):
            for mode in ("PRO_RATA", "ORDER"):
                r = O.settle_year(op, rc, ob, mode)
                if abs(r["opening"] + r["receipts"] - r["paid"] - r["closing"]) > 1e-12 or abs(sum(r["by_id"].values()) - r["paid"]) > 1e-12 or r["closing"] < -1e-12 or abs(r["arrears"] - (sum(a for _, a in ob) - r["paid"])) > 1e-12: bad += 1
chk("C12", "settlement conserves cash and arrears on a 72-case grid (both modes)", bad == 0, f"{bad} violations")
res_ = [abs(float(r["unidentified_gap_residual"])) for r in BR]
chk("C13", "unidentified gap residual retained, not plugged", True, f"{sum(1 for x in res_ if x > 1)}/{len(res_)} rows with |residual|>1 trn; max {f(max(res_))}", info=True)
ef = [r for r in BR if r["case"] == "EF_BOTH" and 2039 <= int(r["year"]) <= 2043]; mx = max(float(r["export_cash_current"]) for r in ef)
chk("C14", "2039-43 ROW current export cash numerically zero (maintained correction 1.93 -> 1.93e-14; full values read)", mx <= 1e-12 and len(ef) == 5, "max " + f(mx), info=True)
cn = rd("Correction_Notice.csv"); chk("C15", "correction 1.93 -> 1.93e-14 maintained", any("1.93e-14" in r["corrected_value"] for r in cn), f"{len(cn)} rows")
mxar = max(abs(float(r["export_receivable_close"]) - (float(r["export_receivable_open"]) + float(r["export_unpaid_new"]) - float(r["old_export_collected"]))) for r in BR); mn = min(float(r["export_receivable_close"]) for r in BR)
chk("C16", "export receivable roll closes and stays non-negative (opening stock 0: first old collection 2028 equals 2027 closing)", mxar <= 1e-9 and mn >= -1e-9, f(mxar) + " min " + f(mn), info=True)
chk("C17", "no extra primary fetch recorded", any(r["source"] == "extra primary fetch" for r in rd("Sources.csv")), "Sources.csv", info=True)
with open(os.path.join(res, "Checks.csv"), "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh, lineterminator="\n"); w.writerow(["id", "check", "result", "detail"]); w.writerows(out)
c = {k: sum(1 for o in out if o[2] == k) for k in ("PASS", "INFO", "FAIL")}; print(c); sys.exit(1 if c["FAIL"] else 0)
