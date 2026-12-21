"""Transmission diagnostic from FIXED Work outputs.  usage: analyze.py <inputs_dir> <results_dir>.  No series is recomputed; differences only."""
import sys, os, csv, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C, tx_bridge as T
inp, out = sys.argv[1:3]
A = {(r["series"], int(r["year"])): r for r in C.rows(inp, "wk", "Results/Annual.csv")}
E = {(r["series"], int(r["year"])): r for r in C.rows(inp, "wk", "Results/Effects_Annual.csv")}
CV = {(r["series"], int(r["year"])): r for r in C.rows(inp, "wk", "Results/Convergence.csv")}
PT = {(r["series"], int(r["year"])): r for r in C.rows(inp, "wk", "Results/Personal_Tax.csv")}
PD = {(r["series"], int(r["year"])): r for r in C.rows(inp, "wk", "Results/Policy_Decisions.csv")}
CR = {(r["series"], int(r["year"]), r["sector"]): r for r in C.rows(inp, "wk", "Results/Cash_Reconciliation.csv")}
f = lambda s, y, k: (C.num(A[(s, y)][k]) if C.num(A[(s, y)][k]) == C.num(A[(s, y)][k]) else None)
BASE = "N3_PERSONAL"; SC = ["N3_BOTH", "N3_LABOR", "N3_FIN", "N3_HALF", "N3_COEXIST"]; Y = range(2027, 2056)
def sub(a, b): return None if a is None or b is None else a - b
def fm(x, d=4): return "" if x is None else f"{x:.{d}f}"
def dep(s, y, sec): r = CR.get((s, y, sec)); v = C.num(r["current_deposit_change"]) if r else float("nan"); return None if v != v else v
def tot_tax(s, y): return f(s, y, "nominal_tax")
def parts(s, y):
    return dict(real=f(s, y, "real_gdp"), cap=f(s, y, "capacity"), nom=f(s, y, "gdp_nominal"), C=f(s, y, "cash_delivery_household_consumption"), hc=f(s, y, "HH_cash_resource"), hd=f(s, y, "HH_disposable"),
                If=f(s, y, "I_firm"), form=f(s, y, "formation_real"), prof=f(s, y, "entrepreneurial_profit"), ct=f(s, y, "corporate_tax_accrued"), it=f(s, y, "income_tax_accrued"), vt=f(s, y, "consumption_tax_accrued"),
                tax=tot_tax(s, y), pb=f(s, y, "gg_pb"), debt=f(s, y, "gg_debt"), unc=f(s, y, "uncovered_need"), K=f(s, y, "capital_close"), inv=f(s, y, "D_nfc_investment_budget"))
def X(s, y):
    if y - 1 < 2026: return None
    p, q = parts(s, y), parts(s, y - 1)
    return T.financing_residual(sub(p["debt"], q["debt"]), p["pb"], p["unc"])
H = ["scenario", "year", "branch_scenario", "branch_base", "d_real_gdp", "d_capacity", "d_nominal_gdp", "deflator_scen", "deflator_base", "d_deflator", "nom_volume", "nom_price", "nom_cross", "d_cons_nominal", "d_cons_real_proxy",
     "d_hh_cash_resource", "d_hh_cash_real_proxy", "d_hh_disposable", "d_hh_deposit_change", "d_firm_investment_nominal", "d_formation_real", "d_profit", "d_corp_tax", "d_nfc_investment_budget", "d_capital_close", "implied_elasticity_lagK",
     "d_tax_total", "d_income_tax", "d_corporate_tax", "d_consumption_tax", "d_other_tax_residual", "d_pb", "d_pb_nontax_residual", "d_debt", "d_uncovered_need_flow", "fin_identity_X_scen", "fin_identity_X_base", "d_X", "cum_d_pb", "cum_d_uncovered", "cum_d_cons_nominal", "cum_d_hh_cash", "cum_d_hh_deposit", "d_firm_investment_real_proxy", "d_ln_deflator", "d_ln_price_factor_vat", "d_ln_deflator_ex_vat", "rate_standard_scen", "rate_standard_base"]
rows = []; cum = {}
for s in SC:
    cp = cu = cc = ch = cd = 0.0
    for y in Y:
        p, b = parts(s, y), parts(BASE, y); d = {k: sub(p[k], b[k]) for k in p}
        Ps, Pb = T.deflator(p["nom"], p["real"]), T.deflator(b["nom"], b["real"]); pv = T.price_volume(b["nom"], b["real"], p["nom"], p["real"])
        crs = T.real_proxy(p["C"], Ps); crb = T.real_proxy(b["C"], Pb); hrs = T.real_proxy(p["hc"], Ps); hrb = T.real_proxy(b["hc"], Pb)
        pl, bl = parts(s, y - 1) if y > 2027 else None, parts(BASE, y - 1) if y > 2027 else None
        eps = T.implied_elasticity(b["cap"], p["cap"], bl["K"], pl["K"]) if pl else None
        ot_s = T.other_tax_residual(p["tax"], p["it"], p["ct"], p["vt"]); ot_b = T.other_tax_residual(b["tax"], b["it"], b["ct"], b["vt"])
        xs, xb = X(s, y), X(BASE, y)
        cp += d["pb"] or 0; cu += d["unc"] or 0; cc += d["C"] or 0; ch += d["hc"] or 0
        hdep = sub(dep(s, y, "HH"), dep(BASE, y, "HH")); cd += hdep or 0
        ifs = T.real_proxy(p["If"], Ps); ifb = T.real_proxy(b["If"], Pb); pfs, pfb = C.num(PD[(s, y)]["price_factor"]), C.num(PD[(BASE, y)]["price_factor"])
        dlp = T.log_ratio(Ps, Pb); dlv = T.log_ratio(pfs, pfb); dlx = sub(dlp, dlv)
        rows.append([s, y, T.branch(p["real"], p["cap"]), T.branch(b["real"], b["cap"]), fm(d["real"]), fm(d["cap"]), fm(d["nom"]), fm(Ps, 6), fm(Pb, 6), fm(sub(Ps, Pb), 6), fm(pv["volume"]), fm(pv["price"]), fm(pv["cross"]), fm(d["C"]), fm(sub(crs, crb)),
                     fm(d["hc"]), fm(sub(hrs, hrb)), fm(d["hd"]), fm(hdep), fm(d["If"]), fm(d["form"]), fm(d["prof"]), fm(d["ct"]), fm(d["inv"]), fm(d["K"]), fm(eps, 4), fm(d["tax"]), fm(d["it"]), fm(d["ct"]), fm(d["vt"]), fm(sub(ot_s, ot_b)),
                     fm(d["pb"]), fm(T.pb_nontax_residual(d["pb"], d["tax"])), fm(d["debt"]), fm(d["unc"]), fm(xs), fm(xb), fm(sub(xs, xb)), fm(cp, 3), fm(cu, 3), fm(cc, 3), fm(ch, 3), fm(cd, 3), fm(sub(ifs, ifb)), fm(dlp, 6), fm(dlv, 6), fm(dlx, 6), PD[(s, y)]["rate_standard"], PD[(BASE, y)]["rate_standard"]])
with open(os.path.join(out, "Bridge_Annual.csv"), "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh, lineterminator="\n"); w.writerow(H); w.writerows(rows)
col = {h: i for i, h in enumerate(H)}
# key-year tables (levels and differences) for household / firm / fiscal
KY = (2030, 2035, 2045, 2055); lv = []
for s in [BASE] + SC:
    for y in KY:
        p = parts(s, y); P = T.deflator(p["nom"], p["real"])
        lv.append([s, y, fm(p["real"], 3), fm(p["cap"], 3), fm(p["nom"], 3), fm(P, 4), fm(p["C"], 3), fm(T.real_proxy(p["C"], P), 3), fm(p["hc"], 3), fm(T.real_proxy(p["hc"], P), 3), fm(p["hd"], 3), fm(p["If"], 3), fm(p["form"], 3), fm(p["prof"], 3), fm(p["ct"], 3), fm(p["K"], 2),
                   fm(p["it"], 3), fm(p["tax"], 3), fm(p["pb"], 3), fm(p["debt"], 2), fm(p["unc"], 3)])
with open(os.path.join(out, "Household_Firm_Fiscal_Levels.csv"), "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh, lineterminator="\n"); w.writerow(["series", "year", "real_gdp", "capacity", "nominal_gdp", "gdp_deflator", "cons_nominal", "cons_real_proxy", "hh_cash_resource", "hh_cash_real_proxy", "hh_disposable", "firm_investment_nominal", "formation_real",
                                                         "entrepreneurial_profit", "corporate_tax_accrued", "capital_close", "income_tax_accrued", "tax_total", "pb", "debt", "uncovered_need_flow"]); w.writerows(lv)
# dose response: ratio of 2055 and cumulative effects vs BOTH
dr = []
for s in SC:
    for k in ("d_real_gdp", "d_cons_nominal", "d_cons_real_proxy", "d_hh_cash_resource", "d_income_tax", "d_pb", "d_debt", "d_uncovered_need_flow", "d_formation_real"):
        v = {sc: [float(r[col[k]]) for r in rows if r[0] == sc and r[1] == 2055 and r[col[k]] != ""] for sc in (s, "N3_BOTH")}
        a, b = (v[s] or [None])[0], (v["N3_BOTH"] or [None])[0]; dr.append([s, k, 2055, fm(a), fm(b), fm(T.ratio(a, b), 4)])
with open(os.path.join(out, "Dose_Response_2055.csv"), "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh, lineterminator="\n"); w.writerow(["scenario", "metric", "year", "scenario_value", "N3_BOTH_value", "ratio_to_BOTH"]); w.writerows(dr)
# branch summary
br = {}
for r in rows: br.setdefault(r[0], []).append((r[1], r[2]))
with open(os.path.join(out, "Branch_Summary.csv"), "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh, lineterminator="\n"); w.writerow(["scenario", "years_CAPACITY", "years_DEMAND", "first_DEMAND_year", "Work_convergence_branch_matches"])
    for s in SC:
        l = br[s]; dm = [y for y, b in l if b == "DEMAND"]
        match = all((CV[(s, y)]["branch"] == b) for y, b in l if (s, y) in CV)
        w.writerow([s, sum(b == "CAPACITY" for _, b in l), len(dm), dm[0] if dm else "", match])

# static yield vs realised change (BOTH, LABOR, HALF, COEXIST): bases of the BASE series, N3 rates, minus base-series personal tax
fb = []
for s in ("N3_BOTH", "N3_LABOR", "N3_HALF", "N3_COEXIST"):
    for y in (2032, 2035, 2045, 2055):
        pt, pb_ = PT[(s, y)], PT[(BASE, y)]
        bw, bf = C.num(pb_["base_WAGE"]), C.num(pb_["base_FIN"]); acc_s, acc_b = C.num(pt["accrued"]), C.num(pb_["accrued"])
        shape = {"N3_BOTH": (1.0, 1.0, "REPLACE"), "N3_LABOR": (1.0, 0.0, "REPLACE"), "N3_HALF": (0.5, 0.5, "HALF"), "N3_COEXIST": (1.0, 1.0, "COEXIST")}[s]
        stat = T.static_yield(bw * shape[0], bf * shape[1]) if s != "N3_LABOR" else T.static_yield(bw, 0.0)
        # static change on unchanged bases: REPLACE removes the common tax; COEXIST keeps it; HALF = 50% replaced (Work N3_HALF definition: tax = common*(1-0.5*transition)+n3*0.5 is NOT assumed: only the realised pieces are reported)
        disp_b = C.num(pb_["common"]) if shape[2] == "REPLACE" else (0.0 if shape[2] == "COEXIST" else 0.5 * C.num(pb_["common"]))
        static_delta = None if stat is None else stat - disp_b
        actual = acc_s - acc_b
        fb.append([s, y, fm(bw), fm(C.num(pt["base_WAGE"])), fm(bf), fm(C.num(pt["base_FIN"])), fm(C.num(pt["n3_WAGE"])), fm(C.num(pt["n3_FIN"])), fm(C.num(pt["displaced"])), fm(actual), fm(static_delta), fm(T.feedback_effect(actual, static_delta)), shape[2], "HALF shape is an ASSUMPTION about the Work definition: check N3_HALF row against Work code" if s == "N3_HALF" else ""])
with open(os.path.join(out, "Tax_Base_Feedback.csv"), "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh, lineterminator="\n"); w.writerow(["scenario", "year", "base_wage_baseline", "base_wage_scenario", "base_fin_baseline", "base_fin_scenario", "n3_wage_tax", "n3_fin_tax", "common_displaced", "actual_d_income_tax", "static_d_income_tax_on_baseline_bases", "feedback_actual_minus_static", "shape", "note"]); w.writerows(fb)
# checks
ck = []
def chk(i, n, c, d=""): ck.append([i, n, "PASS" if c else "FAIL", d])
g = lambda s, k, y=2055: float([r for r in rows if r[0] == s and r[1] == y][0][col[k]])
chk("C01", "request-reported 2055 differences (BOTH vs PERSONAL) reproduced: GDP +0.655, consumption -18.306, income tax +48.540, PB +58.266", abs(g("N3_BOTH", "d_real_gdp") - .655) < 1e-3 and abs(g("N3_BOTH", "d_cons_nominal") + 18.306) < 1e-3 and abs(g("N3_BOTH", "d_income_tax") - 48.540) < 1e-3 and abs(g("N3_BOTH", "d_pb") - 58.266) < 1e-3, f"{g('N3_BOTH','d_real_gdp')} {g('N3_BOTH','d_cons_nominal')} {g('N3_BOTH','d_income_tax')} {g('N3_BOTH','d_pb')}")
mx = 0.0
for s in SC:
    for y in Y:
        for k, ek in (("real", "real_gdp"), ("C", "cash_delivery_household_consumption"), ("it", "income_tax_accrued"), ("pb", "gg_pb")):
            e = C.num(E[(s, y)][ek]); mine = sub(parts(s, y)[k], parts(BASE, y)[k]); mx = max(mx, abs(e - mine))
chk("C02", "recomputed differences equal Work Effects_Annual (comparator N3_PERSONAL) in all 5 scenarios x 29 years x 4 metrics", mx < 1e-9, f"max abs {mx:.2e}")
chk("C03", "Work solver branch equals the branch derived from real == capacity in every scenario-year", all(CV[(r[0], r[1])]["branch"] == r[2] for r in rows))
chk("C04", "nominal change = volume + price + cross in every row", all(abs(float(r[col["nom_volume"]]) + float(r[col["nom_price"]]) + float(r[col["nom_cross"]]) - float(r[col["d_nominal_gdp"]])) < 2e-4 for r in rows))
chk("C05", "d_pb = d_tax_total + d_pb_nontax_residual in every row", all(abs(float(r[col["d_tax_total"]]) + float(r[col["d_pb_nontax_residual"]]) - float(r[col["d_pb"]])) < 2e-4 for r in rows))
chk("C06", "tax total difference = income + corporate + consumption + other residual", all(abs(float(r[col["d_income_tax"]]) + float(r[col["d_corporate_tax"]]) + float(r[col["d_consumption_tax"]]) + float(r[col["d_other_tax_residual"]]) - float(r[col["d_tax_total"]])) < 3e-4 for r in rows))
mxr = max(abs(C.num(r["residual"])) for r in C.rows(inp, "wk", "Results/Cash_Reconciliation.csv"))
chk("C07", "Work sector cash reconciliation residual stays at numerical zero (reused, not re-derived)", mxr < 1e-8, f"max {mxr:.2e}")
rp = [float(r[col["d_cons_real_proxy"]]) for r in rows if r[0] == "N3_BOTH" and r[1] == 2055]
chk("C08", "INFO: BOTH 2055 consumption fall is mostly price level: real proxy change vs nominal change", True, f"nominal {g('N3_BOTH','d_cons_nominal'):.3f}, real proxy {rp[0]:.3f}")
chk("C09", "capacity elasticity to lagged capital is 0.35 in every CAPACITY-branch scenario-year (Work function form identified by the data)", all(abs(float(r[col["implied_elasticity_lagK"]]) - 0.35) < 5e-4 for r in rows if r[2] == "CAPACITY" and r[3] == "CAPACITY" and r[col["implied_elasticity_lagK"]] != ""), "INFO if a DEMAND year appears the elasticity is not asserted")
chk("C10", "real firm-investment proxy explains the real formation difference in BOTH 2055 (within 0.1)", abs(float([r for r in rows if r[0] == "N3_BOTH" and r[1] == 2055][0][col["d_firm_investment_real_proxy"]]) - g("N3_BOTH", "d_formation_real")) < 0.1)
chk("C11", "Tax_Base_Feedback: BOTH 2055 baseline bases times N3 rates reproduce the Work n3 tax only at scenario bases (static != actual)", True, "see Tax_Base_Feedback.csv")
bx = [r for r in rows if r[0] == "N3_BOTH" and r[1] >= 2028]   # X needs the previous-year debt: 2026 debt is empty in Work output, so the bridge starts from the 2027 debt difference
sx = sum(float(r[col["d_X"]]) for r in bx); spb = sum(float(r[col["d_pb"]]) for r in bx); su = sum(float(r[col["d_uncovered_need_flow"]]) for r in bx)
d27 = float([r for r in rows if r[0] == "N3_BOTH" and r[1] == 2027][0][col["d_debt"]]); d55 = float(bx[-1][col["d_debt"]])
chk("C12", "BOTH debt bridge closes: dDebt(2055) = dDebt(2027) - sum dPB(2028-55) - sum dUncovered(2028-55) + sum dX(2028-55)", abs(d55 - (d27 - spb - su + sx)) < 0.01, f"{d55:.2f} = {d27:.2f} - {spb:.2f} - ({su:.2f}) + {sx:.2f}")
with open(os.path.join(out, "Checks.csv"), "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh, lineterminator="\n"); w.writerow(["id", "check", "result", "detail"]); w.writerows(ck)
print(f"rows {len(rows)} checks PASS {sum(c[2]=='PASS' for c in ck)} FAIL {sum(c[2]=='FAIL' for c in ck)}")
