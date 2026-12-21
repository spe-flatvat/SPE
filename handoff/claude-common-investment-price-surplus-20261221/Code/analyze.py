"""Investment / price / government-surplus diagnostic on FIXED Work outputs.  usage: analyze.py <inputs_dir> <results_dir>.  Nothing is re-run."""
import sys, os, csv
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C, invest_surplus as S
inp, out = sys.argv[1:3]
DS = {(r["series"], int(r["year"])): r for r in C.rows(inp, "wk", "Results/Demand_Supply.csv")}
FS = [r for r in C.rows(inp, "wk", "Results/Fiscal_Scopes.csv")]
FB = {(r["series"], int(r["year"])): r for r in C.rows(inp, "wk", "Results/Fiscal_Bridge.csv")}
CR = C.rows(inp, "ptx", "Results/Cash_Reconciliation.csv")
EF = {(r["series"], int(r["year"])): r for r in C.rows(inp, "wk", "Results/Effects_Annual.csv")}
SER = sorted({k[0] for k in DS}); Y = range(2027, 2056)
d = lambda s, y, k: C.num(DS[(s, y)][k])
fm = lambda x, n=4: "" if x is None or x != x else f"{x:.{n}f}"
def w(name, header, rows):
    with open(os.path.join(out, name), "w", newline="", encoding="utf-8") as fh:
        wr = csv.writer(fh, lineterminator="\n"); wr.writerow(header); wr.writerows(rows)
checks = []
def chk(i, n, c, dt=""): checks.append([i, n, "PASS" if c else "FAIL", dt])
# ---- 1 investment chain ----
rows = []; mx_id = 0.0; mx_k = 0.0
for s in SER:
    for y in Y:
        P, Pc = d(s, y, "defl"), d(s, y, "capital_conversion_price"); I, F, Dp = d(s, y, "investment_nominal"), d(s, y, "formation_real"), d(s, y, "depreciation_real")
        sp = S.investment_split(F, Dp); mx_id = max(mx_id, abs(F - I / Pc)); mx_k = max(mx_k, abs(d(s, y, "capital_close") - S.capital_update(d(s, y, "capital_open"), F, Dp)))
        rows.append([s, y, fm(P, 6), fm(Pc, 6), fm(I), fm(F), fm(Dp), fm(sp["replacement"]), fm(sp["expansion"]), fm(sp["shortfall"]), fm(S.coverage(F, Dp), 6), fm(d(s, y, "desired_real")), fm(d(s, y, "capacity")), fm(d(s, y, "desired_real") / d(s, y, "capacity") - 1, 6),
                     fm(d(s, y, "D_nfc_investment_budget")), fm(d(s, y, "private_investment_nominal")), fm(d(s, y, "capital_open")), fm(d(s, y, "capital_close")), fm(d(s, y, "capital_valuation_difference")), DS[(s, y)]["branch"]])
w("Investment_Chain.csv", ["series", "year", "gdp_deflator", "capital_conversion_price", "investment_nominal", "formation_real", "depreciation_real", "replacement_covered", "expansion", "replacement_shortfall", "replacement_coverage", "desired_real", "capacity", "demand_excess_over_capacity", "nfc_investment_budget_nominal", "private_investment_nominal", "capital_open", "capital_close", "capital_valuation_difference", "branch"], rows)
chk("C01", "formation_real = investment_nominal / capital_conversion_price in every row (single conversion, no double real-isation)", mx_id < 1e-6, f"max abs {mx_id:.2e}")
chk("C02", "capital_close = capital_open + formation - depreciation in every row (stock-flow)", mx_k < 1e-6, f"max abs {mx_k:.2e}")
chk("C03", "producer investment price index and consumer price index are not output (NaN) -> GDP deflator is a PROXY for the investment price", all(d(s, 2055, "producer_investment_price_index") != d(s, 2055, "producer_investment_price_index") for s in SER), "status of the proxy is carried, not hidden")
# ---- 2 formation effects ----
fe = []
for s, b in (("N3_BOTH", "N3_PERSONAL"), ("CF1", "N3_BOTH"), ("CF1", "N3_PERSONAL"), ("N3_COEXIST", "N3_PERSONAL"), ("CF2_50", "N3_PERSONAL")):
    for y in (2030, 2035, 2045, 2055):
        e = S.formation_effects(d(s, y, "investment_nominal"), d(s, y, "capital_conversion_price"), d(b, y, "investment_nominal"), d(b, y, "capital_conversion_price"))
        fe.append([s, b, y, fm(e["volume"]), fm(e["price"]), fm(e["total"]), fm(d(s, y, "formation_real") - d(b, y, "formation_real"))])
w("Formation_Effects.csv", ["series", "baseline", "year", "nominal_volume_effect_at_base_price", "price_effect", "total", "work_formation_real_diff"], fe)
chk("C04", "formation effects reproduce the Work real formation differences", all(abs(float(r[5]) - float(r[6])) < 2e-4 for r in fe))
# ---- 3 CF1 GDP chain (capital -> capacity, elasticity 0.35) ----
import math
cf = []
for s, b in (("N3_BOTH", "N3_PERSONAL"), ("CF1", "N3_BOTH"), ("CF1", "N3_PERSONAL")):
    cumF = cumD = 0.0
    for y in Y:
        cumF += d(s, y, "formation_real") - d(b, y, "formation_real"); cumD += d(s, y, "depreciation_real") - d(b, y, "depreciation_real")
        dK = d(s, y, "capital_close") - d(b, y, "capital_close"); dKo = d(s, y, "capital_open") - d(b, y, "capital_open")
        eps = math.log(d(s, y, "capacity") / d(b, y, "capacity")) / math.log(d(s, y, "capital_open") / d(b, y, "capital_open")) if abs(dKo) > 1e-9 else None
        cf.append([s, b, y, DS[(s, y)]["branch"], fm(d(s, y, "real_gdp") - d(b, y, "real_gdp")), fm(d(s, y, "capacity") - d(b, y, "capacity")), fm(dKo), fm(dK), fm(cumF), fm(cumD), fm(eps)])
w("GDP_Capital_Chain.csv", ["series", "baseline", "year", "branch_scenario", "d_real_gdp", "d_capacity", "d_capital_open", "d_capital_close", "cum_d_formation", "cum_d_depreciation", "implied_elasticity_capacity_vs_open_capital"], cf)
r55 = [r for r in cf if r[0] == "CF1" and r[1] == "N3_PERSONAL" and r[2] == 2055][0]
chk("C05", "CF1 - N3_PERSONAL 2055 real GDP difference is -8.427 (request) and CF1 - N3_BOTH is -9.082", abs(float(r55[4]) + 8.427) < 1e-3 and abs(float([r for r in cf if r[0] == "CF1" and r[1] == "N3_BOTH" and r[2] == 2055][0][4]) + 9.082) < 1e-3, r55[4])
eps_ok = [float(r[10]) for r in cf if r[10] != "" and r[3] == "CAPACITY"]
chk("C06", "capacity elasticity w.r.t. OPENING capital is stable (all CAPACITY-branch rows within 0.30-0.40)", all(0.30 <= e <= 0.40 for e in eps_ok), f"min {min(eps_ok):.4f} max {max(eps_ok):.4f}")
# ---- 4 static conversion candidates (one-year, no feedback) ----
cand = []
for s in ("N3_BOTH", "N3_COEXIST", "CF2_50", "SQ_PERSONAL"):
    for y in (2030, 2035, 2045, 2055):
        I, P, Pb, Fb = d(s, y, "investment_nominal"), d(s, y, "defl"), d("N3_PERSONAL", y, "defl"), d("N3_PERSONAL", y, "formation_real")
        nat = S.real_formation(I, P)["formation"]; base = S.real_formation(I, P, "BASE_PRICE", base_price=Pb)["formation"]
        cand.append([s, y, fm(nat), fm(base), fm(Fb), fm(base - nat), fm(Fb - nat), "STATIC one-year conversion only; no budget, price or capital feedback; not an endogenous effect"])
w("Conversion_Candidates_Static.csv", ["series", "year", "formation_native", "formation_at_baseline_price", "formation_price_neutral_equals_N3_PERSONAL", "baseline_price_minus_native", "price_neutral_minus_native", "note"], cand)
# ---- 5 fiscal surplus attribution by scope ----
def sc(s, scope, k, y0=2027): return sum(C.num(r[k]) for r in FS if r["series"] == s and r["scope"] == scope and int(r["year"]) >= y0)
att = []
for scope in ("CENTRAL", "LOCAL", "SOCIAL_SECURITY"):
    for y0 in (2027, 2028):
        att.append([scope, y0] + [fm(sc("N3_BOTH", scope, k, y0) - sc("N3_PERSONAL", scope, k, y0), 3) for k in ("pb", "interest_paid", "interest_received", "net_issuance", "funding_uncovered", "surplus_unallocated", "asset_drawdown", "asset_acquisition", "debt_change")])
w("Surplus_Attribution.csv", ["scope", "from_year", "d_pb", "d_interest_paid", "d_interest_received", "d_net_issuance", "d_funding_uncovered", "d_surplus_unallocated", "d_asset_drawdown", "d_asset_acquisition", "d_debt_change"], att)
tot = lambda k, y0: sum(float(r[2 + ["pb", "interest_paid", "interest_received", "net_issuance", "funding_uncovered", "surplus_unallocated", "asset_drawdown", "asset_acquisition", "debt_change"].index(k)]) for r in att if r[1] == y0)
chk("C07", "request figures reproduced: cum PB +1284.768, debt -320.343, uncovered -515.340, surplus +494.129 (2028-55) and +496.998 (2027-55), difference 2.869", abs(tot("pb", 2027) - 1284.768) < 2e-3 and abs(tot("debt_change", 2027) + 320.343) < 2e-3 and abs(tot("funding_uncovered", 2027) + 515.340) < 2e-3 and abs(tot("surplus_unallocated", 2028) - 494.129) < 2e-3 and abs(tot("surplus_unallocated", 2027) - 496.998) < 2e-3, f"{tot('pb',2027):.3f} {tot('debt_change',2027):.3f} {tot('funding_uncovered',2027):.3f} {tot('surplus_unallocated',2028):.3f} {tot('surplus_unallocated',2027):.3f}")
ni = (sc("N3_BOTH", "CENTRAL", "interest_paid", 2028) - sc("N3_BOTH", "CENTRAL", "interest_received", 2028)) - (sc("N3_PERSONAL", "CENTRAL", "interest_paid", 2028) - sc("N3_PERSONAL", "CENTRAL", "interest_received", 2028))
chk("C08", "net interest difference (2028-55, all scopes) is -47.913 and 446.215 = -47.913 + 494.129", abs(sum((sc("N3_BOTH", s_, "interest_paid", 2028) - sc("N3_BOTH", s_, "interest_received", 2028)) - (sc("N3_PERSONAL", s_, "interest_paid", 2028) - sc("N3_PERSONAL", s_, "interest_received", 2028)) for s_ in ("CENTRAL", "LOCAL", "SOCIAL_SECURITY")) + 47.913) < 2e-3 and abs(-47.913 + 494.129 - 446.216) < 2e-3)
chk("C09", "all of the unallocated surplus difference sits in the LOCAL scope (CENTRAL 0, SOCIAL_SECURITY under 1)", abs(float([r for r in att if r[0] == "LOCAL" and r[1] == 2027][0][7]) - 496.6) < 1.0 and abs(float([r for r in att if r[0] == "CENTRAL" and r[1] == 2027][0][7])) < 1e-9 and abs(float([r for r in att if r[0] == "SOCIAL_SECURITY" and r[1] == 2027][0][7])) < 1.0)
chk("C10", "asset drawdown and acquisition are zero in every series-scope-year: the surplus is not booked as an asset in the fiscal ledger", all(C.num(r["asset_drawdown"]) == 0 and C.num(r["asset_acquisition"]) == 0 for r in FS))
# identity at scope level
mxi = 0.0
for r in FS:
    mxi = max(mxi, abs(S.debt_identity_residual(C.num(r["debt_change"]), C.num(r["pb"]), C.num(r["interest_paid"]) - C.num(r["interest_received"]), C.num(r["asset_drawdown"]), C.num(r["asset_acquisition"]), C.num(r["funding_uncovered"]), C.num(r["surplus_unallocated"]))))
chk("C11", "debt identity dDebt = -PB + net interest - drawdown + acquisition - uncovered + surplus closes in every series-scope-year", mxi < 1e-6, f"max abs residual {mxi:.2e}")
# ---- 6 surplus fund carry (OFF default means this is a diagnostic booking, not a model change) ----
carry = []; ok_c = True
for s in sorted({r["series"] for r in FS}):
    F = S.SurplusFund()
    for y in Y:
        t = F.trial()
        for scope in S.SCOPES:
            v = [C.num(r["surplus_unallocated"]) for r in FS if r["series"] == s and r["scope"] == scope and int(r["year"]) == y][0]
            t.accrue(y, scope, max(v, 0.0), f"{scope}_surplus_{y}")
        st = t.commit(y)
        if y in (2030, 2045, 2055): carry.append([s, y] + [fm(st[k], 3) for k in S.SCOPES] + [fm(sum(st.values()), 3), fm(C.num(FB[(s, y)]["cum_unallocated_surplus"]), 3)])
    ok_c = ok_c and abs(sum(F.stock.values()) - C.num(FB[(s, 2055)]["cum_unallocated_surplus"])) < 1e-6
w("Surplus_Fund_Carry.csv", ["series", "year", "stock_CENTRAL", "stock_LOCAL", "stock_SOCIAL_SECURITY", "stock_total_carried_by_function", "Work_cum_unallocated_surplus_2027_start"], carry)
chk("C12", "carried stock (function, no use) equals Work cumulative unallocated surplus at 2055 for every series", ok_c)
# GOV sector deposit vs scope surplus (INFO; scopes of the GOV sector are not stated in the outputs)
def cs(s, sec, k): return sum(C.num(r[k]) for r in CR if r["series"] == s and r["sector"] == sec)
gd = cs("N3_BOTH", "GOV", "current_deposit_change") - cs("N3_PERSONAL", "GOV", "current_deposit_change")
w("Surplus_Booking_Evidence.csv", ["item", "value", "note"], [["cum d GOV sector deposit change (BOTH-PERSONAL, prior Work cash reconciliation)", fm(gd, 2), "sector GOV scope composition not stated"], ["cum d unallocated surplus (scopes, 2027-55)", fm(tot("surplus_unallocated", 2027), 2), "all LOCAL"],
                                                    ["gap", fm(tot("surplus_unallocated", 2027) - gd, 2), "NOT reconciled by fixed outputs: accrual vs cash and scope mapping unidentified"]])
chk("C13", "INFO: GOV sector deposit change difference vs scope surplus is NOT reconciled (kept unidentified)", True, f"deposit {gd:.1f} vs surplus {tot('surplus_unallocated', 2027):.1f}")
w("Checks.csv", ["id", "check", "result", "detail"], checks)
print(f"checks PASS {sum(c[2]=='PASS' for c in checks)} FAIL {sum(c[2]=='FAIL' for c in checks)}")
