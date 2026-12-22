"""usage: checks.py <inputs_dir> <delivery_dir>. Writes Results/Checks.csv; exit 1 on any FAIL."""
import sys, os, csv, subprocess, tempfile, shutil, re
inp, dl = sys.argv[1:3]; here = os.path.dirname(os.path.abspath(__file__)); res = os.path.join(dl, "Results")
sys.path.insert(0, here); import common as C
rd = lambda n: list(csv.DictReader(open(os.path.join(res, n), newline="", encoding="utf-8")))
out = []
def chk(cid, desc, ok, detail, info=False): out.append([cid, desc, ("INFO" if info else "PASS") if ok else "FAIL", detail])
f = lambda x: format(x, ".6e")
s = open(os.path.join(dl, "Data", "Input_Sources.csv")).read().splitlines()[1:]
chk("C01", "all fixed inputs identical to git blobs", len(s) == len(C.USED) == 29 and all("IDENTICAL_TO_GIT_BLOB" in l for l in s), f"{len(s)} rows")
tot = {}
for t in ("tests_wc", "tests_contract", "tests_row", "tests_ext", "tests_intl", "tests_plan", "tests_prev"):
    m = re.search(r"tests (\d+)/(\d+)", open(os.path.join(dl, "Logs", t + ".log")).read()); tot[t] = (int(m.group(1)), int(m.group(2)))
chk("C02", "hand tests all pass (53/47/69/48/141/117/106 = 581)", all(a == b for a, b in tot.values()) and [b for a, b in tot.values()] == [53, 47, 69, 48, 141, 117, 106], str(tot))
src = os.path.join(inp, "cv", C.FIXED["cv"][1], "Code")
bad = [n for n in C.CODE if open(os.path.join(dl, "Code", n + ".py"), "rb").read() != open(os.path.join(src, n + ".py"), "rb").read()]
chk("C03", "reused code byte-identical to fixed Claude delivery", not bad, str(bad))
tmp = tempfile.mkdtemp(); subprocess.run([sys.executable, "-I", "-B", os.path.join(here, "analyze.py"), inp, tmp], check=True)
names = sorted(os.listdir(tmp)); same = all(open(os.path.join(tmp, n), "rb").read() == open(os.path.join(res, n), "rb").read() for n in names)
chk("C04", "analyze rerun byte-identical, exactly 14 outputs", same and len(names) == 14, f"{len(names)} files")
RP = rd("Chain_Replay.csv"); m = max(float(r["max_abs_diff"]) for r in RP)
chk("C05", "workingcap.fund_chain reproduces the Work ledger (377 run-years) and lagged expectation equals prior-year cash", m <= 1e-9 and all(r["rows"] == "377" for r in RP), f(m))
FT = rd("Floor_Formula_Trace.csv"); m = max(abs(float(r["implied_level_coefficient_floor_n"]) - 0.3) for r in FT)
chk("C06", "legacy floor = 0.3 x BOJ NFC deposit/600 x prior nominal GDP in all ledger rows (<=1e-9)", m <= 1e-9 and len(FT) == 377, f(m) + f" ({len(FT)} rows)")
OD = rd("OpCash_Decomposition.csv"); m = max(abs(float(r["identity_residual(op-(IF+gap))"])) for r in OD)
chk("C07", "operating cash = pre-tax income IF + cash gap (<=1e-9)", m <= 1e-9, f(m) + f" ({len(OD)} rows)")
G = rd("Gap_placeholder.csv") if False else None
OB = {(r["period"], r["item"]): r for r in rd("Observed_Corporate_Ratios.csv")}
mof = {(r["item"], r["period"]): float(r["value"]) for r in C.rows(inp, "ps", "Data/Extracted/MOF_r6.csv")}
d = (mof[("現金・預金", "2024")] / (mof[("売上高", "2024")] - mof[("営業利益", "2024")])) * 365.0
chk("C08", "observed cash-over-outflow days recomputed independently from raw MOF cells", abs(float(OB[("2024", "cash_over_outflow_days")]["value"]) - d) <= 1e-9, f"{d:.6f} days")
FC = rd("Floor_Coverage_Equivalence.csv"); chk("C09", "legacy floor expressed as coverage days of observed-scale outflows", True, FC[2]["value"] + " days (interpretation only)", info=True)
td = tempfile.mkdtemp(); shutil.copytree(inp, os.path.join(td, "i")); pth = os.path.join(td, "i", "w7", C.FIXED["w7"][1], "Results/Corporate_Funding_Ledger.csv")
rr = list(csv.DictReader(open(pth, newline=""))); fl = list(rr[0].keys())
for r in rr:
    if int(r["year"]) >= 2050: r["operating_cash"] = repr(float(r["operating_cash"]) * 1.37)
with open(pth, "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=fl, lineterminator="\n"); w.writeheader(); w.writerows(rr)
t2 = os.path.join(td, "o"); subprocess.run([sys.executable, "-I", "-B", os.path.join(here, "analyze.py"), os.path.join(td, "i"), t2], check=True)
E1 = rd("Expectation_Error.csv"); E2 = list(csv.DictReader(open(os.path.join(t2, "Expectation_Error.csv"))))
chk("C10", "future-information blocking: perturbing 2050+ cash leaves expectations for years <=2050 equal and changes later ones", all(a["expected_at_opening"] == b["expected_at_opening"] for a, b in zip(E1, E2) if int(a["year"]) <= 2050) and any(a["expected_at_opening"] != b["expected_at_opening"] for a, b in zip(E1, E2) if int(a["year"]) >= 2051), "x1.37")
L = {(r["case"], int(r["year"])): r for r in C.rows(inp, "w7", "Results/Corporate_Funding_Ledger.csv")}
FCn = rd("Funding_Chain_Candidates.csv")
chk("C11", "no unfounded credit: budget - own funds - legacy room <= approval in every candidate row", all(float(r["budget"]) - float(r["own_funds"]) - float(L[(r["case"], int(r["year"]))]["legacy_room"]) <= float(r["approval_held_fixed"]) + 1e-9 for r in FCn), f"{len(FCn)} rows")
chk("C12", "own funds and budget non-negative in every candidate row", all(float(r["own_funds"]) >= -1e-12 and float(r["budget"]) >= -1e-12 for r in FCn), f"{len(FCn)} rows")
res_ = [abs(float(r["gap_unidentified_residual"])) for r in OD]
chk("C13", "cash-gap residual retained, not plugged (rows with |residual|>1 trn)", True, f"{sum(1 for x in res_ if x > 1)}/{len(res_)} rows; max {f(max(res_))}", info=True)
ef = [r for r in C.rows(inp, "w7", "Results/Fixed_M1_M7_Trace.csv") if r["case"] == "EF_BOTH" and 2039 <= int(r["year"]) <= 2043]; mx = max(float(r["row_current_export_cash"] or 0) for r in ef)
chk("C14", "window 2039-43 ROW current export cash numerically zero (maintained correction 1.93 -> 1.93e-14)", mx <= 1e-12 and len(ef) == 5, "max " + f(mx), info=True)
cn = rd("Correction_Notice.csv"); chk("C15", "correction 1.93 -> 1.93e-14 maintained", any("1.93e-14" in r["corrected_value"] for r in cn), f"{len(cn)} rows")
B = rd("Branch_2041_Static.csv"); chk("C16", "2041 branches labelled static, none preferred", len(B) == 4 and all("STATIC" in r["status"] for r in B), "4 rows", info=True)
chk("C17", "no extra primary fetch recorded", any(r["source"] == "extra primary fetch" for r in rd("Sources.csv")), "Sources.csv", info=True)
with open(os.path.join(res, "Checks.csv"), "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh, lineterminator="\n"); w.writerow(["id", "check", "result", "detail"]); w.writerows(out)
c = {k: sum(1 for o in out if o[2] == k) for k in ("PASS", "INFO", "FAIL")}; print(c); sys.exit(1 if c["FAIL"] else 0)
