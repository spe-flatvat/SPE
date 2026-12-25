"""M24l comparison CSVs (annual, cumulative), control differences and decomposition.
effects.py RUNS  (from the delivery root, after checks.py and `annual.py RUNS Data Data/All_Cases_M24l.csv`)."""
import csv, sys
import pandas as pd
R = sys.argv[1]
read = lambda p: list(csv.DictReader(open(p, encoding="utf-8")))
new = {r["case"]: r for r in read("Config/Cases.csv")}; old = {r["case"]: r for r in read("Config/Reused_Cases.csv")}; ALL = {**old, **new}
load = lambda n: pd.read_csv(f"Data/{n}.csv").set_index(["case", "year"])
G = load("GDP_Composition_Annual_M24l"); T = load("Export_Trade_Credit_Annual_M24l"); W = load("ROW_Funds_Annual_M24l"); D = load("Domestic_Firm_Cash_Annual_M24l"); A = load("Annual_Comparison")
M = {}
def m(n, src, col, unit, kind, d): M[n] = (src, col, unit, kind, d)
nom, stk = "trn yen, nominal", "stock"
for n, d in (("gdp_nominal", "nominal GDP"), ("owner_service", "imputed rent (owner-occupied housing service)"), ("market_consumption_nominal", "household market consumption"), ("npish_consumption_nominal", "NPISH consumption incl. CFC"), ("HH_housing_inv", "housing investment"), ("I_firm", "business investment"),
             ("I_gg", "government investment"), ("I_npish", "NPISH investment"), ("government_consumption", "government consumption incl. CFC"), ("X", "exports"), ("M", "imports"), ("net_exports", "X - M"), ("undelivered_adjustment", "unpaid domestic orders removed from GDP")): m(n, G, n, nom, "flow", d)
for n, d in (("real_gdp_constant_price", "real GDP, constant base prices"), ("real_gdp_current", "real GDP, nominal / deflator"), ("capacity", "production capacity")): m(n, G, n, "trn yen, 2026 prices", "flow", d)
m("capital_close", G, "capital_close", "trn yen, model units", stk, "capital stock at year end"); m("fill_ratio", G, "fill_ratio", "ratio", "mean", "capacity fill ratio (1 = no rationing)")
for n, d in (("export_demand_order", "export orders before credit and capacity"), ("export_unfilled_credit", "orders not accepted: assumed credit limit"), ("export_unfilled_supply", "orders not filled: capacity"), ("export_delivered", "export sales accrued"),
             ("export_cash_current", "export cash received in the year of sale"), ("export_cash_old", "cash collected on earlier years' export claims"), ("export_cash_total", "all export cash (NFC and financial holders)")): m(n, T, n, nom, "flow", d)
for n, d in (("nfc_claims_close", "NFC claims on ROW for exports"), ("bank_claims_close", "export claims held by financial institutions")): m(n, T, n, nom, stk, d)
for n, c_, d in (("row_deposit", "close_deposit", "ROW deposit"), ("row_restricted_deposit", "restricted_close", "ROW restricted deposit"), ("row_claims_all", "row_claims_all_holders", "all claims on ROW")): m(n, W, c_, nom, stk, d)
for n, c_, d in (("row_current_unpaid", "current_items_unpaid", "ROW current-year items left unpaid"), ("clr_lineage_release", "clr_lineage_release", "restricted cash released by CLR lineage (diagnostic)"), ("row_payments_total", "payments_total", "all ROW payments")): m(n, W, c_, nom, "flow", d)
for n, c_, k, d in (("nfc_deposit", "nfc_deposit_close", stk, "NFC deposits"), ("nfc_unpaid_new", "nfc_unpaid_new", "flow", "NFC bills unpaid in the year"), ("nfc_unpaid_wages", "of_which_unpaid_wages", "flow", "of which wages and employer contributions"),
                    ("nfc_paid_wages", "paid_wages_contrib", "flow", "wages and contributions paid"), ("nfc_paid_taxes", "paid_taxes", "flow", "taxes paid"), ("nfc_paid_dividends", "paid_dividends", "flow", "profit-linked dividends paid"),
                    ("nfc_loans_close", "nfc_loans_close", stk, "NFC loans"), ("nfc_credit_demand", "credit_demand", "flow", "NFC new credit demand"), ("nfc_credit_approved", "credit_approved", "flow", "NFC new credit approved"), ("nfc_principal_repaid", "principal_repaid", "flow", "NFC principal repaid"),
                    ("bank_liquidity_cap", "bank_liquidity_cap", stk, "bank lending room from liquidity"), ("fin_deposit", "fin_deposit", stk, "financial sector settlement deposit (negative = pre-existing overdraw)"), ("firm_investment_unfunded", "investment_unfunded", "flow", "investment not funded")): m(n, D, c_, nom, k, d)
for n, k, d in (("nominal_tax", "flow", "tax accrued"), ("gov_debt_gg", stk, "general government debt"), ("gov_payable_close", stk, "government unpaid payables (read together with debt)"), ("gov_unfunded_central_local", "flow", "central + local uncovered funding")): m(n, A, n, nom, k, d)
AGG = dict(flow="sum_2027_2055", stock="value_2055", mean="mean_2027_2055")
_S = {}
def s(c):
    if c not in _S:
        y = G.loc[c].index
        _S[c] = pd.DataFrame({n: (src.loc[c][col].reindex(y) if col in src.columns else float("nan")) for n, (src, col, u, k, d) in M.items()}, index=y)
    return _S[c]
def agg(c, n):
    k = M[n][3]; x = s(c)[n]
    if x.isna().all(): return float("nan")
    return x.sum(min_count=1) if k == "flow" else (x.loc[2055] if k == stk else x.mean())
V = pd.read_csv("Data/Export_Claim_Vintages_M24l.csv")
def derived(c):
    v = V[V.case == c]; acc = v.export_accrued.sum()
    first = lambda col: next((int(y) for y, x in s(c)[col].items() if pd.notna(x) and x < 1.0), None)
    return dict(export_collect_share_year0=(v.paid_in_year.sum() / acc if acc else None, "ratio", "cumulative"), export_collect_share_by_2055=((acc - v.outstanding_2055.sum()) / acc if acc else None, "ratio", "cumulative"),
                first_year_nfc_deposit_below_1=(first("nfc_deposit"), "year", "first_year"), first_year_bank_liquidity_below_1=(first("bank_liquidity_cap"), "year", "first_year"))
def flags(c):
    v = ALL[c]; g = lambda k, d: v.get(k) or d
    return dict(policy=v["policy"], growth=float(g("growth", 0)), price_response_eps=float(g("eps", 0)), export_demand=g("export_demand", "NONE"), clr_lineage=int(g("clr_lineage", "0") == "1"), hurdle_waiver=int(g("hurdle_waiver", "0") == "1"),
                row_allocation=g("row_allocation", "EXISTING"), export_credit_years_assumed=g("credit_years", "NONE"), row_bond=g("row_bond", "NONE"), run_source="M24L_NEW" if c in new else "REUSED")
def status(c):
    if ALL[c]["profile"] == "PRESERVE" or c.startswith("K24C"): return "BASELINE_CURRENT_RULE" if c.startswith(("K24C", "MLP")) else "DIAGNOSTIC_CANDIDATE_NOT_ADOPTED"
    return "DIAGNOSTIC_CANDIDATE_NOT_ADOPTED"
runs = [c for c, v in ALL.items() if v["profile"] not in ("REGRESSION", "PRESERVE", "REPEAT")]
ann = []
for c in runs:
    d = s(c).reset_index(); d.insert(0, "case_id", c)
    for i, (n, v) in enumerate(flags(c).items(), 1): d.insert(i, n, v)
    d["status"] = status(c); ann.append(d)
pd.concat(ann).to_csv("Data/Comparison_Annual_M24l.csv", index=False, float_format="%.8g")
cum = []
for c in runs:
    vals = [(n, agg(c, n), M[n][2], AGG[M[n][3]]) for n in M] + [(n, v, u, a) for n, (v, u, a) in derived(c).items()]
    for n, v, u, a in vals:
        none = v is None or pd.isna(v)
        cum.append(dict(case_id=c, **flags(c), metric=n, aggregation=a, value=None if none else v, unit=u, status=("NOT_REACHED_BY_2055" if a == "first_year" else "MISSING") if none else status(c)))
pd.DataFrame(cum).to_csv("Data/Comparison_Cumulative_M24l.csv", index=False, float_format="%.8g")
w = csv.writer(open("Data/Comparison_Column_Dictionary_M24l.csv", "w", newline="", encoding="utf-8"), lineterminator="\n"); w.writerow(["column", "unit", "aggregation", "definition"])
for n, (src, col, u, k, d) in M.items(): w.writerow([n, u, AGG[k], d])
for n, u, a, d in (("export_collect_share_year0", "ratio", "cumulative", "share of 2027-2055 export sales paid in the year of sale"), ("export_collect_share_by_2055", "ratio", "cumulative", "share collected by end-2055; recent years had little time, not a final rate"),
                   ("first_year_nfc_deposit_below_1", "year", "first_year", "first year NFC year-end deposit < 1 trn"), ("first_year_bank_liquidity_below_1", "year", "first_year", "first year bank lending room from liquidity < 1 trn")): w.writerow([n, u, a, d])

rows = []
tot = lambda c: pd.Series({n: agg(c, n) for n in M})
def put(group, label, d, a, b):
    for n, (src, col, u, k, _) in M.items(): rows.append(dict(group=group, comparison=label, case_a=a, case_b=b, metric=n, aggregation=AGG[k], difference=d[n], unit=u, status="DIAGNOSTIC_CANDIDATE"))
def diff(group, label, a, b): put(group, label, tot(a) - tot(b), a, b)
PK = (("Q", "SQ"), ("F", "F"), ("N", "N3")); have = lambda c: c in ALL
VAR = [("M24j基準", "K24C"), ("主候補", "MLB"), ("信用上限1年", "MLT"), ("信用上限3年", "MLS"), ("当年分優先", "MLA"), ("CLR系譜", "MLC"), ("ハードル免除", "MLW"), ("ROW債", "MLF"), ("CLR＋免除", "MLX"), ("CLR＋上限1年", "MLY"),
       ("中間0.5", "MLH"), ("名目固定", "MLU"), ("数量固定", "MLV"), ("−0.5%", "MLM")]
for lab, p in VAR:
    for k, pn in PK[1:]:
        if have(p + k) and have(p + "Q"): diff("policy_gap", f"{pn}-SQ｜{lab}", p + k, p + "Q")
for k, pn in PK:
    b = "MLB" + k
    for p, lab in (("MLT", "信用上限1年"), ("MLS", "信用上限3年"), ("MLA", "当年分優先"), ("MLC", "CLR系譜"), ("MLW", "ハードル免除"), ("MLF", "ROW債の現金引受"), ("MLX", "CLR＋免除"), ("MLY", "CLR＋上限1年"),
                   ("MLH", "中間0.5"), ("MLU", "名目固定"), ("MLV", "数量固定"), ("MLM", "−0.5%")):
        if have(p + k): diff("switch_vs_main", f"{pn} {lab}−主候補", p + k, b)
    for lab, a, c_ in (("主候補−M24j基準", b, "K24C" + k), ("主候補−M24k統合(数量固定)", b, "MKI" + k), ("主候補−外需共通経路のみ", b, "MKEP" + k)):
        if have(c_): diff("switch_vs_earlier", f"{pn} {lab}", a, c_)
    for lab, ab, x, y in (("CLR×免除の重複（非加法分）", "MLX", "MLC", "MLW"), ("CLR×上限1年の重複（非加法分）", "MLY", "MLC", "MLT")):
        if have(ab + k): put("interaction", f"{pn} {lab}", (tot(ab + k) - tot(b)) - (tot(x + k) - tot(b)) - (tot(y + k) - tot(b)), ab + k, b)
pd.DataFrame(rows).to_csv("Data/Control_Comparison_M24l.csv", index=False, float_format="%.8g")

# decomposition of the nominal GDP difference into expenditure components (identity), case vs main
parts = [("owner_service", 1), ("market_consumption_nominal", 1), ("npish_consumption_nominal", 1), ("HH_housing_inv", 1), ("I_firm", 1), ("I_gg", 1), ("I_npish", 1), ("government_consumption", 1), ("X", 1), ("M", -1), ("undelivered_adjustment", -1)]
dec = []; worst = 0.0
for x in pd.DataFrame(rows).query("group != 'policy_gap' and group != 'interaction' and metric == 'gdp_nominal'").itertuples():
    total = 0.0
    for n, sign in parts:
        v = sign * (agg(x.case_a, n) - agg(x.case_b, n)); total += v
        dec.append(dict(comparison=x.comparison, case_a=x.case_a, case_b=x.case_b, component=n, contribution=v, unit=nom, aggregation="sum_2027_2055"))
    worst = max(worst, abs(total - x.difference))
    dec.append(dict(comparison=x.comparison, case_a=x.case_a, case_b=x.case_b, component="TOTAL_gdp_nominal", contribution=x.difference, unit=nom, aggregation="sum_2027_2055"))
pd.DataFrame(dec).to_csv("Data/Decomposition_M24l.csv", index=False, float_format="%.6f")
print("decomposition max identity gap", worst)
N = pd.read_csv("Data/N3_Review_Trace_M24l.csv"); n = N[N.year >= 2030]; o = []
for c, x in n.groupby("case"):
    o.append(dict(case_id=c, **flags(c), rate_2040=float(x[x.year == 2040].executed_rate.iloc[0]), rate_2055=float(x[x.year == 2055].executed_rate.iloc[0]),
                  path=" ".join(f"{int(r.year)}:{r.executed_rate * 100:.0f}" for r in x.itertuples() if abs(r.executed_rate - r.rate_before) > 1e-12)))
pd.DataFrame(o).to_csv("Data/N3_Judgement_Outcomes_M24l.csv", index=False)
