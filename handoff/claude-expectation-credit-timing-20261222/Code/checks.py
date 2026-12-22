"""usage: python3 -I -B checks.py <inputs_dir> <delivery_dir>"""
import sys, os, csv, subprocess, tempfile, filecmp
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, here)
import common as C
inp, dv = sys.argv[1:3]; R = lambda n: list(csv.DictReader(open(os.path.join(dv, "Results", n), encoding="utf-8")))
res = []
def add(i, kind, text, val=""): res.append([i, kind, text, val])
n = lambda s: float(s)
src = list(csv.DictReader(open(os.path.join(dv, "Data", "Input_Sources.csv")))); ok = sum(r["result"] == "IDENTICAL_TO_GIT_BLOB" for r in src)
add("C01", "PASS" if ok == len(src) == len(C.USED) else "FAIL", "fixed inputs identical to git blobs", f"{ok}/{len(src)}")
tl = open(os.path.join(dv, "Logs", "tests.log")).read().strip().split()[-1]; a, b = tl.split("/")
add("C02", "PASS" if a == b else "FAIL", "hand-vector tests (fixed before first run)", tl)
EE = R("Expectation_Error.csv"); d = max(n(r["abs_proxy_minus_native"]) for r in EE)
add("C03", "PASS" if d <= 1e-9 else "FAIL", "existing proxy prev x (1+g) equals native expected output (30 case-years)", f"max diff {d:.3g}")
cs = {r["case"]: r for r in C.rows(inp, "w3", "Results/Cases_2041.csv")}
e = max(abs(n([r for r in EE if r["case"] == tc and r["year"] == "2041"][0]["realised_output"]) - n(cs[cc]["real_gdp"])) for tc, cc in (("TIME_BOTH", "BOTH_BASE"), ("TIME_BOTH08", "BOTH_SEED08"), ("TIME_BOTH09", "BOTH_SEED09")))
add("C04", "PASS" if e <= 1e-6 else "FAIL", "realised 2041 output taken from next-year previous_output equals Cases_2041 real_gdp (3 branches)", f"max diff {e:.3g}")
ST = R("Branch_Stage_Table_2041.csv")
def val(c, v): return [r for r in ST if r["case"] == c and r["variable"] == v][0]["value"]
same = all(len({val(c, v) for c in ("TIME_BOTH", "TIME_BOTH08", "TIME_BOTH09")}) == 1 for v in ("previous_output", "previous_growth", "expected_output_proxy", "wanted_replacement_real"))
add("C05", "PASS" if same else "FAIL", "OPENING/EXPECT information identical across 2041 three branches (only realised stages differ)")
add("C06", "PASS" if all(r["value"] == "" and r["status"] == "UNIDENTIFIED" for r in ST if r["variable"] in ("expected_operating_cash", "ex_ante_committed_investment")) else "FAIL", "unidentified expected operating cash / committed investment kept blank (not zero-filled)")
PD = {r["item"]: r for r in R("Parameter_Decomposition.csv")}
add("C07", "PASS" if abs(n(PD["liq_min"]["value"]) - 0.13159428651214328) <= 1e-15 and abs(n(PD["LIQ_COST"]["value"]) - 0.18159428651214327) <= 1e-15 else "FAIL", "liq_min and LIQ_COST reproduced from cells P29/P40", PD["liq_min"]["value"])
LI = R("Liquidity_Identity_And_Slope.csv"); d1 = max(n(r["abs_diff"]) for r in LI)
add("C08", "PASS" if d1 <= 1e-6 else "FAIL", "opening free liquidity = R_open - m*D_open (20 rows)", f"max diff {d1:.3g}")
d2 = max(abs(n(r["recomputed_minus_table"]) - n(r["encumbrance_table"])) for r in LI)
add("C09", "PASS" if d2 <= 1e-6 else "FAIL", "screen free liquidity table = R_screen - m*D_screen - encumbrance (20 rows)", f"max diff {d2:.3g}")
nb = sum(r["opening_state"] == "BINDING_AT_OPENING" for r in LI); nd = sum(r["opening_state"] == "DEFICIT_AT_OPENING" for r in LI)
add("C10", "INFO", "rows whose opening free liquidity is ~0 (|free|<=1e-8) / negative", f"{nb} / {nd} of {len(LI)}")
LA = R("Lookahead_Audit.csv"); ex = [f'{r["series"][8:]}-{r["year"]}' for r in LA if r["classification"] == "APPROVAL_EXCEEDS_OPENING_CAP"]
add("C11", "INFO", "rows where same-year screen approval exceeds the opening-information cap (look-ahead dependence)", f"{len(ex)}: " + ";".join(ex))
SP = R("Same_Pool_Claims_2041.csv"); ok2 = all(n(r["paid_max_over_orderings"]) <= n(r["R2_funds"]) + 1e-9 and n(r["paid_max_over_orderings"]) <= n(r["principal_due"]) + 1e-9 for r in SP)
add("C12", "PASS" if ok2 else "FAIL", "ordered settlement never pays more than funds or due")
add("C13", "INFO", "(principal paid + investment cash part)/R2 funds for BASE/SEED08/SEED09", " / ".join(f'{n(r["(paid+cash_part)/R2_funds"]):.3f}' for r in SP))
LM = R("Local_Map_OneSided.csv"); rb = {(r["case"], r["side"]): n(r["spectral_radius_of_damped_block"]) for r in LM}
asym = max(abs(n(p["slope"]) - n(q["slope"])) for p in LM for q in LM if p["case"] == q["case"] and p["row_component"] == q["row_component"] and p["col_component"] == q["col_component"] and p["side"] == "+" and q["side"] == "-")
add("C14", "INFO", "local-map slope asymmetry (max |J+ - J-|) on 3 probed coordinates; damped-block spectral radius +/- for BOTH_BASE", f"{asym:.4g}; {rb[('BOTH_BASE','+')]:.4g}/{rb[('BOTH_BASE','-')]:.4g}")
SE = R("Seller_Expected_Receipts.csv"); bad = [r for r in SE if r["expected_accrued_A1"] == ""]
add("C15", "PASS" if not bad and len(SE) > 0 else "FAIL", "seller-specific expected receipts computed for every row (A1 flagged ASSUMPTION)", str(len(SE)))
cons = [r for r in SE if r["source"] == "CONSUMPTION"]; ce = sorted(abs(n(r["expected_over_realised_minus_1"])) for r in cons)
add("C16", "INFO", "A1 household-consumption expected receipts: median / max abs error", f"{ce[len(ce)//2]:.4g} / {ce[-1]:.4g}")
es = R("Expectation_Error_Summary.csv"); add("C17", "INFO", "existing-proxy error over 24 case-years with realised (min/max)", f'{n(es[1]["value"]):.4g}/{n(es[2]["value"]):.4g}')
wk = C.rows(inp, "w4", "Results/Fixed_Evidence_Checks.csv"); add("C18", "PASS" if all(r["passed"] == "True" for r in wk) else "FAIL", "Work fixed-evidence checks all passed (input fact)", f"{len(wk)}")
tmp = tempfile.mkdtemp(); subprocess.run([sys.executable, "-I", "-B", os.path.join(here, "analyze.py"), inp, tmp], check=True, capture_output=True)
same = all(filecmp.cmp(os.path.join(tmp, f), os.path.join(dv, "Results", f), shallow=False) for f in os.listdir(tmp))
add("C19", "PASS" if same and len(os.listdir(tmp)) == 13 else "FAIL", "analyze.py rerun is byte-identical", str(len(os.listdir(tmp))))
with open(os.path.join(dv, "Results", "Checks.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, lineterminator="\n"); w.writerow(["id", "result", "check", "value"]); w.writerows(res)
for r in res: print(*r, sep=" | ")
print({k: sum(r[1] == k for r in res) for k in ("PASS", "INFO", "FAIL")})
sys.exit(1 if any(r[1] == "FAIL" for r in res) else 0)
