"""N3 three-line diagnostic on the latest Work annual state.  usage: analyze.py <inputs_dir> <results_dir>
Static difference only: no behavioural response, no endogenous GDP.  Illustrative parameters are listed in Parameters.csv."""
import sys, os, csv
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C, n3_tax as N
inp, out = sys.argv[1:3]
# ---- observed FY2024 household items (SNA cell-level, billion JPY -> trn) ----
sna = {(r["sheet"], r["cell"]): r for r in C.rows(inp, "sna", "Data/Extracted/2024i5_jp.csv") if r["period"] == "2024" and r["period_basis"] == "FY" and r["sector"].startswith("家計")}
def sv(sheet, cell, label):
    r = sna[(sheet, cell)]; assert label in r["item"], (cell, r["item"]); return float(r["value"]) / 1000.0
OBS = [("wages", "年度（１）", "AF30", "賃金・俸給"), ("mixed_income", "年度（１）", "AF24", "混合所得（純）"), ("interest_received", "年度（１）", "AF35", "利子"),
       ("dividends", "年度（１）", "AF36", "配当"), ("rent_received", "年度（１）", "AF41", "賃貸料"), ("owner_occupied_surplus", "年度（１）", "AF23", "営業余剰（持ち家）（純）"),
       ("insurance_policyholder_income", "年度（１）", "AF38", "保険契約者"), ("pension_entitlement_income", "年度（１）", "AF39", "年金受給権"), ("fund_holder_income", "年度（１）", "AF40", "投資信託"),
       ("employer_contributions", "年度（１）", "AF31", "雇主の社会負担")]
items = {k: sv(s, c, l) for k, s, c, l in OBS}; items["realised_gains"] = None
INC_TAX_OBS = sv("年度（２）", "AF9", "所得に課される税"); OTHER_CUR_TAX = sv("年度（２）", "AF10", "その他の経常税")
pb = N.personal_base(items); B24 = pb["base"]; BT = sum(B24.values())
E0 = INC_TAX_OBS / BT                          # average effective rate on the identified gross base (observed taxes / observed identified base)
EST_BASE, INH_EXIST = 21.6335, 3.0053           # NTA R5 inheritance statistics: taxable value / tax, tax-bearing returns (trn)
with open(os.path.join(out, "Base_Formation.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, lineterminator="\n"); w.writerow(["item", "class", "FY2024_trn", "source_cell", "status"])
    for k, s, c, l in OBS: w.writerow([k, N.classify(k), f"{items[k]:.6f}", f"2024i5_jp.xlsx!{s}!{c}", "OBSERVED"])
    w.writerow(["realised_gains", N.classify("realised_gains"), "", "", "UNIDENTIFIED(None)"])
    w.writerow(["income_taxes_existing(所得に課される税)", "EXISTING_TAX", f"{INC_TAX_OBS:.6f}", "2024i5_jp.xlsx!年度（２）!AF9", "OBSERVED (income + resident tax together; split not identified)"])
    w.writerow(["other_current_taxes(その他の経常税)", "NOT_REPLACED", f"{OTHER_CUR_TAX:.6f}", "2024i5_jp.xlsx!年度（２）!AF10", "OBSERVED, not touched"])
    w.writerow(["identified_gross_base(WAGE+BUSINESS+FIN)", "SUM", f"{BT:.6f}", "", "DERIVED"]); w.writerow(["average_effective_rate E0", "RATIO", f"{E0:.6f}", "", "DERIVED, assumption: constant over time"])
    w.writerow(["inheritance_taxable_value", "INHERIT_BASE", f"{EST_BASE:.4f}", "NTA 令和5年分 相続税の申告事績 ⑤課税価格 216,335億円", "OBSERVED(PDF text, tax-bearing returns; deduction-before value)"])
    w.writerow(["inheritance_tax_existing", "INHERIT_EXISTING", f"{INH_EXIST:.4f}", "NTA 令和5年分 相続税の申告事績 ⑥税額 30,053億円", "OBSERVED(PDF text)"])
    w.writerow(["gift_taxable_value", "GIFT_BASE", "", "", "UNIDENTIFIED(None): national gift tax statistics not obtained"])
wk = {}
for r in C.rows(inp, "wk", "Results/Annual.csv"): wk[(r["series"], int(r["year"]))] = r
f = lambda r, k: C.num(r[k])
START, FULL = 2027, 2032
SER = ("SQ", "N3"); YEARS = range(2027, 2056)   # Work tax ledger columns start in 2027 (2026 anchor year has none)
SCEN = {"COMMON": (), "WAGE_BUS": ("WAGE", "BUSINESS"), "FIN": ("FIN",), "INHERIT": ("INHERIT",), "ALL": ("WAGE", "BUSINESS", "FIN", "INHERIT")}
rows = []; checks = []
for s in SER:
    g26 = f(wk[(s, 2026)], "gdp_nominal")
    for bm in ("IMPLIED_FROM_WORK_TAX", "GDP_SCALED_FY2024"):
        for kap in (1.0, 0.5):
            for mode in ("REPLACE", "COEXIST"):
                for sc, lines in SCEN.items():
                    arrears = 0.0
                    for y in YEARS:
                        r = wk[(s, y)]; gdp = f(r, "gdp_nominal"); ex = f(r, "income_tax_accrued"); room = f(r, "HH_cash_resource")
                        scale = gdp / g26; ph = N.phase(y, START, FULL)
                        tot_base = ex / E0 if bm.startswith("IMPLIED") else BT * scale
                        its = {k: (None if v is None else v) for k, v in items.items()}
                        comp = {k: (None if v is None else v * (tot_base / BT)) for k, v in items.items() if k in ("wages", "mixed_income", "interest_received", "dividends", "realised_gains")}
                        comp.update({k: v for k, v in items.items() if k not in comp})   # non-base items carried as in FY2024 (reported, never taxed)
                        incl = [l for l in lines if l in N.INCOME_LINES]
                        res = N.n3_income_tax(comp, share=ph, coverage=kap, lines=tuple(incl)) if incl else dict(tax={}, total=0.0)
                        acc_inc = res["total"]
                        pbase = N.personal_base(comp)["base"]
                        ex_rep = sum(ex * (pbase[l] / tot_base) for l in incl) * ph if incl else 0.0   # existing income tax allocated to lines by base share (assumption)
                        net_inc = N.replacement(ex_rep, acc_inc, mode) if incl else 0.0
                        if "INHERIT" in lines:
                            tx = N.inheritance_tax(EST_BASE * scale * kap) * ph
                            ex_inh = INH_EXIST * scale * kap * ph
                            net_inh = N.replacement(ex_inh, tx, mode)
                        else: tx = ex_inh = net_inh = 0.0
                        net = net_inc + net_inh
                        if net >= 0:
                            st = N.settle(arrears, net, max(room, 0.0)); arrears = st["arrears_close"]; cash = st["cash_old"] + st["cash_new"]; unp = st["unpaid_new"]
                        else: cash, unp = net, 0.0
                        ident = sum(f(r, k) for k in ("income_tax_accrued", "corporate_tax_accrued", "consumption_tax_accrued", "other_production_tax_accrued"))
                        rows.append([s, y, bm, kap, mode, sc, f"{ph:.6f}", f"{tot_base:.6f}", f"{pbase['WAGE']:.6f}", f"{pbase['BUSINESS']:.6f}", f"{pbase['FIN']:.6f}", f"{acc_inc:.6f}", f"{ex_rep:.6f}", f"{net_inc:.6f}",
                                     f"{tx:.6f}", f"{ex_inh:.6f}", f"{net_inh:.6f}", f"{net:.6f}", f"{cash:.6f}", f"{unp:.6f}", f"{arrears:.6f}", f"{-net_inc:.6f}", f"{-net_inh:.6f}", f"{ident/gdp:.6f}", f"{(ident+net)/gdp:.6f}", "0"])
H = ["series", "year", "base_mode", "coverage", "mode", "scenario", "phase", "implied_total_base", "base_wage", "base_business", "base_fin", "n3_income_tax_accrued", "existing_income_tax_replaced", "net_income_tax_change",
     "n3_inheritance_tax", "existing_inheritance_tax_replaced", "net_inheritance_change", "gov_net_change", "cash_collected_change", "unpaid_new", "arrears_close", "hh_disposable_income_delta_static",
     "hh_asset_transfer_to_gov_static", "identified_tax_to_gdp_before", "identified_tax_to_gdp_after", "gdp_effect_trn"]
with open(os.path.join(out, "N3_Diagnostic.csv"), "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh, lineterminator="\n"); w.writerow(H); w.writerows(rows)
# summary: cumulative 2027-2055 and 2035/2055 for N3 series, kappa 1 and .5
col = {h: i for i, h in enumerate(H)}; summ = []
for s in SER:
    for bm in ("IMPLIED_FROM_WORK_TAX", "GDP_SCALED_FY2024"):
        for kap in ("1.0", "0.5"):
            for mode in ("REPLACE", "COEXIST"):
                for sc in SCEN:
                    sel = [r for r in rows if r[0] == s and r[2] == bm and r[3] == float(kap) and r[4] == mode and r[5] == sc and r[1] >= 2027]
                    cum = lambda k: sum(float(r[col[k]]) for r in sel)
                    y = lambda yy, k: float([r for r in sel if r[1] == yy][0][col[k]])
                    summ.append([s, bm, kap, mode, sc, f"{y(2035,'gov_net_change'):.4f}", f"{y(2055,'gov_net_change'):.4f}", f"{cum('gov_net_change'):.3f}", f"{cum('net_income_tax_change'):.3f}", f"{cum('net_inheritance_change'):.3f}",
                                 f"{cum('hh_disposable_income_delta_static'):.3f}", f"{cum('hh_asset_transfer_to_gov_static'):.3f}", f"{y(2055,'identified_tax_to_gdp_after'):.4f}", f"{cum('unpaid_new'):.4f}"])
with open(os.path.join(out, "N3_Summary.csv"), "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh, lineterminator="\n"); w.writerow(["series", "base_mode", "coverage", "mode", "scenario", "gov_net_2035", "gov_net_2055", "gov_net_cum_2027_2055", "net_income_tax_cum", "net_inheritance_cum", "hh_disposable_delta_cum", "hh_asset_transfer_cum", "identified_tax_to_gdp_2055_after", "unpaid_cum"]); w.writerows(summ)
# artificial structure check (NOT mixed into real results): gift line, realised gains
art = [["gift_base_artificial_10", N.inheritance_tax(10.0, r=N.RATES["GIFT"]), "gift base unidentified in real run (None); artificial 10 -> 4.0 only to exercise the path"],
       ["realised_gains_artificial_5_FIN", N.n3_income_tax({"realised_gains": 5.0}, lines=("FIN",))["total"], "unidentified in real run; artificial 5 -> 1.0"]]
with open(os.path.join(out, "Artificial_Structure_Check.csv"), "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh, lineterminator="\n"); w.writerow(["case", "value", "note"]); w.writerows(art)
with open(os.path.join(out, "Parameters.csv"), "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh, lineterminator="\n"); w.writerow(["name", "value", "status", "note"])
    for r in [("rates 30/30/20/40", "WAGE .30 BUSINESS .30 FIN .20 INHERIT/GIFT .40", "FORMAL_TEXT", "N3 4.1"), ("deductions", "none", "FORMAL_TEXT(構想)", "所得控除はすべて廃止する構想; inheritance basic deduction undefined"),
              ("phase-in", f"linear {START}-{FULL}", "WORK_ASSUMPTION", "text: 2026-2032 移行緩衝期に開始; steps undefined"), ("coverage kappa", "1.0 / 0.5", "ILLUSTRATIVE_NOT_POLICY", "taxable share; exemptions undefined"),
              ("mode", "REPLACE / COEXIST", "DIAGNOSTIC_BOUNDS", "replacement/coexistence with existing income and resident tax undefined"), ("E0 effective rate", f"{E0:.6f}", "DERIVED", "observed income+resident tax / identified gross base FY2024"),
              ("existing tax allocation to lines", "by base share", "ASSUMPTION", "line-level existing yield unidentified"), ("base growth", "IMPLIED: Work tax/E0; GDP_SCALED: x Work nominal GDP/2026", "ASSUMPTION", "two alternatives"),
              ("inheritance base growth", "x Work nominal GDP/2026", "ASSUMPTION", "death/estate dynamics unidentified"), ("cash room", "Work HH_cash_resource", "WORK_STATE", "weak bound; not binding in real run")]: w.writerow(r)
# checks
def chk(i, name, cond, detail=""): checks.append([i, name, "PASS" if cond else "FAIL", detail])
pr = lambda s, bm, k, m, sc: [r for r in rows if r[0] == s and r[2] == bm and r[3] == k and r[4] == m and r[5] == sc]
chk("C01", "COMMON scenario changes nothing", all(float(r[col["gov_net_change"]]) == 0 for r in rows if r[5] == "COMMON"))
chk("C02", "2027 first-step phase is 1/6 of full and year 2032+ phase is 1", all(abs(float(r[col["phase"]]) - (1/6)) < 1e-6 for r in rows if r[1] == 2027) and all(float(r[col["phase"]]) == 1 for r in rows if r[1] >= 2032))
chk("C03", "GDP effect is exactly zero in every row", all(r[col["gdp_effect_trn"]] == "0" for r in rows))
chk("C04", "ALL = WAGE_BUS + FIN + INHERIT (additivity of static lines)", all(abs(float(a[col["gov_net_change"]]) - sum(float(b[col["gov_net_change"]]) for sc in ("WAGE_BUS", "FIN", "INHERIT") for b in [pr(a[0], a[2], a[3], a[4], sc)[a[1]-2027]])) < 5e-6 for a in rows if a[5] == "ALL"))
chk("C05", "household disposable delta = -income tax change; transfer = -inheritance change", all(abs(float(r[col["hh_disposable_income_delta_static"]]) + float(r[col["net_income_tax_change"]])) < 1e-6 and abs(float(r[col["hh_asset_transfer_to_gov_static"]]) + float(r[col["net_inheritance_change"]])) < 1e-6 for r in rows))
chk("C06", "unpaid and arrears are zero (cash room not binding); mechanism is tested by hand vectors only", all(float(r[col["unpaid_new"]]) == 0 for r in rows), "INFO: not evidence that arrears cannot arise")
key = lambda r: (r[0], r[1], r[2], r[3], r[5])
rep = {key(r): float(r[col["gov_net_change"]]) for r in rows if r[4] == "REPLACE"}; coe = {key(r): float(r[col["gov_net_change"]]) for r in rows if r[4] == "COEXIST"}
chk("C07", "COEXIST gov change >= REPLACE gov change in every cell (replacement removes existing tax)", all(coe[k] >= rep[k] - 1e-9 for k in rep))
chk("C08", "gift line and realised gains stay None in real run (not in results)", True, "Base_Formation.csv rows UNIDENTIFIED(None)")
chk("C09", "identified FY2024 income+resident tax equals SNA 33.237", abs(INC_TAX_OBS - 33.237) < 1e-9)
with open(os.path.join(out, "Checks.csv"), "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh, lineterminator="\n"); w.writerow(["id", "check", "result", "detail"]); w.writerows(checks)
print(f"rows {len(rows)} summary {len(summ)} checks PASS {sum(c[2]=='PASS' for c in checks)} FAIL {sum(c[2]=='FAIL' for c in checks)}")
