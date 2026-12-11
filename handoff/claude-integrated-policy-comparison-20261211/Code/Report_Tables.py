"""Markdown tables used in the reports, generated from the independent aggregates (so no number is retyped).
Usage: python3 -I Report_Tables.py RESULTS_DIR > Results/Report_Tables.md ; sections are '## name'."""
import sys
from pathlib import Path
import numpy as np
import pandas as pd

R = Path(sys.argv[1])
M = pd.read_csv(R / "Metrics_Annual.csv")
SS = pd.read_csv(R / "Series_Status.csv")
FS = pd.read_csv(R / "Fiscal_Summary.csv")
ST = pd.read_csv(R / "Sensitivity_Table.csv")
Q = pd.read_csv(R / "Household_Quintile_Representative_Years.csv")
HT = pd.read_csv(R / "Household_Totals_Annual.csv")
PATHS = [("C", "NEGATIVE_M05"), ("C", "BASE_1PCT"), ("A", "NEGATIVE_M05")]
PN = {("C", "NEGATIVE_M05"): "C NEGATIVE_M05", ("C", "BASE_1PCT"): "C BASE_1PCT", ("A", "NEGATIVE_M05"): "A NEGATIVE_M05"}
def md(df, floatfmt="{:,.1f}"):
    cols = list(df.columns)
    out = ["| " + " | ".join(map(str, cols)) + " |", "|" + "|".join("---:" if i >= 1 and pd.api.types.is_numeric_dtype(df[c]) else "---" for i, c in enumerate(cols)) + "|"]
    for _, r in df.iterrows():
        out.append("| " + " | ".join((floatfmt.format(v) if isinstance(v, (float, np.floating)) and not pd.isna(v) else ("N/A" if (isinstance(v, float) and pd.isna(v)) or v is None else str(v))) for v in r.values) + " |")
    return "\n".join(out)
def sec(name, body):
    print(f"## {name}\n{body}\n")
bgM = M[M.risk_case == "BACKGROUND"]
# growth
rows = []
for c, p in PATHS:
    for y in (2026, 2035, 2045, 2055):
        d = bgM[(bgM.condition == c) & (bgM.path == p) & (bgM.year == y)].set_index("policy")
        rows.append({"経路": PN[(c, p)], "年": y, "SQ実質GDP": d.real_gdp_trn["SQ"], "F": d.real_gdp_trn["F"], "N3": d.real_gdp_trn["N3"], "F−SQ": d.real_gdp_trn["F"] - d.real_gdp_trn["SQ"], "N3−SQ": d.real_gdp_trn["N3"] - d.real_gdp_trn["SQ"],
                     "F−SQ(%)": (d.real_gdp_trn["F"] / d.real_gdp_trn["SQ"] - 1) * 100, "N3−SQ(%)": (d.real_gdp_trn["N3"] / d.real_gdp_trn["SQ"] - 1) * 100})
sec("T_growth_levels", md(pd.DataFrame(rows), "{:,.2f}"))
rows = []
for c, p in PATHS:
    r = {"経路": PN[(c, p)]}
    for pol in ("SQ", "F", "N3"):
        d = bgM[(bgM.condition == c) & (bgM.path == p) & (bgM.policy == pol)].sort_values("year")
        r[f"{pol} 実質CAGR%"] = ((d.real_gdp_trn.iloc[-1] / d.real_gdp_trn.iloc[0]) ** (1 / 29) - 1) * 100
        r[f"{pol} 名目CAGR%"] = ((d.nominal_gdp_trn.iloc[-1] / d.nominal_gdp_trn.iloc[0]) ** (1 / 29) - 1) * 100
    rows.append(r)
sec("T_growth_cagr", md(pd.DataFrame(rows), "{:,.2f}"))
rows = []
for c, p in PATHS:
    for pol in ("SQ", "F", "N3"):
        d = bgM[(bgM.condition == c) & (bgM.path == p) & (bgM.policy == pol) & (bgM.year == 2055)].iloc[0]
        cum = bgM[(bgM.condition == c) & (bgM.path == p) & (bgM.policy == pol)].real_gdp_trn_vs_sq.sum()
        rows.append({"経路": PN[(c, p)], "政策": pol, "名目GDP": d.nominal_gdp_trn, "消費(実質)": d.consumption_real_trn, "総投資(実質,比較用)": d.investment_real_trn, "消費/GDP": d.consumption_share_real, "投資/GDP": d.investment_share_real,
                     "実質賃金proxy(万円)": d.real_wage_proxy_man, "累計実質GDP差(対SQ,2026–55)": cum})
t = pd.DataFrame(rows); t["消費/GDP"] *= 100; t["投資/GDP"] *= 100
sec("T_growth_2055_components", md(t, "{:,.2f}"))
# household
rows = []
for c, p in PATHS:
    for pol in ("SQ", "F", "N3"):
        for y in (2035, 2055):
            d = HT[(HT.condition == c) & (HT.path == p) & (HT.risk_case == "BACKGROUND") & (HT.policy == pol) & (HT.year == y)].iloc[0]
            rows.append({"経路": PN[(c, p)], "政策": pol, "年": y, "世帯数(万)": d.households / 1e4, "世帯資源(名目兆円)": d.household_resource_nominal_trn, "セル所得合計(名目兆円)": d.income_total_trn,
                         "セル現金増減(兆円)": d.net_cash_change_trn, "未配分現金(兆円)": d.c43_cash_unallocated, "加重MPC": d.mpc_weighted})
sec("T_household_totals", md(pd.DataFrame(rows), "{:,.2f}"))
q = Q[(Q.condition == "C") & (Q.path == "NEGATIVE_M05") & (Q.risk_case == "BACKGROUND") & (Q.year == 2055)]
rows = []
for k in range(1, 6):
    r = {"五分位": k}
    for pol in ("SQ", "F", "N3"):
        d = q[(q.policy == pol) & (q.quintile == k)].iloc[0]
        r[f"{pol} 実質所得(万円/世帯)"] = d.income_real_per_household_man; r[f"{pol} 現金増減(万円/世帯)"] = d.net_cash_change_per_household_man
        r[f"{pol} 現金増減/名目所得(%)"] = d.net_cash_change_per_household_man / d.income_per_household_man * 100
    rows.append(r)
sec("T_household_quintiles_2055_CNEG", md(pd.DataFrame(rows), "{:,.2f}"))
# investment / supply
rows = []
for c, p in PATHS:
    for pol in ("SQ", "F", "N3"):
        d = SS[(SS.condition == c) & (SS.path == p) & (SS.risk_case == "BACKGROUND") & (SS.policy == pol)].iloc[0]
        m = bgM[(bgM.condition == c) & (bgM.path == p) & (bgM.policy == pol) & (bgM.year == 2055)].iloc[0]
        rows.append({"経路": PN[(c, p)], "政策": pol, "総投資2055(実質)": m.investment_real_trn, "政策資本ストック2055(実質)": m.capital_policy_stock_real_trn, "供給拘束年数": d.supply_binding_years, "累積未充足需要(実質)": d.unmet_demand_cum, "2055供給余力(実質)": m.supply_headroom_real_trn})
sec("T_invest_supply", md(pd.DataFrame(rows), "{:,.2f}"))
rows = []
for sc in ("VAT_OFF", "VAT10", "candidate", "VAT50"):
    for c, p in (("C", "NEGATIVE_M05"),):
        for rk in ("BACKGROUND", "COMPOUND"):
            d = ST[(ST.scenario == sc) & (ST.risk_case == rk) & (ST.policy == "F")].iloc[0]
            ref = ST[(ST.scenario == "VAT_OFF") & (ST.risk_case == rk) & (ST.policy == "F")].iloc[0]
            rows.append({"VAT残余の投資連結": {"VAT_OFF": "0%", "VAT10": "10%", "candidate": "25%(候補)", "VAT50": "50%"}[sc], "危機": rk, "F実質GDP2055": d.real_gdp_2055, "対VAT_OFF": d.real_gdp_2055 - ref.real_gdp_2055, "投資2055(増分,実質)": d.investment_real_2055 if False else d.investment_real_2055,
                         "政策資本ストック2055": d.capital_policy_stock_2055, "税収2055": d.tax_revenue_2055})
sec("T_vat", md(pd.DataFrame(rows), "{:,.3f}"))
# fiscal
rows = []
for c, p in PATHS:
    for pol in ("SQ", "F", "N3"):
        m = bgM[(bgM.condition == c) & (bgM.path == p) & (bgM.policy == pol)].sort_values("year")
        f = FS[(FS.condition == c) & (FS.path == p) & (FS.risk_case == "BACKGROUND") & (FS.policy == pol) & (FS.scope == "CENTRAL")].iloc[0]
        g = FS[(FS.condition == c) & (FS.path == p) & (FS.risk_case == "BACKGROUND") & (FS.policy == pol) & (FS.scope == "GENERAL_GOVERNMENT")].iloc[0]
        l = m.iloc[-1]
        rows.append({"経路": PN[(c, p)], "政策": pol, "税収/GDP 2055(%)": l.tax_to_gdp_pct, "PB/GDP 2055(%)": l.pb_to_gdp_pct, "中央債務/GDP 2055(%)": f.debt_to_gdp_2055_pct, "中央純債務2055(兆円)": f.net_debt_2055, "利払/GDP 2055(%)": f.interest_to_gdp_2055_pct,
                     "未充当年数": f.uncovered_years, "未充当累計(兆円)": f.uncovered_cum, "未充当/GDP最大(%)": f.peak_uncovered_to_gdp_pct, "黒字累計(未処分,兆円)": f.surplus_cum_unallocated, "GG債務2055(兆円)": g.debt_close_2055})
sec("T_fiscal_background", md(pd.DataFrame(rows), "{:,.2f}"))
# crisis
rows = []
for c, p in PATHS:
    for rk in ("TAIWAN", "NANKAI", "COMPOUND"):
        for pol in ("SQ", "F", "N3"):
            d = SS[(SS.condition == c) & (SS.path == p) & (SS.risk_case == rk) & (SS.policy == pol)].iloc[0]
            rows.append({"経路": PN[(c, p)], "危機": rk, "政策": pol, "状態": "収束" if d.series_class == "CONVERGED" else "未収束(参考)", "累積損失(兆円・実質)": d.cumulative_real_gdp_loss_vs_bg, "累積損失/BG累積GDP(%)": d.cumulative_loss_pct_of_bg_cum_gdp,
                         "最大年次損失(%)": d.peak_annual_loss_pct_of_bg, "復旧年": d.recovery_year_independent if not pd.isna(d.recovery_year_independent) else "N/A", "2055残高(実質)": d.backlog_2055, "資金拘束年": d.funding_binding_years, "物理拘束年": d.physical_binding_years})
t = pd.DataFrame(rows); t["復旧年"] = t["復旧年"].map(lambda v: "N/A" if v == "N/A" else str(int(float(v))))
sec("T_crisis", md(t, "{:,.2f}"))
# sensitivity (C NEG COMPOUND)
order = ["candidate", "OFF_FIXED", "GDP_LINK", "REF_FY19", "REF_FY21", "REF_FY20", "CAPOFF", "MULT17", "R1", "LAG", "RATE1", "RATE2", "REDEEM", "ASSETS", "SPLIT", "VAT_OFF", "VAT10", "VAT50", "SUPPLY"]
rows = []
for sc in order:
    for pol in ("SQ", "F", "N3"):
        d = ST[(ST.scenario == sc) & (ST.risk_case == "COMPOUND") & (ST.policy == pol)].iloc[0]
        rows.append({"シナリオ": sc, "政策": pol, "状態": "収束" if d.converged_series else "未収束(参考)", "2055実質GDP": d.real_gdp_2055, "累積損失": d.cumulative_loss_vs_own_background, "2055残高": d.backlog_2055, "資金拘束年": d.funding_binding_years,
                     "累計修復(実質)": d.cumulative_repairs_real, "中央債務2055": d.central_debt_2055, "未充当累計": d.uncovered_need_cum, "名目超過年": d.nominal_over_room_years})
sec("T_sensitivity_CNEG_compound", md(pd.DataFrame(rows), "{:,.2f}"))
rows = []
for sc in order:
    for pol in ("SQ", "F", "N3"):
        d = ST[(ST.scenario == sc) & (ST.risk_case == "BACKGROUND") & (ST.policy == pol)].iloc[0]
        rows.append({"シナリオ": sc, "政策": pol, "2055実質GDP": d.real_gdp_2055, "中央債務2055": d.central_debt_2055, "未充当累計": d.uncovered_need_cum, "税収2055": d.tax_revenue_2055, "PB2055": d.pb_2055, "状態": "収束" if d.converged_series else "未収束(参考)"})
sec("T_sensitivity_CNEG_background", md(pd.DataFrame(rows), "{:,.2f}"))
# M20
P = pd.read_csv(R / "M20_Comparison_PolicyDifferences.csv")
x = P[(P.year == 2055) & (P.metric.isin(["real_gdp_trn", "pb"]))]
rows = []
for _, r in x.iterrows():
    rows.append({"出所": "M20正式固定" if r.source == "M20_formal" else "統合候補BACKGROUND", "条件/経路": r.key, "指標": "実質GDP" if r.metric == "real_gdp_trn" else "PB", "SQ": r.SQ, "F−SQ": r.F_minus_SQ, "N3−SQ": r.N3_minus_SQ,
                 "F−SQ(%)": r.F_minus_SQ_pct_of_SQ, "N3−SQ(%)": r.N3_minus_SQ_pct_of_SQ, "値の大きい順": r.order_by_value})
sec("T_m20_policy_diff_2055", md(pd.DataFrame(rows), "{:,.2f}"))
# nonconvergence
NC = pd.read_csv(R / "Nonconvergence_Rerun_Comparison.csv") if (R / "Nonconvergence_Rerun_Comparison.csv").exists() else None
if NC is not None:
    sec("T_nonconv_rerun", md(NC, "{:,.3e}"))
# headline
rows = []
for c, p in PATHS:
    for pol in ("SQ", "F", "N3"):
        m = bgM[(bgM.condition == c) & (bgM.path == p) & (bgM.policy == pol) & (bgM.year == 2055)].iloc[0]
        f = FS[(FS.condition == c) & (FS.path == p) & (FS.risk_case == "BACKGROUND") & (FS.policy == pol) & (FS.scope == "CENTRAL")].iloc[0]
        s_ = SS[(SS.condition == c) & (SS.path == p) & (SS.risk_case == "BACKGROUND") & (SS.policy == pol)].iloc[0]
        cp = SS[(SS.condition == c) & (SS.path == p) & (SS.risk_case == "COMPOUND") & (SS.policy == pol)].iloc[0]
        rows.append({"経路": PN[(c, p)], "政策": pol, "実質GDP2055": m.real_gdp_trn, "税収/GDP(%)": m.tax_to_gdp_pct, "PB/GDP(%)": m.pb_to_gdp_pct, "中央債務/GDP(%)": f.debt_to_gdp_2055_pct, "未充当累計": f.uncovered_cum,
                     "累積未充足需要": s_.unmet_demand_cum, "複合危機 累積損失/BG(%)": cp.cumulative_loss_pct_of_bg_cum_gdp, "複合 状態": "収束" if cp.series_class == "CONVERGED" else "未収束(参考)"})
sec("T_headline", md(pd.DataFrame(rows), "{:,.2f}"))
