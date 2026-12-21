import sys, os, csv
R = sys.argv[1]
def rd(n): return list(csv.DictReader(open(os.path.join(R, n), encoding="utf-8")))
out = []
def add(n, ok, d, info=False): out.append(["C%02d" % (len(out) + 1), n, "INFO" if info else ("PASS" if ok else "FAIL"), d])
S = {r["settlement"]: r for r in rd("Settlement_Reproduction.csv")}
for k, v in (("GOV->UNID", 104.772369), ("SS_OTH->UNID", 14.918025), ("UNID->GOV", -13.930018), ("SUM", 105.760375)):
    x = float(S[k]["unid_cash_net_trn"]); add(f"reproduce {k} cash net (request rounding 1e-6)", abs(x - v) < 5e-7, f"{x:.9f} vs {v}")
add("three settlements identical across the 4 series", all(r["identical_across_4_series"] == "True" for r in S.values()), "SQ_BS/F_BS/N3_BS/N3_BOTH_BS")
W = rd("UNID_Waterfall_Copy.csv"); add("waterfall final running value = UNID 2026 deposit close", abs(float(W[-1]["running_value"]) - 105.76037495580344) < 1e-9, W[-1]["running_value"])
O = {int(r["row"]): r for r in rd("Observed_GFS_FY2024.csv")}
g = lambda r: float(O[r]["GG"])
add("GFS identity: property income = interest + dividends + quasi + investment + rent", abs(g(65) - (g(66) + g(67) + g(68) + g(69) + g(70))) < 2e-3, f"{g(65):.4f}")
add("GFS identity: other revenue = property + sales + fines + other transfers + insurance", abs(g(64) - (g(65) + g(72) + g(77) + g(78) + g(81))) < 2e-3, f"{g(64):.4f}")
add("GFS identity: other transfers = current + capital", abs(g(78) - (g(79) + g(80))) < 2e-3, f"{g(78):.4f}")
C = {(r["topic"], r["item"]): r for r in rd("Comparisons.csv")}
a = float(C[("SS in-kind", "model non-market share of SS in-kind (17.830/64.398)")]["model_value"]); b = float(C[("SS in-kind", "model non-market share of SS in-kind (17.830/64.398)")]["observed_or_reference"])
add("model SS non-market share equals the GG-wide observed share", abs(a - b) < 1e-5, f"{a:.6f} vs {b:.6f}")
sc = float(C[("SS in-kind", "SS-specific observed non-market share (2.301/53.916)")]["observed_or_reference"]); add("SS-specific observed share differs materially", True, f"{sc:.4f} vs {a:.4f}", True)
ex = [r for k, r in C.items() if k[1].startswith("excess vs observed GG gross fixed capital")][0]; add("2026 anchor excess vs observed GG gross fixed capital", True, f"excess {float(ex['model_value']):.3f} vs {float(ex['observed_or_reference']):.3f} (ratio {float(ex['ratio']):.3f})", True)
nt = C[("non-tax", "2026 other revenue vs observed GG other revenue excluding interest")]; add("2026 non-tax receipt vs observed other revenue excluding interest", True, f"{float(nt['model_value']):.3f} vs {float(nt['observed_or_reference']):.3f}", True)
for r in rd("Scenario_Diagnostics.csv"): add(f"scenario {r['scenario']}: deposit effects sum to 0", abs(float(r["sum_of_scenario_effects"])) < 1e-9, r["status"])
Sd = {r["scenario"]: r for r in rd("Scenario_Diagnostics.csv")}
add("every executed scenario beyond S0 is labelled NOT_ADOPTED", all(r["status"].startswith("NOT_ADOPTED") for k, r in Sd.items() if k != "S0_existing"), "no candidate is adopted")
add("S2 delta effects conserve (HH+NFC+SS+UNID delta = 0)", abs(sum(float(Sd["S2_SS_OTH_by_local_cost_nature"][k]) for k in Sd["S2_SS_OTH_by_local_cost_nature"] if k.startswith("delta_vs_booked"))) < 5e-9, "tolerance 5e-9 = 9-decimal output rounding of five terms")
t = rd("Test_Results.csv"); add("artificial tests", all(r["result"] == "PASS" for r in t), f"{sum(r['result']=='PASS' for r in t)}/{len(t)}")
with open(os.path.join(R, "Checks.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, lineterminator="\n"); w.writerow(["id", "check", "result", "detail"]); w.writerows(out)
print({k: sum(r[2] == k for r in out) for k in ("PASS", "INFO", "FAIL")})
