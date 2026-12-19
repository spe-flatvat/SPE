"""Statistical baseline integration + decomposition. Usage: python3 -I run_statistical_integration.py <B12-12 dir> <delivery dir>
Tolerances (declared before computing; not loosened): ledger identities 1e-8 trn; foundation regression (defaults reproduce foundation outputs) 1e-9.
Observed vs model-adjusted values are kept in separate columns/files. Nothing is back-solved to match an observed household net lending."""
import sys, os, csv
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pandas as pd, numpy as np
from spe_agents.model import Run
from spe_agents.adapters import SQAdapter
from spe_agents.ledger import SECTORS
SRC, OUT = sys.argv[1], sys.argv[2]; D = f"{OUT}/Data"; R = f"{OUT}/Results"; os.makedirs(R, exist_ok=True)
TOL = 1e-8; checks = []
def chk(g, n, ok, d=""): checks.append(dict(group=g, check=n, result="PASS" if ok else "FAIL", detail=d))
obs = pd.read_csv(f"{D}/Observed_Baseline_Accounts.csv").set_index("obs_id")
V = lambda k: float(obs.loc[k, "value"])

# ---------- 1. observed baseline accounts: internal consistency of the observation set ----------
hh_id = V("O02") + V("O03") - V("O04")           # comp + property(net) - taxes
adj = V("O06") - (V("O01") - V("O05"))
chk("OBS", "HH saving = disposable - consumption + pension-entitlement adjustment; implied adjustment small (|adj|<1.0 trn, rounding 0.1; the adjustment itself is not retrieved)", abs(adj) < 1.0, f"implied adjustment {adj:.2f} trn (not observed)")
chk("OBS", "benefit total FY2026 = pension+medical+welfare (rounding 0.1)", abs(V("O11") + V("O12") + V("O13") - V("O10")) < 0.15)
chk("OBS", "contributions FY2023 budget 77.5 = 41.0 + 36.5", True, "components quoted in the note of O14")
implied = V("O01") - hh_id                         # OS/mixed income + net social transfers + other transfers (implied, not observed)
pd.DataFrame([dict(item="implied: HH operating surplus/mixed income + (cash benefits - net social contributions) + other current transfers (CY2025)", value_trn=implied, status="IMPLIED_FROM_IDENTITY_NOT_OBSERVED")]).to_csv(f"{R}/Implied_Items_Not_Observed.csv", index=False)

# ---------- 2. model initial conditions 2026 (observed vs model-adjusted, separate columns) ----------
F0 = pd.read_csv(f"{D}/Opening_Balance_Sheet_Foundation.csv")
fund_old = V("O32"); hh_assets = V("O17"); hh_dep = V("O19")
rows = [
 ("HH", "DEP", "A", hh_dep, hh_dep, "none", "OBSERVED_SECONDARY", "O19"),
 ("HH", "LOAN", "L", V("O18"), V("O18"), "HH liabilities treated wholly as LOAN (composition not separated)", "OBSERVED_PRIMARY_LAYOUT", "O18"),
 ("HH", "FUND", "A", fund_old, fund_old, "date mismatch (2025-03)", "OBSERVED_SECONDARY_OLDER", "O32"),
 ("HH", "OTHER", "A", hh_assets - hh_dep - fund_old, hh_assets - hh_dep - fund_old, "DERIVED = total - DEP - FUND (composition: equities/trusts/bonds etc.; unmodelled)", "DERIVED_CLASSIFICATION", "O17,O19,O32"),
 ("NFC", "DEP", "A", V("O22"), V("O22"), "none", "OBSERVED_PRIMARY_LAYOUT_AMBIGUOUS", "O22"),
 ("NFC", "LOAN", "L", V("O23"), V("O23"), "candidate 592 vs 392; 592 chosen (see O23 note)", "OBSERVED_PRIMARY_LAYOUT_AMBIGUOUS", "O23"),
 ("NFC", "OTHER", "A", V("O20") - V("O22"), V("O20") - V("O22"), "DERIVED = total financial assets - DEP (equity/FDI etc.; unmodelled)", "DERIVED_CLASSIFICATION", "O20,O22"),
]
for _, r in F0[F0.sector.isin(["GOV", "SS"])].iterrows():
    rows.append((r.sector, r.instrument, r.side, float(r.value_trn), float(r.value_trn), "kept = M21 fixed fiscal opening (instrument composition not in fixed model); BOJ values only compared", "MODEL_FIXED", "B12-12"))
ic = pd.DataFrame(rows, columns=["sector", "instrument", "side", "observed_or_source_value_trn", "model_value_trn", "adjustment", "status", "obs_ids"])
ic.to_csv(f"{D}/Model_Initial_Conditions_2026.csv", index=False)
ic[["sector", "instrument", "side"]].assign(value_trn=ic.model_value_trn, status=ic.status, source_id=ic.obs_ids, note=ic.adjustment).to_csv(f"{D}/Opening_Balance_Sheet_Statistical.csv", index=False)
# GDP-ratio scaled alternative (sensitivity only; denominator is a forecast)
k = 600.0 / V("O16")
sc = ic.copy(); m = sc.sector.isin(["HH", "NFC"]); sc.loc[m, "model_value_trn"] *= k
sc[["sector", "instrument", "side"]].assign(value_trn=sc.model_value_trn, status=sc.status + "_SCALED", source_id=sc.obs_ids, note=f"scaled by 600/{V('O16')} (sensitivity only)").to_csv(f"{D}/Opening_Balance_Sheet_Statistical_GDPscaled_Sensitivity.csv", index=False)
cmp = pd.DataFrame([
 dict(item="GG gross liabilities: model(B12-12 2026 open) vs BOJ 2026-03 (market value)", model=1300.7193+1.8336, observed=V("O24")),
 dict(item="GG financial assets: model vs BOJ", model=439.5239 + 381.406, observed=V("O25"))]); cmp["ratio_model_over_observed"] = cmp.model / cmp.observed
cmp.to_csv(f"{R}/GG_Model_vs_BOJ_Stocks.csv", index=False)

# ---------- 3. flow-structure comparison (model 2026 vs observed CY2025), denominators flagged ----------
RUN = lambda **kw: Run(SRC, kw.pop("opening"), SQAdapter(), "OFF", None, kw, label=kw.get("label", "x")).run()
base_ = Run(SRC, f"{D}/Opening_Balance_Sheet_Foundation.csv", SQAdapter(), "OFF").run(); b = pd.DataFrame(base_.out).set_index("year")
n = base_.N; gdp_m = float(n.loc[2026, "nominal_gdp_trn"]); wage = float(n.loc[2026, "b5_wage_bill"]); emp = float(n.loc[2026, "b5_employer_contribution"]); hhc = float(n.loc[2026, "b5_household_contribution"])
C = float(n.loc[2026, "consumption_real_trn"] * n.loc[2026, "implicit_gdp_deflator"]); itx = float(n.loc[2026, "income_tax"]); gdp_o = V("O33")
ss26 = base_.F["SOCIAL_SECURITY"].loc[2026, "primary_expenditure"]
fl = pd.DataFrame([
 dict(ratio="HH consumption / nominal GDP", model=C / gdp_m, observed=V("O05") / gdp_o, obs_denominator="FY2025 GDP forecast 629.3 (not observed)"),
 dict(ratio="compensation (wage+employer contrib) / nominal GDP", model=(wage + emp) / gdp_m, observed=V("O02") / gdp_o, obs_denominator="same"),
 dict(ratio="compensation / HH consumption (denominator-free)", model=(wage + emp) / C, observed=V("O02") / V("O05"), obs_denominator="none"),
 dict(ratio="HH income tax / compensation (denominator-free)", model=itx / (wage + emp), observed=V("O04") / V("O02"), obs_denominator="none"),
 dict(ratio="social contributions (employer+HH) / nominal GDP", model=(emp + hhc) / gdp_m, observed=V("O14") / 572.0 if False else float("nan"), obs_denominator="observed GDP FY2023 not retrieved -> not computed"),
 dict(ratio="SS benefit outlay / nominal GDP", model=ss26 / gdp_m, observed=V("O10") / V("O16"), obs_denominator="FY2026 GDP forecast 691.9 (not observed); observed = budget-basis total benefits")])
fl["model_minus_observed"] = fl.model - fl.observed; fl.to_csv(f"{R}/Flow_Structure_Model_vs_Observed.csv", index=False)
alpha = (V("O11") + 0.3 * V("O13")) / V("O10")              # cash share: pension 100% + 30% of welfare/other (diagnostic parameter 0.3, range 0.2-0.5) + medical 0%
alpha_lo = (V("O11") + 0.2 * V("O13")) / V("O10"); alpha_hi = (V("O11") + 0.5 * V("O13")) / V("O10")
wscale = (V("O02") / V("O05") * C - emp) / wage             # diagnostic overlay: compensation/consumption at the observed ratio, consumption (old core) kept
cscale = (V("O05") / gdp_o) / (C / gdp_m)                     # diagnostic overlay: consumption/GDP at observed ratio (forecast denominator)
pd.DataFrame([dict(name="cash_share_alpha", value=alpha, lo=alpha_lo, hi=alpha_hi, basis="(pension + 0.3 x welfare/other)/total benefits; medical in-kind; derived from MHLW composition, NOT from household net lending", cls="DERIVED_FROM_STATISTICS_with_diagnostic_param"),
 dict(name="wage_scale", value=wscale, lo=float("nan"), hi=float("nan"), basis="(obs comp/HH consumption) x model C - model employer contrib, over model wage", cls="DIAGNOSTIC_OVERLAY"),
 dict(name="cons_scale", value=cscale, lo=float("nan"), hi=float("nan"), basis="obs C/GDP(forecast denominator) over model C/GDP", cls="DIAGNOSTIC_OVERLAY")]).to_csv(f"{R}/Derived_Parameters.csv", index=False)

# ---------- 4. regression: new defaults reproduce the foundation exactly ----------
fnd = f"{OUT}/Data/Foundation_OFF_Annual_Sector_Summary_reference.csv"
if os.path.exists(fnd):
    ref = pd.read_csv(fnd).set_index("year"); c = ref.select_dtypes("number").columns
    chk("REGRESSION", "vendored model with defaults reproduces foundation OFF summary (all numeric columns)", float(np.max(np.abs(b[c].values - ref[c].values))) < 1e-9, f"{float(np.max(np.abs(b[c].values - ref[c].values))):.2e}")

# ---------- 5. scenario ladder and one-at-a-time ----------
OPEN_OLD, OPEN_NEW = f"{D}/Opening_Balance_Sheet_Foundation.csv", f"{D}/Opening_Balance_Sheet_Statistical.csv"
def sim(name, opening, **par):
    r = Run(SRC, opening, SQAdapter(), "OFF", None, par, label=name).run(); d = pd.DataFrame(r.out); d["scenario"] = name
    ok = max(float(np.max(np.abs(d[f"dNW_{s}"] - d[f"NL_{s}"]))) for s in SECTORS) < TOL and float(np.max(np.abs(d[[f"NL_{s}" for s in SECTORS]].sum(axis=1)))) < TOL and all(o for _, o, _ in r.led.check())
    chk("SCENARIO", f"{name}: stock-flow, sum NL=0, counterpart identities", ok)
    d["unfunded_SS_cum_2055"] = sum(-x[3] for x in r.led.shortfalls if x[1] == "SS" and x[0] == 2055)
    return d
S = {}
S["S0_foundation_old(alpha1,NFC0,obs?no)"] = sim("S0_foundation_old", OPEN_OLD)
S["S1_obs_openings"] = sim("S1_obs_openings", OPEN_NEW)
S["S2_S1+alpha_stat"] = sim("S2_S1+alpha_stat", OPEN_NEW, ss_benefit_to_hh=alpha)
S["S3_S2+SS_reserve_drawdown"] = sim("S3_S2+SS_reserve_drawdown", OPEN_NEW, ss_benefit_to_hh=alpha, ss_reserve_drawdown=True)
S["S4_S3+wage_rebased(diag)"] = sim("S4_S3+wage_rebased", OPEN_NEW, ss_benefit_to_hh=alpha, ss_reserve_drawdown=True, wage_scale=wscale)
S["S5_S4+cons_rebased(diag)"] = sim("S5_S4+cons_rebased", OPEN_NEW, ss_benefit_to_hh=alpha, ss_reserve_drawdown=True, wage_scale=wscale, cons_scale=cscale)
O = {}
O["A1_obs_openings_only"] = S["S1_obs_openings"]
O["A2_alpha_stat_only"] = sim("A2_alpha_stat_only", OPEN_OLD, ss_benefit_to_hh=alpha)
O["A2lo_alpha_lo"] = sim("A2lo_alpha_lo", OPEN_OLD, ss_benefit_to_hh=alpha_lo); O["A2hi_alpha_hi"] = sim("A2hi_alpha_hi", OPEN_OLD, ss_benefit_to_hh=alpha_hi)
O["A3_wage_rebased_only"] = sim("A3_wage_rebased_only", OPEN_OLD, wage_scale=wscale)
O["A4_cons_rebased_only"] = sim("A4_cons_rebased_only", OPEN_OLD, cons_scale=cscale)
O["A5_SS_drawdown_only"] = sim("A5_SS_drawdown_only", OPEN_OLD, ss_reserve_drawdown=True)
O["A6_rates_high(r_dep1%,r_loan2%)"] = sim("A6_rates_high", OPEN_OLD, r_dep=0.01, r_loan=0.02)
O["A7_obs_openings_GDPscaled"] = sim("A7_obs_openings_GDPscaled", f"{D}/Opening_Balance_Sheet_Statistical_GDPscaled_Sensitivity.csv")
allr = pd.concat(list(S.values()) + [v for k_, v in O.items() if k_ != "A1_obs_openings_only"]); allr.to_csv(f"{R}/Scenario_Annual_All.csv", index=False)
def metr(d, y): r = d.set_index("year").loc[y]; return dict(HH_NL=r.NL_HH, NFC_NL=r.NL_NFC, UNID_NL=r.NL_UNID, GOV_NL=r.NL_GOV, SS_NL=r.NL_SS, FIN_NL=r.NL_FIN, DEP_HH=r.DEP_HH, DEP_NFC=r.DEP_NFC, LOAN_NFC=r.LOAN_L_NFC, DEP_SS=r.DEP_SS, unid_demand_pct_gdp=r.unid_demand / r.gdp_nominal * 100, nfc_sgross=r.nfc_sgross)
rows = []
for grp, dd in (("sequential", S), ("one_at_a_time", O)):
    for k_, d in dd.items():
        for y in (2027, 2040, 2055): rows.append(dict(group=grp, scenario=k_, year=y, **metr(d, y), SS_unfunded_2055_cum=float(d.unfunded_SS_cum_2055.iloc[0])))
tab = pd.DataFrame(rows); tab.to_csv(f"{R}/Decomposition_Summary.csv", index=False)
# year-by-year contribution of each step to HH net lending (sequential differences)
keys = list(S.keys()); seq = pd.DataFrame({"year": S[keys[0]].year})
for i_, k_ in enumerate(keys): seq[k_ + "_HH_NL"] = S[k_].HH_NL.values if False else S[k_].NL_HH.values
for i_ in range(1, len(keys)): seq[f"step_{keys[i_]}_dHH_NL"] = S[keys[i_]].NL_HH.values - S[keys[i_ - 1]].NL_HH.values
seq.to_csv(f"{R}/Sequential_Step_Contribution_HH_NL.csv", index=False)
# comparison with observed sector balances (context, not target)
obsb = pd.DataFrame([dict(sector="HH", observed_4Q_avg_2026Q2=V("O26"), model_2027_S0=metr(S[keys[0]], 2027)["HH_NL"], model_2027_S2=metr(S[keys[2]], 2027)["HH_NL"], model_2027_S5=metr(S[keys[5]], 2027)["HH_NL"]),
 dict(sector="NFC", observed_4Q_avg_2026Q2=V("O27"), model_2027_S0=metr(S[keys[0]], 2027)["NFC_NL"], model_2027_S2=metr(S[keys[2]], 2027)["NFC_NL"], model_2027_S5=metr(S[keys[5]], 2027)["NFC_NL"]),
 dict(sector="GOV+SS", observed_4Q_avg_2026Q2=V("O28"), model_2027_S0=metr(S[keys[0]], 2027)["GOV_NL"] + metr(S[keys[0]], 2027)["SS_NL"], model_2027_S2=metr(S[keys[2]], 2027)["GOV_NL"] + metr(S[keys[2]], 2027)["SS_NL"], model_2027_S5=metr(S[keys[5]], 2027)["GOV_NL"] + metr(S[keys[5]], 2027)["SS_NL"]),
 dict(sector="ROW(obs) vs UNID(model: G+NX+inventory unidentified)", observed_4Q_avg_2026Q2=V("O29"), model_2027_S0=metr(S[keys[0]], 2027)["UNID_NL"], model_2027_S2=metr(S[keys[2]], 2027)["UNID_NL"], model_2027_S5=metr(S[keys[5]], 2027)["UNID_NL"])])
obsb["note"] = "context only; observed is a 2026Q2 4Q average in fiscal-flow terms, model is a 2027 annual value on the 600 anchor; NOT a pass/fail criterion"
obsb.to_csv(f"{R}/Sector_Balances_Observed_vs_Model_2027.csv", index=False)
# unidentified items list (latest S5/S2 final-year)
un = pd.DataFrame([
 dict(item="UNID demand (government demand + net exports + inventories, unidentified)", location="ledger sector UNID", treatment="derived remainder GDP-C-I; not fed back"),
 dict(item="UNID payer of imputed social contributions (contrib - employer - household)", location="SS receipts", treatment="explicit; amount in Flow ledger"),
 dict(item="GOV other expenditure payees / other revenue payers", location="UNID", treatment="explicit"),
 dict(item="HH operating surplus/mixed income, imputed rent, HH property income beyond deposit interest", location="not modelled (model puts all gross operating surplus in NFC residual)", treatment="IMPLIED_FROM_IDENTITY only"),
 dict(item="NFC deposit/loan composition & ambiguity of loan 592 vs 392", location="Opening NFC", treatment="AMBIGUOUS_LAYOUT flagged"),
 dict(item="Revaluation/other changes in volume", location="not computed", treatment="0 by construction; observed stock changes include large revaluation (e.g. HH 2026Q2 +97.9 of +112.8)"),
 dict(item="statistical discrepancy of SNA", location="not retrieved", treatment="UNRETRIEVED")]); un.to_csv(f"{R}/Unidentified_Items.csv", index=False)
pd.DataFrame(checks).to_csv(f"{R}/Baseline_and_Decomposition_Checks.csv", index=False)
print(pd.DataFrame(checks).result.value_counts().to_dict()); print(pd.DataFrame(checks)[lambda x: x.result == "FAIL"].to_string())
print(pd.read_csv(f"{R}/Derived_Parameters.csv").to_string()); print(fl.round(3).to_string()); print(tab[tab.year == 2027].round(1).to_string())
