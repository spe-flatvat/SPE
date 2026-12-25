"""M24m comparison CSVs: annual, cumulative, differences and decompositions.  effects.py  (from the delivery root, after annual.py)."""
import sys
import pandas as pd
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from common import cases, is_run
new, old, ALL = cases()
T = {n: pd.read_csv(f"Data/{n}_M24m.csv").set_index(["case", "year"]) for n in ("Firm_Funds", "Firm_Payments", "Investment_Capital", "Bank_Liquidity")}
G = pd.read_csv("Data/GDP_Composition_M24m.csv").set_index(["case", "year"])
M = {}
def m(n, tab, col, kind, unit, d): M[n] = (tab, col, kind, unit, d)
nom = "trn yen, nominal"; real = "trn yen, 2026 prices"; mod = "trn yen, model units"
for col, d in (("gdp_nominal", "nominal GDP"), ("owner_service", "imputed rent"), ("market_consumption_nominal", "household market consumption"), ("npish_consumption_nominal", "NPISH consumption"), ("HH_housing_inv", "housing investment"), ("I_firm", "business investment"),
               ("I_gg", "government investment"), ("I_npish", "NPISH investment"), ("government_consumption", "government consumption incl. CFC"), ("X", "exports"), ("M", "imports"), ("undelivered_adjustment", "unpaid domestic orders removed from GDP")): m(col, G, col, "flow", nom, d)
m("real_gdp", "Investment_Capital", "real_gdp", "flow", real, "real GDP, constant base prices"); m("capacity", "Investment_Capital", "capacity", "flow", real, "production capacity")
m("capital_close", "Investment_Capital", "capital_close", "stock", mod, "capital stock at year end"); m("total_formation_real", "Investment_Capital", "total_formation_real", "flow", real, "gross capital formation, all sectors")
m("business_investment_real", "Investment_Capital", "business_investment_real", "flow", real, "business capital formation"); m("depreciation_real", "Investment_Capital", "depreciation_real", "flow", real, "depreciation")
for col, d in (("replacement_wanted", "replacement wanted"), ("replacement_ordered", "replacement ordered"), ("expansion_ordered", "expansion ordered"), ("investment_budget", "investment budget"), ("orders_above_budget", "orders above budget (floor)"), ("own_account_supply", "investment supplied inside the firm sector")): m(col, "Investment_Capital", col, "flow", nom, d)
for col, d in (("of_which_unpaid_bills_retained", "unpaid bills of the year"), ("noncash_receipts_in_internal_funds", "non-cash receipts"), ("operating_cash_used_for_investment", "operating cash used by the investment rule"), ("credit_executed", "bank credit executed"), ("borrowing_planned_above_executed", "planned borrowing without bank execution"), ("unapproved_borrowing_room", "unapproved borrowing room counted as funds")): m(col, "Firm_Funds", col, "flow", nom, d)
m("deposit_close", "Firm_Funds", "deposit_close", "stock", nom, "firm deposits")
for g in ("wages", "taxes", "interest", "import_content", "capex_import", "other", "dividends"): m(f"unpaid_{g}", "Firm_Payments", f"unpaid_{g}", "flow", nom, f"firm {g.replace('_', ' ')} unpaid in the year")
for g in ("wages", "taxes"): m(f"paid_{g}", "Firm_Payments", f"paid_{g}", "flow", nom, f"firm {g} paid")
m("firm_credit_approved", "Bank_Liquidity", "firm_credit_approved", "flow", nom, "firm credit approved"); m("lending_room_from_liquidity", "Bank_Liquidity", "lending_room_from_liquidity", "stock", nom, "bank lending room from liquidity")
AGG = dict(flow="sum_2027_2055", stock="value_2055")
def series(c, n):
    tab, col = M[n][0], M[n][1]; src = tab if isinstance(tab, pd.DataFrame) else T[tab]
    return src.loc[c][col]
agg = lambda c, n: series(c, n).sum(min_count=1) if M[n][2] == "flow" else series(c, n).loc[2055]
runs = [c for c, v in ALL.items() if is_run(v)]
def flags(c):
    v = ALL[c]; return dict(policy=v["policy"], variant=c[:3], label=v["label"], run_source="M24M_NEW" if c in new else "REUSED_M24L", status="DIAGNOSTIC_CANDIDATE_NOT_ADOPTED")
ann = []
for c in runs:
    d = pd.DataFrame({n: series(c, n) for n in M}).reset_index()
    for i, (k, v) in enumerate({"case_id": c, **flags(c)}.items()): d.insert(i, k, v)
    ann.append(d)
pd.concat(ann).to_csv("Data/Comparison_Annual_M24m.csv", index=False, float_format="%.8g")
first = lambda c, n: next((int(y) for y, x in series(c, n).items() if pd.notna(x) and x < 1.0), None)
cum = []
for c in runs:
    for n in M: cum.append(dict(case_id=c, **flags(c), metric=n, aggregation=AGG[M[n][2]], value=agg(c, n), unit=M[n][3]))
    for n, src in (("first_year_firm_deposit_below_1", "deposit_close"), ("first_year_bank_lending_room_below_1", "lending_room_from_liquidity")):
        y = first(c, src); cum.append(dict(case_id=c, **flags(c), metric=n, aggregation="first_year", value=y, unit="year" if y else "NOT_REACHED_BY_2055"))
pd.DataFrame(cum).to_csv("Data/Comparison_Cumulative_M24m.csv", index=False, float_format="%.8g")
pd.DataFrame([dict(column=n, unit=M[n][3], aggregation=AGG[M[n][2]], definition=M[n][4]) for n in M]).to_csv("Data/Comparison_Column_Dictionary_M24m.csv", index=False)
rows = []
def put(group, label, d, a, b):
    for n in M: rows.append(dict(group=group, comparison=label, case_a=a, case_b=b, metric=n, aggregation=AGG[M[n][2]], difference=d[n], unit=M[n][3]))
tot = lambda c: pd.Series({n: agg(c, n) for n in M})
diff = lambda group, label, a, b: put(group, label, tot(a) - tot(b), a, b)
PK = dict(Q="SQ", F="F", N="N3"); have = lambda c: c in ALL and is_run(ALL[c])
for pre, lab in (("MMG", "M24m主候補"), ("MLB", "M24l主候補"), ("MMF", "M24m＋ROW債"), ("MLF", "M24l＋ROW債"), ("MMW", "M24m＋免除"), ("MLW", "M24l＋免除"), ("MMU", "M24m｜価格反応1"), ("MLU", "M24l｜価格反応1"), ("MMM", "M24m｜−0.5%"), ("MLM", "M24l｜−0.5%")):
    for k in "FN":
        if have(pre + k): diff("policy_gap", f"{PK[k]}-SQ｜{lab}", pre + k, pre + "Q")
for k, pn in PK.items():
    for pre, ref, lab in (("MMG", "MLB", "M24m主候補−M24l主候補"), ("MMF", "MLF", "M24m−M24l（ROW債あり）"), ("MMW", "MLW", "M24m−M24l（免除あり）"), ("MMU", "MLU", "M24m−M24l（価格反応1）"), ("MMM", "MLM", "M24m−M24l（−0.5%）")):
        if have(pre + k): diff("candidate_vs_m24l", f"{pn} {lab}", pre + k, ref + k)
    for a, b, lab in (("MMF", "MMG", "ROW債の効果（M24m投資資金）"), ("MLF", "MLB", "ROW債の効果（M24l投資資金）"), ("MMW", "MMG", "ハードル免除の効果（M24m投資資金）"), ("MLW", "MLB", "ハードル免除の効果（M24l投資資金）")):
        if have(a + k): diff("control_effect", f"{pn} {lab}", a + k, b + k)
for a, b, lab in (("MMR", "MLB", "単独：未払留保を除外"), ("MMN", "MLB", "単独：非現金受取を除外"), ("MML", "MLB", "単独：承認なし枠を除外"), ("MMX", "MLB", "3項目除外（下限なし）"), ("MMG", "MMX", "下限（自社施工分）の効果"), ("MMA", "MMX", "下限（更新全額）の効果"), ("MMG", "MMV", "非現金受取の除外（主候補の中で）")):
    if have(a + "Q") and have(b + "Q"): diff("identification_SQ", f"SQ {lab}", a + "Q", b + "Q")
pd.DataFrame(rows).to_csv("Data/Control_Comparison_M24m.csv", index=False, float_format="%.8g")
# decompositions (identities): nominal GDP by expenditure, operating cash by source, capital by formation and depreciation
parts = [("owner_service", 1), ("market_consumption_nominal", 1), ("npish_consumption_nominal", 1), ("HH_housing_inv", 1), ("I_firm", 1), ("I_gg", 1), ("I_npish", 1), ("government_consumption", 1), ("X", 1), ("M", -1), ("undelivered_adjustment", -1)]
F = T["Firm_Funds"]; I = T["Investment_Capital"]
dec = []; worst = dict(gdp=0.0, cash=0.0, capital=0.0)
for x in pd.DataFrame(rows).query("group != 'policy_gap' and metric == 'gdp_nominal'").itertuples():
    a, b = x.case_a, x.case_b
    def add(kind, component, value, total=False): dec.append(dict(comparison=x.comparison, case_a=a, case_b=b, decomposition=kind, component="TOTAL_" + component if total else component, contribution=value))
    t = 0.0
    for n, sign in parts:
        val = sign * (agg(a, n) - agg(b, n)); t += val; add("nominal_gdp_2027_2055", n, val)
    add("nominal_gdp_2027_2055", "gdp_nominal", x.difference, True); worst["gdp"] = max(worst["gdp"], abs(t - x.difference))
    used = lambda c: (F.loc[c].internal_funds + F.loc[c].cash_flow_adjustment).sum()
    ex = lambda c: F.loc[c].operating_cash_used_for_investment.sum()
    for n, va in (("internal_funds", F.loc[a].internal_funds.sum() - F.loc[b].internal_funds.sum()), ("cash_flow_adjustment", F.loc[a].cash_flow_adjustment.sum() - F.loc[b].cash_flow_adjustment.sum())): add("operating_cash_2027_2055", n, va)
    other = (ex(a) - used(a)) - (ex(b) - used(b)); add("operating_cash_2027_2055", "excluded_by_switches", other)
    add("operating_cash_2027_2055", "operating_cash_used_for_investment", ex(a) - ex(b), True)
    fo = I.loc[a].total_formation_real.sum() - I.loc[b].total_formation_real.sum(); de = -(I.loc[a].depreciation_real.sum() - I.loc[b].depreciation_real.sum())
    add("capital_stock_2055", "gross_formation", fo); add("capital_stock_2055", "depreciation", de)
    ds = I.loc[a].capital_close.loc[2055] - I.loc[b].capital_close.loc[2055]; add("capital_stock_2055", "capital_close", ds, True); worst["capital"] = max(worst["capital"], abs(fo + de - ds))
pd.DataFrame(dec).to_csv("Data/Decomposition_M24m.csv", index=False, float_format="%.6f")
print("decomposition max identity gap", worst, "comparisons", len(set((r["group"], r["comparison"]) for r in rows)))
