"""Control comparisons and the measurement / behaviour / recovery decomposition.  effects.py RUNS  (from the delivery root, after annual.py and checks.py)."""
import csv, sys
import pandas as pd
R = sys.argv[1]
A = pd.read_csv("Data/Annual_Comparison_M24h.csv").set_index(["case", "year"])
V = pd.read_csv("Data/Price_Volume_GDP_Annual_M24h.csv").set_index(["case", "year"])
def rd(c, f): return pd.read_csv(f"{R}/X_{c}/{f}.csv")
TAXES = ["consumption_tax", "corporate_tax", "other_production_tax", "income_tax"]
_S = {}
def s(c):
    if c in _S: return _S[c]
    v = V.loc[c]; y = v.index; q = A.loc[c].loc[y]
    g = rd(c, "Tax_Settlement_Annual"); t = g[g.kind == "TAX"].groupby("year")[["accrued", "current_cash", "prior_recovery", "closing"]].sum().reindex(y).fillna(0.0)
    ca = rd(c, "Cash_Annual"); ca = ca[pd.to_numeric(ca.year, errors="coerce").notna()].set_index("year").loc[y]
    ct = rd(c, "Tax_Audit_Annual").set_index("year").loc[y]
    d = v[["gdp_nominal", "real_gdp_current", "real_gdp_constant_price", "market_consumption_nominal", "market_volume_current", "market_volume_constant_price", "market_price_index", "deflator",
           "gdp_deflator_constant_price", "desired_nominal", "money_target_unspent", "unmet_nominal", "disposable_income", "hh_saving"]].copy()
    d["tax_accrued"] = t.accrued; d["tax_current_cash"] = t.current_cash; d["tax_prior_recovery"] = t.prior_recovery; d["tax_receivable_close"] = t.closing
    d["consumption_tax_accrued"] = ct.accrued; d["consumption_tax_cash"] = ct.cash
    d["all_claims_repaid"] = ca.repaid; d["nfc_cash_in"] = ca.cash_in_NFC; d["nfc_new_unpaid"] = ca.unpaid_NFC.fillna(0.0) if "unpaid_NFC" in ca else 0.0; d["nfc_deposit"] = ca.dep_NFC; d["gov_deposit"] = ca.dep_GOV
    for m in ("gov_unfunded_central_local", "gov_payable_close", "gov_debt_gg", "hh_cash_resource", "hh_consumption"): d[m] = q[m]
    _S[c] = d; return d
STOCK = ["tax_receivable_close", "gov_payable_close", "gov_debt_gg", "nfc_deposit", "gov_deposit"]; LEVEL = ["market_price_index", "deflator", "gdp_deflator_constant_price"]
def summ(d): return {m: (d[m].loc[2055] if m in STOCK + LEVEL else d[m].sum()) for m in d.columns}
rows, ann = [], []
def put(group, name, d):
    for m, v in summ(d).items(): rows.append([group, name, m, "level_2055" if m in STOCK + LEVEL else "sum_2027_2055", v])
    ann.append(d.reset_index().assign(group=group, comparison=name))
BASE = {0.0: ("G24S", "H24GH", "H24GT"), 1.0: ("G24B", "G24H", "G24T"), 0.5: ("H24P", "H24E", "H24K")}
EN = {0.0: "数量固定", 0.5: "中間0.5", 1.0: "名目固定"}
for e, (b, h, t) in BASE.items():
    for k, p in (("F", "F"), ("N", "N3")):
        for lab, pre in (("分離前", b), ("分離HOLD", h), ("分離TRUE", t)): put("policy_gap", f"{p}-SQ {lab}｜{EN[e]}", s(pre + k) - s(pre + "Q"))
    for k, p in (("Q", "SQ"), ("F", "F"), ("N", "N3")):
        put("separation", f"{p} HOLD｜{EN[e]}", s(h + k) - s(b + k)); put("separation", f"{p} TRUE｜{EN[e]}", s(t + k) - s(b + k))
for k, p in (("Q", "SQ"), ("F", "F"), ("N", "N3")):
    for e in (0.5, 1.0): put("behaviour", f"{p} {EN[e]} - 数量固定", s(BASE[e][0] + k) - s("G24S" + k))
    put("recovery", f"{p} 比例回収｜数量固定", s("H24A" + k) - s("G24S" + k)); put("recovery", f"{p} 名称順反転｜数量固定", s("H24V" + k) - s("G24S" + k))
    put("recovery", f"{p} 比例回収｜中間0.5", s("H24J" + k) - s("H24P" + k)); put("recovery", f"{p} 比例回収｜名目固定", s("H24L" + k) - s("G24B" + k))
put("broadening", "F 広基化｜中間0.5", s("H24HC") - s("H24EF")); put("m05", "F −0.5% 分離｜中間0.5", s("H24MH") - s("H24MB"))
pd.DataFrame(rows, columns="group,comparison,metric,cumulative_type,value".split(",")).to_csv("Data/Control_Comparison_M24h.csv", index=False, float_format="%.8g")
pd.concat(ann).to_csv("Data/Control_Comparison_Annual_M24h.csv", index=False, float_format="%.8g")

# ---- decomposition of the real-GDP gaps: measurement x behaviour (accounting identity over separately executed model paths)
def total(c, m): return s(c)[m].sum()
GAPS = {"F-SQ 分離前": lambda e: (BASE[e][0] + "F", BASE[e][0] + "Q"), "N3-SQ 分離前": lambda e: (BASE[e][0] + "N", BASE[e][0] + "Q"), "F 分離(HOLD)": lambda e: (BASE[e][1] + "F", BASE[e][0] + "F"),
        "N3 分離(HOLD)": lambda e: (BASE[e][1] + "N", BASE[e][0] + "N")}
dec = []
for name, pick in GAPS.items():
    def g(m, e): a, b = pick(e); return total(a, m) - total(b, m)
    start = g("real_gdp_current", 0.0)
    for e in (0.5, 1.0):
        beh = g("real_gdp_current", e) - start; mea = g("real_gdp_constant_price", 0.0) - start; end = g("real_gdp_constant_price", e); inter = end - start - beh - mea
        dec.append([name, EN[e], start, mea, beh, inter, end, end - start - mea - beh - inter, g("real_gdp_current", e), g("gdp_nominal", 0.0), g("gdp_nominal", e)])
D = pd.DataFrame(dec, columns="gap,behaviour,current_measure_quantity_fixed,measurement_effect,behaviour_effect,interaction,constant_price_under_behaviour,residual,current_measure_under_behaviour,nominal_quantity_fixed,nominal_under_behaviour".split(","))
D.to_csv("Data/Decomposition_Measurement_Behaviour_M24h.csv", index=False, float_format="%.6f")
print(D.round(1).to_string(index=False))
