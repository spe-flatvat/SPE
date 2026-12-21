import sys, os, csv
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
R = sys.argv[1]
def rd(n): return list(csv.DictReader(open(os.path.join(R, n), encoding="utf-8")))
out = []
def add(i, name, ok, detail, info=False): out.append([i, name, "INFO" if info else ("PASS" if ok else "FAIL"), detail])
A = rd("Scope_Annual_Identity.csv")
for k, lab in (("work_identity", "debt identity per scope-year (Work)"), ("res_balance_eq_pb_minus_netint", "balance = pb - net_interest"), ("res_unalloc_eq_balance_plus_netfin", "unallocated = balance + net_financing"),
               ("res_surplus_minus_uncovered_eq_unalloc", "surplus - uncovered = unallocated"), ("res_assets", "assets roll = acquisition - drawdown"), ("res_memo_roll", "memo roll = surplus")):
    m = max(abs(float(r[k])) for r in A); add("C%02d" % (len(out) + 1), lab + f" over {len(A)} rows", m < 1e-9, f"max abs {m:.3e}")
for r in rd("Reproduction_Of_Fixed_Figures.csv"): add("C%02d" % (len(out) + 1), "reproduce " + r["name"], r["within_5e-4"] == "PASS", f"{float(r['recomputed']):.6f} vs {r['request_or_work_value']} (rounding to 3 decimals in request)")
d = {r["id"]: float(r["value_trn_jpy_cum_2027_2055"]) for r in rd("Gap_Decomposition_N3_BOTH_minus_N3.csv")}
add("C%02d" % (len(out) + 1), "GOV deposit change = cash A+B+C", abs(d["D"] - d["D_check"]) < 1e-9, f"{d['D']:.9f} vs {d['D_check']:.9f}")
add("C%02d" % (len(out) + 1), "gap = G - J - I - C closes", abs(d["K"] - d["K_check"]) < 1e-9, f"{d['K']:.9f} vs {d['K_check']:.9f}")
o = {r["item"]: r for r in rd("Observed_vs_Model.csv")}
add("C%02d" % (len(out) + 1), "SNA central+local+SS deposits = total", abs(float(o["SNA_sum_of_scopes_minus_total"]["value"])) < 1e-9, "0 difference in the acquired cells")
add("C%02d" % (len(out) + 1), "model GOV account deposit vs SNA observed 109.594", False, "model opening 2.632 = 2.4% of observed; boundary differs; no reclassification made", info=True)
add("C%02d" % (len(out) + 1), "cumulative local memo vs observed local deposit 49.974", False, "ratio 9.85 (N3_BOTH-N3 difference alone); memo is not an observed deposit", info=True)
add("C%02d" % (len(out) + 1), "asset_acquisition / drawdown all zero in the 4 series", all(abs(float(r["cum_asset_acquisition"])) + abs(float(r["cum_asset_drawdown"])) == 0 for r in rd("Scope_Cumulative_By_Series.csv")), "Work books no asset holding")
add("C%02d" % (len(out) + 1), "asset_form unidentified for all rows", all(r["asset_form"] == "UNIDENTIFIED_MEMO_ONLY" for r in A), "kept as memo; not turned into an asset")
t = rd("Test_Results.csv"); add("C%02d" % (len(out) + 1), "artificial tests", all(r["result"] == "PASS" for r in t), f"{sum(r['result']=='PASS' for r in t)}/{len(t)}")
with open(os.path.join(R, "Checks.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, lineterminator="\n"); w.writerow(["id", "check", "result", "detail"]); w.writerows(out)
c = {k: sum(r[2] == k for r in out) for k in ("PASS", "INFO", "FAIL")}; print(c)
