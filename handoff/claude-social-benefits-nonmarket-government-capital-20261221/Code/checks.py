"""Independent checks of the delivered CSVs.  usage: checks.py <inputs_dir> <results_dir> <data_dir> <out_csv>"""
import sys, os, csv
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
inp, res, data, outp = sys.argv[1:5]
rd = lambda n, d=res: list(csv.DictReader(open(os.path.join(d, n), encoding="utf-8")))
f = lambda x: float(x) if x not in ("", None) else float("nan")
O = []
def chk(cid, desc, status, detail): O.append([cid, desc, status, detail])
def tol(cid, desc, val, t=1e-9, info_if_fail=False):
    ok = abs(val) <= t; chk(cid, desc, "PASS" if ok else ("INFO" if info_if_fail else "FAIL"), f"value={val:.3e} tol={t:.0e}")
src = rd("Input_Sources.csv", data); chk("C01", "all fixed inputs byte-identical to git blobs", "PASS" if all(r["result"] == "IDENTICAL_TO_GIT_BLOB" for r in src) else "FAIL", f"{sum(r['result']=='IDENTICAL_TO_GIT_BLOB' for r in src)}/{len(src)}")
wf = {r["item"]: r for r in rd("UNID_Remaining_Waterfall_2026.csv")}
tol("C02", "waterfall: GOV residual + SS_OTH cash - non-tax = UNID deposit", f(wf["check: components - deposit"]["value_trn"]))
th = rd("Anchor_Three_Transfers.csv", os.path.join(inp, "wk", C.FIXED["wk"][1], "Results"))
vals = {}
for r in th:
    if r["variant"] == "ANCHOR_DIAGNOSTIC": vals.setdefault(r["flow"], set()).add(round(f(r["cash"]), 9))
chk("C03", "three settlements identical across the four series", "PASS" if all(len(v) == 1 for v in vals.values()) else "FAIL", str({k: sorted(v) for k, v in vals.items()}))
dp = rd("Anchor_Deposit_and_Financing.csv", os.path.join(inp, "wk", C.FIXED["wk"][1], "Results"))
u = {(r["series"], r["variant"]): f(r["close_asset"]) for r in dp if r["sector"] == "UNID"}
chk("C04", "UNID deposit 2026 identical across series (diagnostic) and fixed", "PASS" if len({round(v, 9) for k, v in u.items() if k[1] == "ANCHOR_DIAGNOSTIC"}) == 1 and len({round(v, 9) for k, v in u.items() if k[1] == "FIXED"}) == 1 else "FAIL", f"diag={u[('SQ_ANCHOR','ANCHOR_DIAGNOSTIC')]:.9f} fixed={u[('SQ_ANCHOR','FIXED')]:.9f}")
fr = [r for r in rd("Anchor_Fiscal_Rules.csv", os.path.join(inp, "wk", C.FIXED["wk"][1], "Results")) if r["series"] == "SQ_ANCHOR"][0]
tol("C05", "UNID reduction fixed->diagnostic = identified demand (51.403037)", (u[("SQ_ANCHOR", "FIXED")] - u[("SQ_ANCHOR", "ANCHOR_DIAGNOSTIC")]) - f(fr["identified_demand"]), 1e-9)
tx = [r for r in rd("Anchor_Transactions.csv", os.path.join(inp, "wk", C.FIXED["wk"][1], "Results")) if r["series"] == "SQ_ANCHOR" and r["variant"] == "ANCHOR_DIAGNOSTIC"]
g = lambda it, k="accrued": sum(f(r[k]) for r in tx if r["item"] == it)
rec = f(fr["government_outlay_original"]) - g("gov_social_assistance_cash_identified") - g("gov_current_transfer_abroad_identified") - f(fr["public_wage"]) - f(fr["public_employer"]) - f(fr["public_domestic_supplies"]) - g("gov_expenditure_unclassified_payee")
tol("C06", "2026 outlay = assistance + abroad + wage + employer + domestic supplies + residual-to-UNID", rec)
for r in rd("Evidence_Regular_Rule_Tie.csv"):
    if r["id"] in ("E1", "E2", "E3", "E4"): tol("C07" + r["id"], r["statement"][:70], f(r["difference"]), 1e-9)
tie = {r["id"]: r for r in rd("Evidence_Regular_Rule_Tie.csv")}
chk("C08", "2026/2027 total ratio lies between payroll and supplies ratios", "PASS" if tie["E8"]["value_a"] == "True" else "FAIL", f"{f(tie['E5']['value_a']):.6f} in [{f(tie['E6']['value_a']):.6f},{f(tie['E7']['value_a']):.6f}]")
sh = [f(tie[k]["value_a"]) for k in ("E10", "E11", "E12", "E13", "E14")]
tol("C09", "import share identical across 2026 Work input and four 2027 rules", max(sh) - min(sh), 1e-6)
tr = {r["item"]: f(r["value_trn"]) for r in rd("Capital_CFC_Trace.csv")}
tol("C10", "block closure: (R - unmapped - imputed) vs (capex est + not-purchase est)", tr["block_minus_(capex_est+not_purchase_est)"], 5e-3, True)
sc = rd("Scenario_Deposit_Effects_2026.csv")
for r in sc: tol("C11" + r["scenario"][:2], f"deposit effects net to 0 across holders ({r['scenario']})", f(r["sum_effects"]), 1e-9)
chk("C12", "demand remainder stays non-negative in every scenario", "PASS" if all(f(r["demand_remainder_after"]) >= 0 for r in sc) else "FAIL", f"min={min(f(r['demand_remainder_after']) for r in sc):.6f}")
cd = {r["id"]: r for r in rd("Candidates_2026.csv")}
ssr = [r for r in tx if r["item"] == "ss_inkind_nonmarket_provision_unclassified"][0]
tol("C13a", "C3a+C3b accrued = gross capital estimate", f(cd["C3a"]["accrued"]) + f(cd["C3b"]["accrued"]) - tr["2026_gross_capital_estimate_payroll_ratio"])
tol("C13b", "C4a+C4b accrued = SS_OTH non-market accrued", f(cd["C4a"]["accrued"]) + f(cd["C4b"]["accrued"]) - f(ssr["accrued"]))
tol("C13c", "C4a+C4b cash = SS_OTH non-market cash", f(cd["C4a"]["cash"]) + f(cd["C4b"]["cash"]) - f(ssr["paid"]))
tol("C13d", "residual after C1-C3 equals not-purchase estimate", f(wf["  of which not-purchase payee unidentified (estimate)"]["value_trn"]) - (f(wf["GOV->UNID residual cash"]["value_trn"]) - f(cd["C1"]["accrued"]) - f(cd["C2"]["cash"]) - f(cd["C3a"]["cash"]) - f(cd["C3b"]["cash"])))
dg = rd("Debt_Gap_Decomposition_Annual.csv"); tol("C14", "debt-gap yearly identity residual (all anchors, all years)", max(abs(f(r["identity_residual"])) for r in dg), 1e-9)
sm = {r["anchor"]: r for r in rd("Debt_Gap_Summary.csv")}
for a, exp in (("SQ_ANCHOR", -41.377), ("F_ANCHOR", -2.725), ("N3_ANCHOR", -8.573), ("N3_BOTH_ANCHOR", -3.570)):
    tol("C15" + a[:6], f"2055 debt gap reproduces request value {exp}", f(sm[a]["gap_2055"]) - exp, 6e-4)
    tol("C16" + a[:6], f"{a}: PB + interest/other + unfunded = gap", f(sm[a]["cum_from_PB"]) + f(sm[a]["cum_from_interest_other"]) + f(sm[a]["cum_from_unfunded_need"]) - f(sm[a]["gap_2055"]), 1e-9)
for r in rd("Scope_Ledger_Consistency.csv"):
    tol(f"C17{r['series'][:3]}{r['year']}", "sum of scope funding_uncovered = annual uncovered_need; scope issuance = debt change", max(abs(f(r["sum_scope_funding_uncovered"]) - f(r["annual_uncovered_need"])), abs(f(r["sum_scope_net_issuance"]) - f(r["annual_debt_change"]))), 1e-9)
dup = {r["item"]: f(r["model_trn"]) for r in rd("Duplication_Test.csv")}
chk("C18", "duplication of SS non-market provision: bounds do not decide", "INFO", f"with: +{dup['difference WITH - observed']:.3f}; without: {dup['difference WITHOUT - observed']:.3f} (observed FY2024 vs model 2027)")
chk("C19", "implied interest+other (need+PB) vs scope net interest differs (definition offset of Annual gg_pb)", "INFO", "see Scope_Ledger_Consistency.csv; comparator series lack scope ledgers (None kept)")
chk("C20", "FY2024 central non-market in-kind is blank in source; derived = total - local - SS", "INFO", "Observed_InKind_By_Supplier.csv")
chk("C21", "ROW deposit would rise by candidate import payments (BOP closure not funded automatically)", "INFO", f"scenario SC ROW +{f(sc[3]['dep_ROW']):.6f}")
tests = rd("Test_Results.csv"); chk("C22", "artificial tests (hand vectors fixed beforehand)", "PASS" if all(r["result"] == "PASS" for r in tests) else "FAIL", f"{sum(r['result']=='PASS' for r in tests)}/{len(tests)}")
chk("C23", "NOT ACHIEVED: dynamic causality / native recomputation / acceptance of any candidate", "INFO", "static arithmetic only; no 43-series recompute; no adoption")
with open(outp, "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh, lineterminator="\n"); w.writerow(["id", "description", "status", "detail"]); w.writerows(O)
from collections import Counter
print(dict(Counter(r[2] for r in O))); sys.exit(0 if all(r[2] != "FAIL" for r in O) else 1)
