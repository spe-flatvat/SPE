"""Independent aggregation of the integrated runner outputs (fixed commit 9b687e8c, Stage_B/Results).
Usage: python3 -I Aggregate.py STAGE_B_RESULTS_DIR OUT_RESULTS_DIR
Everything is recomputed from the fixed Annual/C5/Fiscal/Cells/Cash_Sources CSVs; no model is re-run. Writes only to OUT_RESULTS_DIR."""
import sys
from pathlib import Path
import numpy as np
import pandas as pd

SRC, OUT = Path(sys.argv[1]), Path(sys.argv[2])
OUT.mkdir(parents=True, exist_ok=True)
K = ["scenario", "condition", "path", "risk_case", "policy", "year"]
S5 = ["scenario", "condition", "path", "risk_case", "policy"]
REP = [2026, 2030, 2035, 2040, 2045, 2050, 2055]
SHOCK = {"TAIWAN": 2027, "NANKAI": 2031, "COMPOUND": 2031, "BACKGROUND": None}
A = pd.read_csv(SRC / "Annual_candidate.csv")
C5 = pd.read_csv(SRC / "C5_candidate.csv")
F = pd.read_csv(SRC / "Fiscal_candidate.csv")
S = pd.read_csv(SRC / "Cash_Sources_candidate.csv")
A = A.sort_values(K).reset_index(drop=True)

# ---------- derived annual metrics (independent recomputation, not the runner's *_vs_* columns) ----------
cols = ["real_gdp_trn", "nominal_gdp_trn", "consumption_real_trn", "investment_real_trn", "tax_revenue_trn", "pb", "balance",
        "central_debt", "central_assets", "central_net_debt", "central_interest_paid", "central_need", "central_net_issuance",
        "central_uncovered_need", "gg_pb", "gg_conditional_debt", "gg_conditional_assets", "backlog_real_trn", "repairs_real_trn",
        "public_reconstruction_nominal_trn", "public_reconstruction_real_trn", "private_reconstruction_real_trn", "resource_room_nominal_trn",
        "funding_binding", "physical_binding", "funding_limit_work", "physical_limit", "work_units", "need_work",
        "unmet_demand_real_trn", "supply_headroom_real_trn", "supply_potential_real_trn", "capital_policy_stock_real_trn",
        "household_resource_nominal_trn", "nominal_wage_proxy_man", "real_wage_proxy_man", "implicit_gdp_deflator",
        "income_tax", "consumption_tax", "corporate_tax", "other_tax", "policy_tax", "c43_cash_unallocated", "c43_cash_weighted",
        "vat_added_target_nominal_trn", "vat_added_target_real_trn", "resolution_converged", "resolution_iterations",
        "final_iteration_numerical_allowance_real_trn", "funding_over_nominal_trn", "capital_close_real_trn", "mode"]
M = A[K + [c for c in cols if c in A.columns]].copy()
# F's investment column is the F policy increment over SQ (== C5 demand_I exactly); SQ and N3 columns are totals. Derive a comparable total.
_sqinv = M[M.policy == "SQ"].set_index(["scenario", "condition", "path", "risk_case", "year"]).investment_real_trn
M["investment_column_definition"] = np.where(M.policy == "F", "F_INCREMENT_OVER_SQ", "TOTAL")
M["investment_real_trn_raw"] = M.investment_real_trn
M["investment_real_trn"] = np.where(M.policy == "F", M.investment_real_trn_raw + _sqinv.reindex(pd.MultiIndex.from_frame(M[["scenario", "condition", "path", "risk_case", "year"]])).to_numpy(), M.investment_real_trn_raw)
g = M.groupby(S5, sort=False)
M["real_gdp_growth_pct"] = g.real_gdp_trn.pct_change() * 100
M["nominal_gdp_growth_pct"] = g.nominal_gdp_trn.pct_change() * 100
bg = M[M.risk_case == "BACKGROUND"].set_index(["scenario", "condition", "path", "policy", "year"])
sq = M[M.policy == "SQ"].set_index(["scenario", "condition", "path", "risk_case", "year"])
def lookup(frame, keys, col):
    return pd.Series(frame[col].reindex(pd.MultiIndex.from_frame(keys)).to_numpy(), index=keys.index)
for col in ("real_gdp_trn", "nominal_gdp_trn", "tax_revenue_trn", "pb", "consumption_real_trn", "investment_real_trn", "central_debt"):
    M[col + "_bg"] = lookup(bg, M[["scenario", "condition", "path", "policy", "year"]], col)
    M[col + "_loss_vs_bg"] = M[col + "_bg"] - M[col]           # positive = lower than same-policy BACKGROUND
    M[col + "_vs_sq"] = M[col] - lookup(sq, M[["scenario", "condition", "path", "risk_case", "year"]], col)
M["real_gdp_cumloss_vs_bg"] = M.groupby(S5, sort=False).real_gdp_trn_loss_vs_bg.cumsum()
M["unmet_cum"] = M.groupby(S5, sort=False).unmet_demand_real_trn.cumsum()
M["uncovered_cum"] = M.groupby(S5, sort=False).central_uncovered_need.cumsum()
M["consumption_share_real"] = M.consumption_real_trn / M.real_gdp_trn
M["investment_share_real"] = M.investment_real_trn / M.real_gdp_trn
M["tax_to_gdp_pct"] = M.tax_revenue_trn / M.nominal_gdp_trn * 100
M["pb_to_gdp_pct"] = M.pb / M.nominal_gdp_trn * 100
M["debt_to_gdp_pct"] = M.central_debt / M.nominal_gdp_trn * 100
M["uncovered_to_gdp_pct"] = M.central_uncovered_need / M.nominal_gdp_trn * 100
M.to_csv(OUT / "Metrics_Annual.csv", index=False, float_format="%.10g")

# ---------- series status (36 candidate series) ----------
rows = []
for key, d in M.groupby(S5, sort=False):
    d = d.sort_values("year")
    risk = key[3]
    shock = SHOCK[risk]
    rec = None
    if shock:
        ok = d[(d.year >= shock) & (d.backlog_real_trn < 1e-9)]
        rec = int(ok.year.iloc[0]) if len(ok) else None
    last = d.iloc[-1]
    conv = d.resolution_converged.astype(str).str.lower().isin(["true", "1", "1.0"]).all()
    rows.append(dict(zip(S5, key), converged_series=bool(conv), iterations_max=int(d.resolution_iterations.max()),
                     series_class="CONVERGED" if conv else "NONCONVERGED_REFERENCE_ONLY",
                     real_gdp_2055=last.real_gdp_trn, nominal_gdp_2055=last.nominal_gdp_trn,
                     cumulative_real_gdp_loss_vs_bg=float(d.real_gdp_trn_loss_vs_bg.sum()),
                     cumulative_loss_pct_of_bg_cum_gdp=float(d.real_gdp_trn_loss_vs_bg.sum() / d.real_gdp_trn_bg.sum() * 100),
                     peak_annual_real_gdp_loss_vs_bg=float(d.real_gdp_trn_loss_vs_bg.max()),
                     peak_annual_loss_pct_of_bg=float((d.real_gdp_trn_loss_vs_bg / d.real_gdp_trn_bg).max() * 100),
                     recovery_years_after_shock=(rec - shock) if (shock and rec) else None,
                     backlog_2055=last.backlog_real_trn, recovery_year_independent=rec,
                     recovered=bool(last.backlog_real_trn < 1e-9) if shock else None,
                     funding_binding_years=int(d.funding_binding.fillna(0).sum()), physical_binding_years=int(d.physical_binding.fillna(0).sum()),
                     cumulative_repairs_real=float(d.repairs_real_trn.sum()), cumulative_public_reconstruction_nominal=float(d.public_reconstruction_nominal_trn.sum()),
                     unmet_demand_cum=float(d.unmet_demand_real_trn.sum()), supply_binding_years=int(C5[(C5[S5] == pd.Series(dict(zip(S5, key)))).all(axis=1)].binding.sum()),
                     central_debt_2055=last.central_debt, debt_to_gdp_2055_pct=last.debt_to_gdp_pct, uncovered_need_cum=float(d.central_uncovered_need.sum()),
                     peak_uncovered_to_gdp_pct=float(d.uncovered_to_gdp_pct.max()), pb_2055=last.pb, tax_revenue_2055=last.tax_revenue_trn,
                     years_nominal_over_room=int((d.funding_over_nominal_trn.fillna(0) > 1e-9).sum())))
SS = pd.DataFrame(rows)
SS.to_csv(OUT / "Series_Status.csv", index=False, float_format="%.10g")

# ---------- representative years long table ----------
metrics = ["real_gdp_trn", "nominal_gdp_trn", "real_gdp_growth_pct", "consumption_real_trn", "investment_real_trn", "tax_revenue_trn", "pb", "pb_to_gdp_pct",
           "central_debt", "debt_to_gdp_pct", "central_uncovered_need", "backlog_real_trn", "repairs_real_trn", "public_reconstruction_nominal_trn",
           "unmet_demand_real_trn", "real_gdp_trn_vs_sq", "real_gdp_trn_loss_vs_bg", "real_gdp_cumloss_vs_bg", "household_resource_nominal_trn", "real_wage_proxy_man",
           "capital_policy_stock_real_trn", "supply_headroom_real_trn"]
R = M[M.year.isin(REP)]
L = R.melt(id_vars=K, value_vars=[m for m in metrics if m in R.columns], var_name="metric", value_name="value")
L.to_csv(OUT / "Representative_Years_Long.csv", index=False, float_format="%.10g")

# ---------- C5 decomposition ----------
c5 = C5.copy()
c5["sum_check"] = c5.demand_C + c5.demand_I + c5.demand_other + c5.supply_effect - c5.total_vs_SQ
c5["gdp_check"] = np.minimum(c5.desired, c5.potential) - c5.real_gdp_trn
c5["unmet_check"] = np.maximum(0, c5.desired - c5.potential) - c5.unmet
c5.to_csv(OUT / "C5_Decomposition_Check.csv", index=False, float_format="%.10g")

# ---------- fiscal summary (scope aware: central / GG; N3 internal reference kept separate) ----------
fs = F.copy()
fs["debt_to_gdp_pct"] = np.nan
nom = M.set_index(K).nominal_gdp_trn
idx = pd.MultiIndex.from_frame(fs[K])
fs["nominal_gdp_trn"] = nom.reindex(idx).to_numpy()
fs["debt_to_gdp_pct"] = fs.debt_close / fs.nominal_gdp_trn * 100
fs["net_debt_to_gdp_pct"] = fs.net_debt / fs.nominal_gdp_trn * 100
fs["interest_to_gdp_pct"] = fs.interest_paid / fs.nominal_gdp_trn * 100
fs["uncovered_to_gdp_pct"] = fs.uncovered_need / fs.nominal_gdp_trn * 100
fs[fs.year.isin(REP)].to_csv(OUT / "Fiscal_Representative_Years.csv", index=False, float_format="%.10g")
fsum = []
for key, d in fs.groupby(S5 + ["scope"], sort=False):
    d = d.sort_values("year")
    fsum.append(dict(zip(S5 + ["scope"], key), uncovered_years=int((d.uncovered_need > 1e-9).sum()), first_uncovered_year=(int(d[d.uncovered_need > 1e-9].year.iloc[0]) if (d.uncovered_need > 1e-9).any() else None),
                     uncovered_cum=float(d.uncovered_need.sum()), peak_need=float(d.need.max()), peak_uncovered_to_gdp_pct=float(d.uncovered_to_gdp_pct.max()),
                     debt_close_2055=float(d.debt_close.iloc[-1]), net_debt_2055=float(d.net_debt.iloc[-1]), assets_close_2055=float(d.assets_close.iloc[-1]),
                     interest_paid_2055=float(d.interest_paid.iloc[-1]), interest_to_gdp_2055_pct=float(d.interest_to_gdp_pct.iloc[-1]),
                     debt_to_gdp_2055_pct=float(d.debt_to_gdp_pct.iloc[-1]), unallocated_cash_2055=float(d.unallocated_cash.iloc[-1]), surplus_cum_unallocated=float(d.unallocated_cash.clip(lower=0).sum()), surplus_years=int((d.unallocated_cash > 1e-9).sum()),
                     cum_net_issuance=float(d.net_issuance.sum()), cap_min=float(d.frame_cap_nominal.min()) if d.frame_cap_nominal.notna().any() else None,
                     cap_max=float(d.frame_cap_nominal.max()) if d.frame_cap_nominal.notna().any() else None))
pd.DataFrame(fsum).to_csv(OUT / "Fiscal_Summary.csv", index=False, float_format="%.10g")

# ---------- household ----------
parts = []
for f in sorted(SRC.glob("Cells_candidate_*.csv")):
    parts.append(pd.read_csv(f))
Z = pd.concat(parts, ignore_index=True)
Z["income_per_household_man"] = Z.income_yen / 1e4
Z["income_real_per_household_man"] = Z.income_real_yen / 1e4
Z["net_cash_change_per_household_man"] = Z.net_cash_change_trn * 1e12 / Z.households / 1e4
Z["disposable_per_household_man"] = Z.disposable_cash_proxy_trn * 1e12 / Z.households / 1e4
Q = Z.groupby(S5 + ["year", "quintile"], sort=False).apply(lambda d: pd.Series(dict(
    households=d.households.sum(), income_per_household_man=(d.income_yen * d.households).sum() / d.households.sum() / 1e4,
    income_real_per_household_man=(d.income_real_yen * d.households).sum() / d.households.sum() / 1e4,
    disposable_proxy_per_household_man=d.disposable_cash_proxy_trn.sum() * 1e12 / d.households.sum() / 1e4,
    net_cash_change_trn=d.net_cash_change_trn.sum(), net_cash_change_per_household_man=d.net_cash_change_trn.sum() * 1e12 / d.households.sum() / 1e4,
    vat_cash_proxy_trn=d.vat_cash_proxy_trn.sum(), medical_cash_proxy_trn=d.medical_cash_proxy_trn.sum(), identified_cash_trn=d.identified_cash_trn.sum(),
    mpc_weighted=(d.mpc * d.households).sum() / d.households.sum())), include_groups=False).reset_index()
Q[Q.year.isin(REP)].to_csv(OUT / "Household_Quintile_Representative_Years.csv", index=False, float_format="%.10g")
Z[Z.year.isin([2026, 2040, 2055])].to_csv(OUT / "Household_Cells_Representative_Years.csv", index=False, float_format="%.10g")
# household totals per series-year
H = Z.groupby(K, sort=False).apply(lambda d: pd.Series(dict(
    households=d.households.sum(), income_total_trn=(d.income_yen * d.households).sum() / 1e12, net_cash_change_trn=d.net_cash_change_trn.sum(),
    disposable_proxy_trn=d.disposable_cash_proxy_trn.sum(), identified_cash_trn=d.identified_cash_trn.sum(),
    mpc_weighted=(d.mpc * d.households).sum() / d.households.sum())), include_groups=False).reset_index()
H = H.merge(A[K + ["household_resource_nominal_trn", "c43_cash_unallocated", "c43_cash_weighted"]], on=K, how="left")
H.to_csv(OUT / "Household_Totals_Annual.csv", index=False, float_format="%.10g")
S.to_csv(OUT / "Cash_Sources_Candidate_Copy.csv", index=False, float_format="%.10g")
print("rows: metrics", len(M), "series", len(SS), "fiscal summary", len(fsum), "household totals", len(H), "quintile rows", len(Q))
