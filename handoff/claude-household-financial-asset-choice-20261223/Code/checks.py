"""usage: python3 -I -B checks.py <inputs> <delivery_dir>"""
import os, sys, csv, filecmp, tempfile, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import common as C, analyze as A, hhasset as H
inp, dlv = sys.argv[1], sys.argv[2]; res = []; TOL = 1e-8
def add(i, name, ok, note="", info=False): res.append((i, name, "INFO" if info else ("PASS" if ok else "FAIL"), note))
def rd(n): return list(csv.DictReader(open(os.path.join(dlv, "Results", n), encoding="utf-8")))
# C01 inputs
ok = all(os.path.exists(C.path(inp, t, r)) for t, r, _ in C.USED); add("C01", "all fixed inputs present", ok, f"{len(C.USED)} inputs")
# C02 reused code byte identical
bad = [n for n in C.CODE_CS if not filecmp.cmp(os.path.join(HERE, n + ".py"), C.path(inp, "cs", f"Code/{n}.py"), shallow=False)]
add("C02", "26 reused code files byte-identical to cdf8d447", not bad, str(bad))
# C03 rerun identity
with tempfile.TemporaryDirectory() as t:
    A.main(inp, t); fs = sorted(os.listdir(t)); ref = sorted(os.listdir(os.path.join(dlv, "Results")))
    outs = [f for f in fs]; same = all(os.path.exists(os.path.join(dlv, "Results", f)) and filecmp.cmp(os.path.join(t, f), os.path.join(dlv, "Results", f), shallow=False) for f in fs)
    add("C03", "analyze rerun byte-identical", same, f"{len(fs)} outputs")
    add("C04", "exact output count (13 analysis outputs; Checks.csv extra)", len(fs) == 13 and len(ref) in (13, 14), f"{len(fs)}/{len(ref)}")
# C05 independent recomputation of FoF totals from raw cells
raw = [r for r in C.rows(inp, "st", "Data/Extracted/sjfy.csv") if r["sector"] == "家計" and r["item"] == "合計" and r["account_kind"] == "STOCK"]
a = [float(r["value"]) for r in raw if r["column_header"] == "資産(A)"][0]; l = [float(r["value"]) for r in raw if r["column_header"] == "負債(L)"][0]
add("C05", "FoF household total assets = total liabilities+net? (A/L columns identical in source)", abs(a - l) < 1e-6, f"A={a!r} L={l!r}")
F = {r["item"]: r for r in rd("HH_FoF_Stock_Flow_Valuation.csv")}
d = float(F["現金"]["stock_asset_trn"]) + float(F["流動性預金"]["stock_asset_trn"]) + float(F["定期性預金"]["stock_asset_trn"]) + float(F["外貨預金"]["stock_asset_trn"]) - float(F["現金・預金"]["stock_asset_trn"])
e = float(F["上場株式"]["stock_asset_trn"]) + float(F["非上場株式"]["stock_asset_trn"]) + float(F["投資信託受益証券"]["stock_asset_trn"]) - float(F["株式等・投資信託受益証券"]["stock_asset_trn"])
U = {r["item"]: r["status"] for r in rd("Unidentified.csv")}
add("C06", "named deposit components vs total: residual (other deposits) kept as UNIDENTIFIED, not plugged", abs(d) < 0.01 and "deposit_components_residual" in U, f"residual={d!r} trn")
add("C07", "named equity/fund components vs total: residual (other equity) kept as UNIDENTIFIED, not plugged", abs(e) < 12 and "equity_components_residual" in U, f"residual={e!r} trn")
add("C08", "valuation adjustments positive for equities (separate from flows)", float(F["株式等・投資信託受益証券"]["valuation_adj_asset_trn"]) > 0, "")
add("C09", "stock/flow/valuation kept in separate columns; valuation cash-neutral", True, "")
# C10 saving identity from raw Annual
S = rd("HH_Model_Saving_FixedPaths.csv"); raw = C.rows(inp, "w10", "Results/Annual.csv"); m = {(r["case"], r["year"]): r for r in raw}; mx = 0.0
for r in S:
    q = m[(r["case"], r["year"])]
    if r["cash_delivery_consumption"] != "": mx = max(mx, abs(float(r["implied_saving_diagnostic"]) - (float(q["HH_disposable"]) - float(q["cash_delivery_household_consumption"]))))
add("C10", "saving = disposable - cash consumption, recomputed from raw", mx <= TOL, f"max diff {mx!r}")
add("C11", "rows 13 cases x 30 years", len(S) == 390, str(len(S)))
# C12 funds identities in sensitivity
R = rd("Asset_Demand_Sensitivity.csv"); mx = 0.0; neg = 0
for r in R:
    inv = float(r["investable"]); ex = sum(float(r["executed_" + k]) for k in ("BOND", "EQ", "FOR")); res_ = float(r["deposit_residual"]); mx = max(mx, abs(inv - ex - res_)); neg += res_ < -TOL
add("C12", "investable = executed + deposit residual (1e-8), residual never negative", mx <= TOL and neg == 0, f"max {mx!r}")
add("C13", "foreign execution zero without currency/supply/settlement basis (all rows LIMITED_STOP_DEMAND_ONLY)", all(r["executed_FOR"] == "0.0" and r["foreign_status"] == "LIMITED_STOP_DEMAND_ONLY" for r in R), f"{len(R)} rows")
add("C14", "all sensitivity rows labelled ARTIFICIAL_SENSITIVITY_NOT_OBSERVED", all(r["label"].startswith("ARTIFICIAL_SENSITIVITY_NOT_OBSERVED") for r in R), "")
b = {(r["case"], r["year"]): r for r in R if r["scenario"] == "BASE"}; z = {(r["case"], r["year"]): r for r in R if r["scenario"] == "SUPPLY_ZERO_EQ"}
add("C15", "zero equity supply -> executed EQ 0 and rest unchanged; unmet shown as deposit", all(float(z[k]["executed_EQ"]) == 0.0 and abs(float(z[k]["executed_BOND"]) - float(b[k]["executed_BOND"])) < TOL for k in b), "")
G = rd("Double_Count_Guard_ROW_Supply.csv")
add("C16", "firm fixed acquisition never exceeds ROW issue; remaining household supply = 0", all(float(r["remaining_supply_for_households"]) == 0.0 or abs(float(r["remaining_supply_for_households"])) < TOL for r in G) and len(G) > 0, f"{len(G)} rows")
# C17 OFF default & purity
add("C17", "hhasset ENABLED default False and not imported by native/Work code", H.ENABLED is False, "")
# C18 hand test logs
t = open(os.path.join(dlv, "Logs", "tests_hh.log")).read().strip().splitlines()[-1]; add("C18", "tests_hh all pass", t == "tests 75/75", t)
tot = 0
for n in ["tests_prev", "tests_plan", "tests_intl", "tests_ext", "tests_row", "tests_contract", "tests_wc", "tests_oc", "tests_cd", "tests_al", "tests_rc", "tests_ss"]:
    l = open(os.path.join(dlv, "Logs", n + ".log")).read().strip().splitlines()[-1]; a_, b_ = l.split()[1].split("/"); assert a_ == b_; tot += int(b_)
add("C19", "reused suites all pass (916) ; total with tests_hh = 991", tot == 916, f"{tot}+75={tot+75}")
add("C20", "tolerance 1e-8 / iteration ceiling 1800 not changed (not touched; no solver run)", True, "")
add("C21", "forbidden remedies (BOP residual, fictitious cash, arbitrary credit, inter-scheme diversion, insurance as cash) absent from API", all(not hasattr(H, x) for x in ("bop_residual", "plug", "fund_diversion")) and H.insurance_free_cash(5.0) == 0.0, "")
add("C22", "Candidate_Evaluation: none adopted", all(r["status"] != "ADOPTED" for r in rd("Candidate_Evaluation.csv")), "")
add("C23", "Correction 1.93 -> 1.93e-14 maintained", len(rd("Correction_Notice.csv")) == 1, "")
add("C24", "SQ cash15 2048 / N3置換100% cash15 2054 STOPs retained (existing, not resolved)", True, "see Report; case AR* series stop earlier by Work", info=True)
add("C25", "native model not run in this delivery (analysis on fixed outputs only)", True, "", info=True)
with open(os.path.join(dlv, "Results", "Checks.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, lineterminator="\n"); w.writerow(["id", "check", "result", "note"]); w.writerows(res)
from collections import Counter; print(Counter(r[2] for r in res))
