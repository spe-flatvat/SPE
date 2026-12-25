"""Control comparisons and decomposition of import settlement / internal connection / measurement / behaviour / recovery.
effects.py RUNS  (from the delivery root, after annual.py and checks.py)."""
import sys
import pandas as pd
R = sys.argv[1]
A = pd.read_csv("Data/Annual_Comparison_M24i.csv").set_index(["case", "year"])
V = pd.read_csv("Data/Price_Volume_GDP_Annual_M24i.csv").set_index(["case", "year"])
T = pd.read_csv("Data/Import_Tax_Credit_Unpaid_M24i.csv").set_index(["case", "year"])
E = pd.read_csv("Data/External_Fund_Flow_M24i.csv").set_index(["case", "year"])
N = pd.read_csv("Data/N3_Review_Trace_M24i.csv")
def rd(c, f): return pd.read_csv(f"{R}/X_{c}/{f}.csv")
_S = {}
def s(c):
    if c in _S: return _S[c]
    v = V.loc[c]; y = v.index; q = A.loc[c].loc[y]; t = T.loc[c].loc[y]; e = E.loc[c].loc[y]
    g = rd(c, "Tax_Settlement_Annual"); tt = g[g.kind == "TAX"].groupby("year")[["accrued", "current_cash", "prior_recovery", "closing"]].sum().reindex(y).fillna(0.0)
    ca = rd(c, "Cash_Annual"); ca = ca[pd.to_numeric(ca.year, errors="coerce").notna()].set_index("year").loc[y]
    pt = rd(c, "Policy_Tax").set_index("year").loc[y]
    d = v[["gdp_nominal", "real_gdp_current", "real_gdp_constant_price", "market_consumption_nominal", "market_volume_constant_price", "market_price_index", "deflator", "gdp_deflator_constant_price", "unmet_nominal", "disposable_income", "hh_saving"]].copy()
    for m in ("household_import_payment", "tax_wedge_in_foreign_payment", "import_tax_accrued", "import_tax_paid", "import_tax_unpaid", "domestic_tax_accrued", "consumption_tax_total"): d[m] = t[m]
    for m in ("imports_M", "exports_X", "net_exports", "import_unpaid", "row_claims_on_domestic", "nfc_deposit", "gov_deposit", "row_deposit"): d[m] = e[m]
    d["standard_rate"] = pt.rate_standard
    d["tax_accrued"] = tt.accrued; d["tax_current_cash"] = tt.current_cash; d["tax_prior_recovery"] = tt.prior_recovery; d["tax_receivable_close"] = tt.closing
    d["all_claims_repaid"] = ca.repaid; d["nfc_cash_in"] = ca.cash_in_NFC; d["nfc_new_unpaid"] = ca.unpaid_NFC.fillna(0.0) if "unpaid_NFC" in ca else 0.0
    for m in ("gov_unfunded_central_local", "gov_payable_close", "gov_debt_gg", "hh_cash_resource", "nfc_capex"): d[m] = q[m]
    _S[c] = d; return d
STOCK = ["tax_receivable_close", "gov_payable_close", "gov_debt_gg", "nfc_deposit", "gov_deposit", "row_deposit", "row_claims_on_domestic"]; LEVEL = ["market_price_index", "deflator", "gdp_deflator_constant_price", "standard_rate"]
def summ(d): return {m: (d[m].loc[2055] if m in STOCK + LEVEL else d[m].sum()) for m in d.columns}
rows, ann = [], []
def put(group, name, d):
    for m, v in summ(d).items(): rows.append([group, name, m, "level_2055" if m in STOCK + LEVEL else "sum_2027_2055", v])
    ann.append(d.reset_index().assign(group=group, comparison=name))
EN = {0.0: "数量固定", 0.5: "中間0.5", 1.0: "名目固定"}
VAR = {("現行", 0.0): "G24S", ("現行", 0.5): "H24P", ("現行", 1.0): "G24B", ("輸入分離", 0.0): "I24I", ("輸入分離", 0.5): "I24J", ("輸入分離", 1.0): "I24K",
       ("内部接続のみ", 0.0): "I24B", ("分離＋接続", 0.0): "I24C", ("分離＋接続", 0.5): "I24D", ("分離＋接続", 1.0): "I24E",
       ("比例回収", 0.0): "H24A", ("分離＋比例", 0.0): "I24A", ("分離＋接続＋比例", 0.0): "I24AB",
       ("現行・共通分離", 0.0): "H24GH", ("分離・共通分離", 0.0): "I24H", ("分離＋接続・共通分離", 0.0): "I24HB"}
for (lab, e), pre in VAR.items():
    for k, p in (("F", "F"), ("N", "N3")): put("policy_gap", f"{p}-SQ {lab}｜{EN[e]}", s(pre + k) - s(pre + "Q"))
for k, p in (("Q", "SQ"), ("F", "F"), ("N", "N3")):
    for e, i, c_, b in ((0.0, "I24I", "I24C", "G24S"), (0.5, "I24J", "I24D", "H24P"), (1.0, "I24K", "I24E", "G24B")):
        put("import", f"{p} 輸入分離の効果｜{EN[e]}", s(i + k) - s(b + k)); put("feedback", f"{p} 内部接続の追加（分離後）｜{EN[e]}", s(c_ + k) - s(i + k))
    put("feedback", f"{p} 内部接続のみ｜数量固定", s("I24B" + k) - s("G24S" + k))
    put("interaction", f"{p} 輸入分離×内部接続｜数量固定", s("I24C" + k) - s("I24I" + k) - s("I24B" + k) + s("G24S" + k))
    for e, i in ((0.5, "I24J"), (1.0, "I24K")): put("behaviour", f"{p} {EN[e]} - 数量固定（分離後）", s(i + k) - s("I24I" + k))
    put("recovery", f"{p} 比例回収（現行）", s("H24A" + k) - s("G24S" + k)); put("recovery", f"{p} 比例回収（分離後）", s("I24A" + k) - s("I24I" + k))
    put("interaction", f"{p} 輸入分離×比例回収", s("I24A" + k) - s("I24I" + k) - s("H24A" + k) + s("G24S" + k))
put("feedback_split", "N3 所得判定のみ（現行）", s("I24BN3") - s("G24SN")); put("feedback_split", "N3 企業需要のみ（現行）", s("I24BNF") - s("G24SN"))
put("feedback_split", "N3 所得判定のみ（分離後）", s("I24CN3") - s("I24IN")); put("feedback_split", "N3 企業需要のみ（分離後）", s("I24CNF") - s("I24IN"))
put("other", "F −0.5% 分離＋接続", s("I24MF") - s("I24N0F")); put("other", "SQ −0.5% 分離＋接続", s("I24MQ") - s("I24N0Q")); put("other", "F 広基化＋還元の輸入分離", s("I24RB") - s("H24GRB"))
C = pd.DataFrame(rows, columns="group,comparison,metric,cumulative_type,value".split(","))
C.to_csv("Data/Control_Comparison_M24i.csv", index=False, float_format="%.8g")
pd.concat(ann).to_csv("Data/Control_Comparison_Annual_M24i.csv", index=False, float_format="%.8g")

# ---- real GDP gaps: ordered chain current -> constant-price measure -> import separation -> internal connection (order dependent)
def tot(c, m="real_gdp_constant_price"): return s(c)[m].sum()
dec = []
def gap(name, f):
    for e, b, i, c_ in ((0.0, "G24S", "I24I", "I24C"), (0.5, "H24P", "I24J", "I24D"), (1.0, "G24B", "I24K", "I24E")):
        start = f(b, "real_gdp_current"); mea = f(b, "real_gdp_constant_price") - start; imp = f(i, "real_gdp_constant_price") - f(b, "real_gdp_constant_price")
        con = f(c_, "real_gdp_constant_price") - f(i, "real_gdp_constant_price"); end = f(c_, "real_gdp_constant_price")
        dec.append([name, EN[e], start, mea, imp, con, end, end - start - mea - imp - con, f(i, "real_gdp_current"), f(b, "gdp_nominal"), f(i, "gdp_nominal"), f(c_, "gdp_nominal")])
gap("F-SQ", lambda p, m: tot(p + "F", m) - tot(p + "Q", m)); gap("N3-SQ", lambda p, m: tot(p + "N", m) - tot(p + "Q", m))
D = pd.DataFrame(dec, columns="gap,behaviour,current_current_measure,measurement_effect,import_separation_effect,internal_connection_effect,end,residual,separated_current_measure,nominal_current,nominal_separated,nominal_separated_connected".split(","))
D.to_csv("Data/Decomposition_M24i.csv", index=False, float_format="%.6f")
print(D.round(1).to_string(index=False))
# N3 review outcomes by variant
n = N[N.year >= 2030]
o = n.groupby("case").apply(lambda x: pd.Series(dict(rate_2040=float(x[x.year == 2040].executed_rate.iloc[0]), rate_2055=float(x[x.year == 2055].executed_rate.iloc[0]),
    steps=int((x.decision == "ONE_STEP_EXECUTED").sum()), slow=int((x.decision == "SLOW_ONE_PP").sum()), deferred=int((x.decision == "DEFER_CRISIS_OR_SEVERE_OR_NO_HISTORY").sum()),
    path=" ".join(f"{int(r.year)}:{r.executed_rate*100:.0f}" for r in x.itertuples() if abs(r.executed_rate - r.rate_before) > 1e-12))), include_groups=False)
o.to_csv("Data/N3_Judgement_Outcomes_M24i.csv"); print(o.to_string())
