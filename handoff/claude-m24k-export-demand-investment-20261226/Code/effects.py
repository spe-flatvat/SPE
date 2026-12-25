"""Comparison CSVs (annual, cumulative), control differences and decomposition.
effects.py RUNS  (from the delivery root, after checks.py and `annual.py RUNS Data Data/All_Cases_M24k.csv`)."""
import csv, os, sys
import pandas as pd
R = sys.argv[1]
read = lambda p: list(csv.DictReader(open(p, encoding="utf-8")))
new = {r["case"]: r for r in read("Config/Cases.csv")}; old = {r["case"]: r for r in read("Config/Reused_Cases.csv")}; ALL = {**old, **new}
load = lambda n: pd.read_csv(f"Data/{n}.csv").set_index(["case", "year"])
G = load("GDP_Composition_Annual_M24k"); E = load("Export_ROW_Annual_M24k"); I = load("Consumption_Investment_Capital_Annual_M24k"); A = load("Annual_Comparison")
M = {}
def m(n, src, col, unit, kind, d): M[n] = (src, col, unit, kind, d)
for n, d in (("gdp_nominal", "nominal GDP"), ("market_consumption_nominal", "household market consumption"), ("npish_consumption_nominal", "NPISH consumption incl. CFC"), ("HH_housing_inv", "housing investment"),
             ("I_firm", "business investment"), ("I_gg", "government investment"), ("I_npish", "NPISH investment"), ("X", "exports"), ("M", "imports"), ("net_exports", "X - M")): m(n, G, n, "trn yen, nominal", "flow", d)
for n, d in (("real_gdp_constant_price", "real GDP, constant base prices (household wedge removed)"), ("real_gdp_constant_price_incl_npish", "same, also removing the NPISH wedge"),
             ("real_gdp_current", "real GDP, nominal / deflator"), ("capacity", "production capacity")): m(n, G, n, "trn yen, 2026 prices", "flow", d)
m("capital_close", G, "capital_close", "trn yen, model units", "stock", "capital stock at year end")
m("fill_ratio", G, "RAT_scale", "ratio", "mean", "capacity fill ratio (1 = no rationing)")
for n, c_, d in (("export_order_nominal", "export_order_nominal", "export orders"), ("export_unfilled_supply", "export_unfilled_supply", "export orders not filled for lack of capacity"),
                 ("export_delivered_accrued", "export_delivered_accrued", "export sales accrued"), ("export_cash_current", "export_cash_current", "export cash received in the year of sale"), ("export_unpaid_current", "export_unpaid_current", "export sales unpaid in the year")): m(n, E, c_, "trn yen, nominal", "flow", d)
for n, d in (("export_order_real", "export orders"), ("export_delivered_real", "export sales")): m(n, E, n, "trn yen, 2026 prices", "flow", d)
for n, c_, d in (("nfc_claims_on_row", "nfc_claims_on_row_close", "NFC claims on the rest of the world"), ("row_deposit", "row_deposit_close", "ROW deposit"), ("row_restricted_deposit", "row_restricted_close", "ROW restricted deposit")): m(n, E, c_, "trn yen, nominal", "stock", d)
for n, d in (("consumption_desired", "household desired consumption"), ("consumption_financed", "household financed consumption"), ("consumption_unrealised", "consumption not delivered (capacity)"),
             ("firm_replacement_wanted", "replacement investment wanted"), ("firm_expansion_wanted", "expansion investment wanted"), ("firm_orders_financed_replacement", "financed replacement orders"), ("firm_orders_financed_expansion", "financed expansion orders"),
             ("firm_unfunded", "investment not funded"), ("shift_to_replacement", "consumption capacity shifted to replacement investment"), ("firm_undelivered", "investment orders not delivered"), ("firm_borrow_plan", "planned investment borrowing"),
             ("nominal_capital_formation", "recorded capital formation")): m(n, I, n, "trn yen, nominal", "flow", d)
for n, d in (("npish_investment_volume", "NPISH investment volume"), ("real_capital_formation", "capital formation / investment price")): m(n, I, n, "trn yen, base prices", "flow", d)
for n, k, u, d in (("nominal_tax", "flow", "trn yen, nominal", "tax accrued"), ("nfc_credit_demand", "flow", "trn yen, nominal", "NFC new credit demand"), ("nfc_credit_approved", "flow", "trn yen, nominal", "NFC new credit approved"),
                   ("gov_unfunded_central_local", "flow", "trn yen, nominal", "central + local uncovered funding"), ("gov_debt_gg", "stock", "trn yen, nominal", "general government debt"), ("gov_payable_close", "stock", "trn yen, nominal", "government unpaid payables"),
                   ("nfc_deposit", "stock", "trn yen, nominal", "NFC deposits"), ("nfc_loans_close", "stock", "trn yen, nominal", "NFC loans")): m(n, A, n, u, k, d)
AGG = dict(flow="sum_2027_2055", stock="value_2055", mean="mean_2027_2055")
def series(c):
    y = G.loc[c].index
    return pd.DataFrame({n: (src.loc[c][col].reindex(y) if col in src.columns else float("nan")) for n, (src, col, u, k, d) in M.items()}, index=y)
_S = {}
def s(c):
    if c not in _S: _S[c] = series(c)
    return _S[c]
def agg(d, n):
    k = M[n][3]; x = d[n]
    if x.isna().all(): return float("nan")
    return x.sum(min_count=1) if k == "flow" else (x.loc[2055] if k == "stock" else x.mean())
def flags(c):
    v = ALL[c]; fb = v["feedback"].split(",") if v.get("feedback") else []
    return dict(policy=v["policy"], growth=float(v["growth"]), price_response_eps=float(v["eps"]), export_demand=v["export_demand"], export_growth=float(v["export_growth"] or 0), export_supply=v["export_supply"],
                shift=v["shift"], npish_investment=v["npish_investment"], f_rebate=int(v["rebate"] == "1"), run_source="M24K_NEW" if c in new else "REUSED_M24J")
status = lambda c: "BASELINE_CURRENT_RULE" if ALL[c]["export_demand"] == "NOMINAL_GDP" and ALL[c]["shift"] != "NONE" and ALL[c]["npish_investment"] != "VOLUME" else "DIAGNOSTIC_CANDIDATE_NOT_ADOPTED"
runs = [c for c, v in ALL.items() if v["profile"] not in ("REGRESSION", "PRESERVE", "REPEAT")]
ann = []
for c in runs:
    d = s(c).reset_index(); d.insert(0, "case_id", c)
    for i, (n, v) in enumerate(flags(c).items(), 1): d.insert(i, n, v)
    d["status"] = status(c); ann.append(d)
pd.concat(ann).to_csv("Data/Comparison_Annual_M24k.csv", index=False, float_format="%.8g")
cum = []
for c in runs:
    for n, (src, col, u, k, d) in M.items():
        v = agg(s(c), n)
        cum.append(dict(case_id=c, **flags(c), metric=n, aggregation=AGG[k], value=None if pd.isna(v) else v, unit=u, status="MISSING" if pd.isna(v) else status(c)))
pd.DataFrame(cum).to_csv("Data/Comparison_Cumulative_M24k.csv", index=False, float_format="%.8g")
w = csv.writer(open("Data/Comparison_Column_Dictionary_M24k.csv", "w", newline="", encoding="utf-8"), lineterminator="\n"); w.writerow(["column", "unit", "aggregation", "definition"])
for n, (src, col, u, k, d) in M.items(): w.writerow([n, u, AGG[k], d])
for n, d in (("case_id", "run id (Config/Cases.csv, Reused_Cases.csv)"), ("price_response_eps", "0 quantity fixed, 0.5 half, 1 nominal fixed; diagnostic, not estimated"), ("export_demand", "NOMINAL_GDP (current), VOLUME or PATH (diagnostic)"),
             ("export_growth", "assumed real external growth with VOLUME; diagnostic"), ("status", "BASELINE_CURRENT_RULE or DIAGNOSTIC_CANDIDATE_NOT_ADOPTED; MISSING = not produced by the run")): w.writerow([n, "-", "-", d])

rows = []
def put(group, label, d, ca, cb):
    for n, (src, col, u, k, _) in M.items():
        rows.append(dict(group=group, comparison=label, case_a=ca, case_b=cb, metric=n, aggregation=AGG[k], difference=d[n], unit=u, status="DIAGNOSTIC_CANDIDATE"))
tot = lambda c: pd.Series({n: agg(s(c), n) for n in M})
def diff(group, label, a, b): put(group, label, tot(a) - tot(b), a, b)
PK = (("Q", "SQ"), ("F", "F"), ("N", "N3"))
VAR = [("M24j基準", "K24C"), ("外需数量固定のみ", "MKEV"), ("外需SQ共通経路のみ", "MKEP"), ("外需固定＋供給共有", "MKES"), ("振替なしのみ", "MKSN"), ("NPISH投資固定のみ", "MKNI"), ("統合", "MKI"), ("統合＋振替なし", "MKIS"),
       ("M24j基準・中間0.5", "K24D"), ("統合・中間0.5", "MKH"), ("M24j基準・名目固定", "K24E"), ("統合・名目固定", "MKU"), ("統合・外需+1%", "MKG"), ("M24j基準・−0.5%", "K24M"), ("統合・−0.5%", "MKM")]
have = lambda c: c in ALL
for lab, p in VAR:
    for k, pn in PK[1:]:
        if have(p + k) and have(p + "Q"): diff("policy_gap", f"{pn}-SQ｜{lab}", p + k, p + "Q")
for k, pn in PK:
    for lab, a, b in (("外需数量固定のみ", "MKEV", "K24C"), ("外需SQ共通経路のみ", "MKEP", "K24C"), ("供給共有の追加（外需固定後）", "MKES", "MKEV"), ("振替なしのみ", "MKSN", "K24C"), ("NPISH投資固定のみ", "MKNI", "K24C"),
                      ("統合の総効果", "MKI", "K24C"), ("統合下の振替なし", "MKIS", "MKI"), ("統合の総効果・中間0.5", "MKH", "K24D"), ("統合の総効果・名目固定", "MKU", "K24E"), ("外需+1%（統合下）", "MKG", "MKI"), ("統合の総効果・−0.5%", "MKM", "K24M")):
        if have(a + k) and have(b + k): diff("switch", f"{pn} {lab}", a + k, b + k)
    put("interaction", f"{pn} 統合−(外需固定＋共有)−NPISH固定", (tot("MKI" + k) - tot("K24C" + k)) - (tot("MKES" + k) - tot("K24C" + k)) - (tot("MKNI" + k) - tot("K24C" + k)), "MKI" + k, "K24C" + k)
    put("interaction", f"{pn} 振替なし効果の差（統合下−基準下）", (tot("MKIS" + k) - tot("MKI" + k)) - (tot("MKSN" + k) - tot("K24C" + k)), "MKIS" + k, "MKSN" + k)
diff("rebate", "F 広基化＋還元（接続なし）：統合の総効果", "MKBF", "K24RB")
pd.DataFrame(rows).to_csv("Data/Control_Comparison_M24k.csv", index=False, float_format="%.8g")

dec = []
for gap, k in (("F-SQ", "F"), ("N3-SQ", "N")):
    for metric in ("real_gdp_constant_price", "real_gdp_constant_price_incl_npish", "gdp_nominal", "export_delivered_real", "consumption_unrealised", "capital_close", "gov_debt_gg"):
        f = lambda p: agg(s(p + k), metric) - agg(s(p + "Q"), metric)
        for order, seq in (("A_export_first", (("external_demand_volume", "MKEV"), ("capacity_sharing", "MKES"), ("npish_investment_volume", "MKI"))), ("B_npish_first", (("npish_investment_volume", "MKNI"), ("external_demand_and_sharing", "MKI")))):
            level = f("K24C"); dec.append(dict(gap=gap, metric=metric, order=order, n=0, step="start_M24j", contribution=level, level=level, unit=M[metric][2], aggregation=AGG[M[metric][3]]))
            for n, (name, p) in enumerate(seq, 1):
                v = f(p) - level; level = f(p); dec.append(dict(gap=gap, metric=metric, order=order, n=n, step=name, contribution=v, level=level, unit=M[metric][2], aggregation=AGG[M[metric][3]]))
pd.DataFrame(dec).to_csv("Data/Decomposition_M24k.csv", index=False, float_format="%.6f")
for (g, mt, o), x in pd.DataFrame(dec).groupby(["gap", "metric", "order"], sort=False):
    if mt == "real_gdp_constant_price": print(g, o, " ".join(f"{r.step}={r.contribution:.1f}" for r in x.itertuples()))
N = pd.read_csv("Data/N3_Review_Trace_M24k.csv"); n = N[N.year >= 2030]; o = []
for c, x in n.groupby("case"):
    o.append(dict(case_id=c, **flags(c), rate_2040=float(x[x.year == 2040].executed_rate.iloc[0]), rate_2055=float(x[x.year == 2055].executed_rate.iloc[0]),
                  path=" ".join(f"{int(r.year)}:{r.executed_rate * 100:.0f}" for r in x.itertuples() if abs(r.executed_rate - r.rate_before) > 1e-12)))
pd.DataFrame(o).to_csv("Data/N3_Judgement_Outcomes_M24k.csv", index=False)
fr = []
for c in runs:
    p = f"{R}/X_{c}/F_Rebate_Annual.csv"
    if os.path.exists(p):
        d = pd.read_csv(p); d.insert(0, "case_id", c); fr.append(d)
if fr: pd.concat(fr).to_csv("Data/F_Rebate_Annual_M24k.csv", index=False, float_format="%.8g")
