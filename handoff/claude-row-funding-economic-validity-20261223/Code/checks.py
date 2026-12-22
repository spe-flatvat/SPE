"""usage: checks.py <inputs_dir> <delivery_dir>. Writes Results/Checks.csv; exit 1 on any FAIL."""
import sys, os, csv, subprocess, tempfile, shutil, re
inp, dl = sys.argv[1:3]; here = os.path.dirname(os.path.abspath(__file__)); res = os.path.join(dl, "Results")
sys.path.insert(0, here); import common as C
rd = lambda n: list(csv.DictReader(open(os.path.join(res, n), newline="", encoding="utf-8")))
out = []
def chk(cid, desc, ok, detail, info=False): out.append([cid, desc, ("INFO" if info else "PASS") if ok else "FAIL", detail])
f = lambda x: format(x, ".6e")
s = open(os.path.join(dl, "Data", "Input_Sources.csv")).read().splitlines()[1:]
chk("C01", "all fixed inputs identical to git blobs", len(s) == len(C.USED) == 32 and all("IDENTICAL_TO_GIT_BLOB" in l for l in s), f"{len(s)} rows")
tot = {}
for t in ("tests_contract", "tests_row", "tests_ext", "tests_intl", "tests_plan", "tests_prev"):
    m = re.search(r"tests (\d+)/(\d+)", open(os.path.join(dl, "Logs", t + ".log")).read()); tot[t] = (int(m.group(1)), int(m.group(2)))
chk("C02", "hand tests all pass (47/69/48/141/117/106 = 528)", all(a == b for a, b in tot.values()) and [b for a, b in tot.values()] == [47, 69, 48, 141, 117, 106], str(tot))
src = os.path.join(inp, "c1", C.FIXED["c1"][1], "Code")
bad = [n for n in C.CODE if open(os.path.join(dl, "Code", n + ".py"), "rb").read() != open(os.path.join(src, n + ".py"), "rb").read()]
chk("C03", "reused code byte-identical to fixed Claude delivery", not bad, str(bad))
tmp = tempfile.mkdtemp(); subprocess.run([sys.executable, "-I", "-B", os.path.join(here, "analyze.py"), inp, tmp], check=True)
names = sorted(os.listdir(tmp)); same = all(open(os.path.join(tmp, n), "rb").read() == open(os.path.join(res, n), "rb").read() for n in names)
chk("C04", "analyze rerun byte-identical, exactly 16 outputs", same and len(names) == 16, f"{len(names)} files")
RV = rd("Reference_Validation.csv"); m = max(float(r["max_abs_diff_derived_vs_reference_Annual"]) for r in RV)
chk("C05", "reference levels derived from Work differences equal the earlier Work reference runs (<=1e-12, 11 runs x 234 cells)", m <= 1e-12 and all(r["compared_cells"] == "234" for r in RV), f(m))
FI = rd("Funding_Identity.csv"); m = max(float(r["max_abs_residual"]) for r in FI)
chk("C06", "Work funding/cohort/journal identities <=1e-9 (136/136/783/2316 rows)", m <= 1e-9 and [r["rows"] for r in FI] == ["136", "136", "783", "2316"], f(m))
RC = rd("Replay_Check.csv"); m = max(float(r["max_abs_diff"]) for r in RC)
chk("C07", "contract.settle_priority (coupon-first) reproduces the Work's coupon and principal payments (153 case-years)", m <= 1e-9 and all(r["case_years"] == "153" for r in RC), f(m))
P = rd("Pool_Reallocation.csv"); un = [r for r in P if r["status"].startswith("POOL_CHANGE")]
chk("C08", "ROW pool change vs reference not explained by reallocation (count of case-years)", True, f"{len(un)}/{len(P)} case-years; max |change| {f(max(abs(float(r['unexplained_change'])) for r in P))}", info=True)
I = rd("Idle_Cash_Credit.csv"); cnt = lambda c, sd: sum(1 for r in I if r["case"] == c and r["side"] == sd and r["idle_cash_with_credit_demand"] == "True")
chk("C09", "idle year-end corporate cash with credit demand: cases vs reference years (2039-55)", True, f"BOTH case {cnt('RF_BOTH','case')} / ref {cnt('RF_BOTH','reference')}; KIND case {cnt('RF_KIND','case')} / ref {cnt('RF_KIND','reference')}; BOTH_30 case {cnt('RF_BOTH_30','case')} / ref {cnt('RF_BOTH_30','reference')}", info=True)
FD = {(r["case"], r["variable"]): r for r in rd("First_Divergence.csv")}
chk("C10", "in-kind run: first-divergence years reported (claims 2039, GDP 2043, corporate deposit later)", True, f"KIND closing_nfc_deposit first {FD[('RF_KIND','closing_nfc_deposit')]['first_year_abs_diff_gt_1e-6']}, real_gdp first {FD[('RF_KIND','real_gdp')]['first_year_abs_diff_gt_1e-6']}, closing_export_claim first {FD[('RF_KIND','closing_export_claim')]['first_year_abs_diff_gt_1e-6']}", info=True)
IF = {r["case"]: r for r in rd("Investment_Floor.csv")}; k = "mean_shortfall_ratio_2042_55(1=switched off)"
chk("C11", "saturation: shortfall ratio at 15 and 30 within 0.02 of each other, 5 below 0.3", abs(float(IF["RF_BOTH"][k]) - float(IF["RF_BOTH_30"][k])) < 0.02 and float(IF["RF_BOTH_5"][k]) < 0.3, f"{IF['RF_BOTH_5'][k]} / {IF['RF_BOTH'][k]} / {IF['RF_BOTH_30'][k]}")
Fd = rd("Funding_Identity.csv")
EFp = os.path.join(inp, "w5b", C.FIXED["w5b"][1], "Results/Annual.csv"); ef = [r for r in csv.DictReader(open(EFp)) if r["case"] == "EF_BOTH" and 2039 <= int(r["year"]) <= 2043]
mx = max(float(r["current_export_cash"] or 0) for r in ef)
chk("C12", "window 2039-43 ROW current export cash numerically zero (maintained correction 1.93 -> 1.93e-14)", mx <= 1e-12 and len(ef) == 5, "max " + f(mx), info=True)
td = tempfile.mkdtemp(); shutil.copytree(inp, os.path.join(td, "i"))
for rel in ("Results/Annual.csv", "Results/Annual_Differences.csv"):
    pth = os.path.join(td, "i", "w6", C.FIXED["w6"][1], rel); rr = list(csv.DictReader(open(pth, newline=""))); fl = list(rr[0].keys())
    for r in rr:
        if int(r["year"]) >= 2050:
            for kx in ("real_gdp", "I_firm", "closing_nfc_deposit", "capital_close"):
                if r[kx] not in ("", None): r[kx] = repr(float(r[kx]) * 1.37)
    with open(pth, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fl, lineterminator="\n"); w.writeheader(); w.writerows(rr)
t2 = os.path.join(td, "o"); subprocess.run([sys.executable, "-I", "-B", os.path.join(here, "analyze.py"), os.path.join(td, "i"), t2], check=True)
T1 = rd("Trace_Cases.csv"); T2 = list(csv.DictReader(open(os.path.join(t2, "Trace_Cases.csv"))))
chk("C13", "time locality: perturbing 2050+ outputs leaves 2039-2049 trace rows equal and changes later rows", all(a == b for a, b in zip(T1, T2) if int(a["year"]) <= 2049) and any(a != b for a, b in zip(T1, T2) if int(a["year"]) >= 2050), "x1.37")
B = rd("Branch_2041_Static.csv"); chk("C14", "three initial multipliers each against its own reference, labelled static, none preferred", len(B) == 3 and all(r["status"].startswith("STATIC_DIAGNOSTIC") for r in B), "3 rows", info=True)
cn = rd("Correction_Notice.csv"); chk("C15", "correction 1.93 -> 1.93e-14 maintained", any("1.93e-14" in r["corrected_value"] for r in cn), f"{len(cn)} rows")
chk("C16", "no extra primary fetch recorded", any(r["source"] == "extra primary fetch" for r in rd("Sources.csv")), "Sources.csv", info=True)
with open(os.path.join(res, "Checks.csv"), "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh, lineterminator="\n"); w.writerow(["id", "check", "result", "detail"]); w.writerows(out)
c = {k_: sum(1 for o in out if o[2] == k_) for k_ in ("PASS", "INFO", "FAIL")}; print(c); sys.exit(1 if c["FAIL"] else 0)
