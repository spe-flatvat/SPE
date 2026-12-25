"""Comparison CSVs (annual, cumulative) and decomposition.  effects.py RUNS  (from the delivery root, after annual.py and checks.py)."""
import csv, sys
import pandas as pd
R = sys.argv[1]
read = lambda p: list(csv.DictReader(open(p, encoding="utf-8")))
new = {r["case"]: r for r in read("Config/Cases.csv")}; old = {r["case"]: r for r in read("Config/Reused_Cases.csv")}; ALL = {**old, **new}
def load(n): return pd.read_csv(f"Data/{n}_M24j.csv").set_index(["case", "year"])
A = load("Annual_Comparison"); V = load("GDP_Composition_Annual"); T = load("Import_Tax_Credit_Unpaid"); E = load("External_Fund_Flow"); S = load("Tax_Receivable")
RT_ = pd.read_csv("Data/Import_Routes_Annual_M24j.csv")
rg = RT_.groupby(["case", "year", "route"])[["foreign_payment_accrued", "import_tax_posted", "import_tax_unpaid", "tax_wedge_in_foreign_payment"]].sum()
def rd(c, f): return pd.read_csv(f"{R}/X_{c}/{f}.csv")
# column -> (unit, kind, definition)
M = {}
def m(n, u, k, d): M[n] = (u, k, d)
for n, d in (("gdp_nominal", "nominal GDP"), ("market_consumption_nominal", "household market consumption"), ("npish_consumption_nominal", "NPISH consumption incl. CFC"), ("M", "imports in GDP"), ("X", "exports"),
             ("net_exports", "X - M"), ("price_wedge_in_gdp", "consumption-tax price wedge removed by the constant-price measure (household basis)"), ("npish_wedge_in_gdp", "NPISH price wedge inside GDP (not removed by the M24i measure)"),
             ("I_firm", "business investment"), ("HH_housing_inv", "housing investment"), ("I_gg", "government investment")): m(n, "trn yen, nominal", "flow", d)
for n, d in (("real_gdp_constant_price", "real GDP, constant base prices (M24i household definition)"), ("real_gdp_constant_price_incl_npish", "same, also removing the NPISH wedge"), ("real_gdp_current", "real GDP, current engine measure (nominal/deflator)"),
             ("market_volume_constant_price", "household market consumption volume")): m(n, "trn yen, 2026 prices", "flow", d)
for n, d in (("import_tax_accrued", "import consumption tax posted"), ("import_tax_unpaid", "of which unpaid in the year"), ("input_credit", "input credit (offset of liability, not cash)"), ("domestic_tax_accrued", "domestic consumption tax after credit"),
             ("consumption_tax_total", "domestic + import - refund"), ("consumption_tax_cash", "current-year cash received")): m(n, "trn yen, nominal", "flow", d)
for n, d in (("gov_debt_gg", "general government debt"), ("gov_payable_close", "government unpaid payables"), ("nfc_deposit", "NFC deposits"), ("gov_deposit", "government deposits"), ("row_claims_on_domestic", "ROW claims on domestic sectors"), ("tax_receivable_close", "unpaid tax receivable")): m(n, "trn yen, nominal", "stock", d)
m("gov_unfunded_central_local", "trn yen, nominal", "flow", "central + local uncovered funding"); m("tax_rate_standard", "ratio", "level", "standard consumption-tax rate")
def series(c):
    y = V.loc[c].index
    d = V.loc[c][[k for k in M if k in V.columns]].copy()
    for src in (T.loc[c], E.loc[c]):
        for k in M:
            if k in src.columns and k not in d.columns: d[k] = src.loc[y, k]
    q = A.loc[c].loc[y]
    for k in ("gov_debt_gg", "gov_payable_close", "gov_unfunded_central_local", "tax_rate_standard"): d[k] = q[k]
    d["tax_receivable_close"] = S.loc[c].loc[y, "closing"]
    return d
_S = {}
def s(c):
    if c not in _S: _S[c] = series(c)
    return _S[c]
def flags(c):
    v = ALL[c]; fb = v["feedback"].split(",")
    return dict(policy=v["policy"], growth=float(v["growth"]), price_response_eps=float(v["eps"]), import_separation_hh=int(v["imports"]), import_separation_npish=int(v["npish"]),
                route_tax_posting=v["routes"] or "OFF", gdp_import_consistency=int(v.get("m_consistent", "0")), n3_income_connection=int("N3_INCOME" in fb), firm_demand_connection=int("FIRM_DEMAND" in fb), pro_rata_recovery=int(v["recovery"] == "PRO_RATA"),
                common_base_separation=v["base"], broadening=v["broaden"] or "OFF", f_rebate=int(v["profile"] == "REBATE" or c in ("V24RB", "H24GRB")), run_source="M24J_NEW" if c in new else "REUSED_FIXED")
def status(c):
    v = ALL[c]
    if v["routes"] == "TEST_UPPER_BOUND": return "TEST_INPUT_UPPER_BOUND_NOT_A_CANDIDATE_VALUE"
    if v["imports"] == "1": return "OK_NON_CONSUMPTION_ROUTE_TAX_STOP"
    return "OK_CURRENT_BOOKING"
runs = [c for c, v in ALL.items() if v["profile"] not in ("REGRESSION", "PRESERVE")]
ann = []
for c in runs:
    d = s(c).reset_index(); d.insert(0, "case_id", c); k = 1
    for n, v in flags(c).items(): d.insert(k, n, v); k += 1
    d["status"] = status(c); ann.append(d)
pd.concat(ann).to_csv("Data/Comparison_Annual_M24j.csv", index=False, float_format="%.8g")
cum = []
for c in runs:
    d = s(c); f = flags(c)
    for n, (u, kind, _) in M.items():
        v = d[n].sum() if kind == "flow" else d[n].loc[2055]
        cum.append(dict(case_id=c, **f, metric=n, aggregation="sum_2027_2055" if kind == "flow" else "value_2055", value=None if pd.isna(v) else v, unit=u, status="MISSING" if pd.isna(v) else status(c)))
pd.DataFrame(cum).to_csv("Data/Comparison_Cumulative_M24j.csv", index=False, float_format="%.8g")
w = csv.writer(open("Data/Comparison_Column_Dictionary_M24j.csv", "w", newline="", encoding="utf-8"), lineterminator="\n"); w.writerow(["column", "unit", "aggregation", "definition"])
for n, (u, k, d) in M.items(): w.writerow([n, u, "sum" if k == "flow" else "2055 value", d])
for n, d in (("case_id", "run id (Config/Cases.csv, Reused_Cases.csv)"), ("price_response_eps", "0 quantity fixed, 0.5 half, 1 nominal fixed; diagnostic, not estimated"), ("route_tax_posting", "OFF, STOP (share unidentified) or TEST_UPPER_BOUND"), ("status", "data-quality / STOP label")): w.writerow([n, "-", "-", d])

# ---- differences: policy gaps per variant and switch effects
VAR = [("現行", "G24S", "H24P", "G24B"), ("M24i家計分離(M整合)", "V24I", "V24J", "V24K"), ("M24i分離＋接続(M整合)", "V24C", "V24D", "V24E"), ("M24j家計＋NPISH分離", "K24I", None, None), ("M24j分離＋接続", "K24C", "K24D", "K24E"),
       ("現行＋比例回収", "H24A", None, None), ("M24j分離＋接続＋比例", "K24AB", None, None), ("経路税試験", "K24T", None, None), ("経路税試験＋接続＋比例", "K24TA", None, None),
       ("現行・共通分離", "H24GH", None, None), ("M24i分離＋接続(M整合)・共通分離", "V24HB", None, None), ("M24j分離＋接続・共通分離", "K24H", None, None)]
EN = ("数量固定", "中間0.5", "名目固定"); PK = (("Q", "SQ"), ("F", "F"), ("N", "N3"))
rows = []
def put(group, label, a, b, a_case, b_case):
    d = a - b
    for n, (u, kind, _) in M.items():
        v = d[n].sum() if kind == "flow" else d[n].loc[2055]
        rows.append(dict(group=group, comparison=label, case_a=a_case, case_b=b_case, metric=n, aggregation="sum_2027_2055" if kind == "flow" else "value_2055", difference=v, unit=u,
                         status="TEST_INPUT" if "試験" in label else "DIAGNOSTIC_CANDIDATE"))
def diff(group, label, a, b): put(group, label, s(a), s(b), a, b)
for lab, *pre in VAR:
    for e, x in enumerate(pre):
        if x is None: continue
        for k, p in PK[1:]: diff("policy_gap", f"{p}-SQ｜{lab}｜{EN[e]}", x + k, x + "Q")
for k, p in PK:
    for e, (i, c_, ji, jc) in enumerate((("V24I", "V24C", "K24I", "K24C"), ("V24J", "V24D", None, "K24D"), ("V24K", "V24E", None, "K24E"))):
        base = ("G24S", "H24P", "G24B")[e]
        diff("switch", f"{p} 家計分離｜{EN[e]}", i + k, base + k); diff("switch", f"{p} 内部接続（M24i分離後）｜{EN[e]}", c_ + k, i + k); diff("switch", f"{p} NPISH分離（接続後）｜{EN[e]}", jc + k, c_ + k)
    diff("switch", f"{p} NPISH分離（接続なし）｜数量固定", "K24I" + k, "V24I" + k); diff("switch", f"{p} 内部接続（NPISH分離後）｜数量固定", "K24C" + k, "K24I" + k)
    diff("switch", f"{p} 比例回収（統合後）｜数量固定", "K24AB" + k, "K24C" + k); diff("switch", f"{p} 経路税の試験計上｜数量固定", "K24T" + k, "K24I" + k); diff("switch", f"{p} 共通分離（統合後）｜数量固定", "K24H" + k, "K24C" + k)
for k, p in PK[:2]: diff("m05", f"{p} −0.5% M24j−現行", "K24M" + k, "I24N0" + k); diff("m05", f"{p} −0.5% NPISH分離の追加", "K24M" + k, "V24M" + k)
diff("rebate", "F 広基化＋還元 NPISH分離の追加", "K24RB", "V24RB")
C = pd.DataFrame(rows); C.to_csv("Data/Control_Comparison_M24j.csv", index=False, float_format="%.8g")

# ---- route totals per case
rt = RT_.groupby(["case", "policy", "route", "credit_class", "price_linked", "status"], dropna=False)[["foreign_payment_accrued", "foreign_payment_paid", "foreign_payment_unpaid", "tax_wedge_in_foreign_payment", "import_tax_posted", "input_credit", "import_tax_paid", "import_tax_unpaid", "unposted_upper_bound_tax"]].sum().reset_index()
rt.insert(rt.shape[1], "unit", "trn yen, sum 2027-2055"); rt.to_csv("Data/Import_Routes_Cumulative_M24j.csv", index=False, float_format="%.8g")

# ---- decomposition of real-GDP gaps (ordered, order dependent)
tot = lambda c, n="real_gdp_constant_price": s(c)[n].sum()
dec = []
for gap, k in (("F-SQ", "F"), ("N3-SQ", "N")):
    for e, b, i, c_, j in ((0, "G24S", "V24I", "V24C", "K24C"), (1, "H24P", "V24J", "V24D", "K24D"), (2, "G24B", "V24K", "V24E", "K24E")):
        f = lambda p, n="real_gdp_constant_price": tot(p + k, n) - tot(p + "Q", n)
        start = f(b, "real_gdp_current")
        steps = [("measurement_constant_price", f(b) - start), ("import_separation_household", f(i) - f(b)), ("internal_connection", f(c_) - f(i)), ("import_separation_npish", f(j) - f(c_))]
        if e == 0: steps += [("pro_rata_recovery", f("K24AB") - f(j))]
        level = start
        dec.append(dict(gap=gap, behaviour=EN[e], order=0, step="start_current_measure", contribution=start, level=start, unit="trn yen 2026 prices, sum 2027-2055"))
        for n, (name, v) in enumerate(steps, 1):
            level += v; dec.append(dict(gap=gap, behaviour=EN[e], order=n, step=name, contribution=v, level=level, unit="trn yen 2026 prices, sum 2027-2055"))
        if e == 0:
            dec.append(dict(gap=gap, behaviour=EN[e], order=90, step="ALT_ORDER_npish_before_connection", contribution=f("K24I") - f(i), level=f("K24I"), unit="alternative order"))
            dec.append(dict(gap=gap, behaviour=EN[e], order=91, step="ALT_ORDER_connection_after_npish", contribution=f("K24C") - f("K24I"), level=f("K24C"), unit="alternative order"))
            dec.append(dict(gap=gap, behaviour=EN[e], order=92, step="real_gdp_incl_npish_wedge_removed_at_end", contribution=f("K24C", "real_gdp_constant_price_incl_npish") - f("K24C"), level=f("K24C", "real_gdp_constant_price_incl_npish"), unit="measurement variant"))
pd.DataFrame(dec).to_csv("Data/Decomposition_M24j.csv", index=False, float_format="%.6f")
for (g, b), x in pd.DataFrame(dec).groupby(["gap", "behaviour"], sort=False): print(g, b, " ".join(f"{r.step}={r.contribution:.1f}" for r in x.itertuples()))
# N3 review outcomes
N = pd.read_csv("Data/N3_Review_Trace_M24j.csv"); n = N[N.year >= 2030]
o = []
for c, x in n.groupby("case"):
    o.append(dict(case_id=c, **flags(c), rate_2040=float(x[x.year == 2040].executed_rate.iloc[0]), rate_2055=float(x[x.year == 2055].executed_rate.iloc[0]),
                  path=" ".join(f"{int(r.year)}:{r.executed_rate * 100:.0f}" for r in x.itertuples() if abs(r.executed_rate - r.rate_before) > 1e-12)))
pd.DataFrame(o).to_csv("Data/N3_Judgement_Outcomes_M24j.csv", index=False)
