#!/usr/bin/env python3
"""M24ae analysis. usage: python3 -I -B analyze.py RUNS_DIR DEM_DIR OUT_DIR
RUNS_DIR has X_<tag>/; DEM_DIR has cells.csv and demo.csv (fixed 9dcf953e inputs); writes OUT_DIR/{Data,Results}."""
import math, sys
from pathlib import Path
import pandas as pd

RUNS, DEM, OUT = map(Path, sys.argv[1:4])
CASES = dict(SQ="AD_SQ", F="AD_SF", N3="AD_SN", SQ_V="AE_SQV", F_V="AE_SFV", N3_V="AE_SNV", N3_L="AE_SNL", N3_VL="AE_SNVL")
LABEL_POLICY = {c: c.split("_")[0] for c in CASES}
SPAN = range(2027, 2056)
demo = pd.read_csv(DEM / "demo.csv").set_index("year")
cells = pd.read_csv(DEM / "cells.csv")
(OUT / "Data").mkdir(parents=True, exist_ok=True); (OUT / "Results").mkdir(parents=True, exist_ok=True)

def load(tag):
    d = RUNS / ("X_" + tag)
    k = pd.read_csv(d / "Kernel_ON_Annual.csv").set_index("year")
    v = pd.read_csv(d / "Volume_Measure_Annual.csv").set_index("year")
    cash = pd.read_csv(d / "Cash_Annual.csv").set_index("year")
    cr = pd.read_csv(d / "Credit_Annual.csv").set_index("year")
    it = pd.read_csv(d / "Iterations.csv")
    return k, v, cash, cr, it

R = {c: load(t) for c, t in CASES.items()}

def annual(case):
    k, v, cash, cr, _ = R[case]
    d = v.deflator
    a = pd.DataFrame(index=range(2026, 2056)); a.index.name = "year"
    for c in ("population", "japanese", "foreign", "under15", "working_age", "elderly"):
        a[c + "_persons"] = demo[c]
    a["employed_effective_persons"] = k.labor
    a["of_which_labor_sensitivity"] = k["labor_sens_extra"] if "labor_sens_extra" in k else 0.0
    a["hours"] = "NOT_CONNECTED"
    a["labor_force_incl_unemployed"] = "NOT_MODELLED"
    a["technology"] = k.b10_technology
    a["capital_open_trn"] = k.b10_capital_open
    a["capital_close_trn"] = k.capital_close
    a["formation_real_trn"] = k.formation_real
    a["depreciation_real_trn"] = k.depreciation_real
    a["firm_investment_real_trn"] = k.I_firm / d
    a["capacity_trn"] = k.capacity
    a["real_gdp_constant_price_trn"] = v.real_gdp_constant_price
    a["real_gdp_engine_nominal_over_deflator_trn"] = k.real_gdp
    a["nominal_gdp_trn"] = v.gdp_nominal
    a["common_deflator"] = d
    a["consumer_price_factor"] = v.price_factor
    a["wage_bill_trn"] = k.comp_total
    a["wage_per_employed_man_yen"] = k.comp_total * 1e12 / k.labor / 1e4
    a["household_cash_disposable_trn"] = k.HH_disposable
    a["household_market_consumption_nominal_trn"] = v.market_consumption_nominal
    a["household_market_consumption_volume_trn"] = v.market_volume_constant_price
    ss = pd.read_csv(RUNS / ("X_" + CASES[case]) / "Public_SS_Annual.csv").groupby("year")[["cash_benefits_accrued", "in_kind_accrued"]].sum()
    pol = pd.read_csv(RUNS / ("X_" + CASES[case]) / "SS_Policy_Annual.csv").set_index("year")
    a["social_insurance_cash_benefits_trn"] = ss.cash_benefits_accrued
    a["social_insurance_in_kind_benefits_trn"] = ss.in_kind_accrued
    a["pension_recipient_ratio"] = pol.recipient_ratio
    a["social_contributions_trn"] = k.contributions
    a["nfc_deposit_end_trn"] = k.DEP_NFC
    a["payment_claims_unpaid_close_all_sectors_trn"] = cash.payables_close
    a["payment_claims_new_unpaid_all_sectors_trn"] = cash.new_unpaid
    a["nfc_credit_demand_trn"] = cr.demand_nfc
    a["nfc_credit_approved_trn"] = cr.approved_nfc
    a["credit_rejected_trn"] = cr.rejected
    a["nfc_arrears_close_trn"] = cr.arrears_nfc_close
    a["government_debt_trn"] = k.gg_debt
    a["government_debt_to_gdp"] = k.gg_debt / v.gdp_nominal
    a["real_gdp_per_resident_man_yen"] = v.real_gdp_constant_price * 1e12 / demo.population / 1e4
    a["real_gdp_per_employed_man_yen"] = v.real_gdp_constant_price * 1e12 / k.labor / 1e4
    a["real_consumption_per_resident_man_yen"] = v.market_volume_constant_price * 1e12 / demo.population / 1e4
    a.insert(0, "case", case)
    return a

A = {c: annual(c) for c in CASES}
pd.concat(A.values()).to_csv(OUT / "Data/Annual_Comparison.csv", float_format="%.10g")

# cumulative 2027-55 and selected years
rows = []
for c, a in A.items():
    s = a.loc[2027:2055]
    rows.append(dict(case=c, **{n: s[n].sum() for n in ("real_gdp_constant_price_trn", "nominal_gdp_trn", "household_market_consumption_volume_trn",
                                                          "formation_real_trn", "household_cash_disposable_trn", "social_insurance_cash_benefits_trn", "social_insurance_in_kind_benefits_trn", "social_contributions_trn")}))
pd.DataFrame(rows).to_csv(OUT / "Data/Cumulative_2027_2055.csv", index=False, float_format="%.10g")

# year-on-year decomposition of constant-price real GDP (2040-2042, and 2045/2055 for reference)
def logs(k, y0, y1):
    l = 0.65 * math.log(k.b10_labor_index[y1] / k.b10_labor_index[y0])
    cap = 0.35 * math.log(k.b10_capital_open[y1] / k.b10_capital_open[y0])
    tec = math.log(k.b10_technology[y1] / k.b10_technology[y0]) + math.log(k.b10_disruption[y1] / k.b10_disruption[y0])
    return l, cap, tec

dec = []
for c in CASES:
    k, v = R[c][0], R[c][1]
    for y in (2040, 2041, 2042, 2045, 2055):
        dcap = k.capacity[y] - k.capacity[y - 1]
        tot = math.log(k.capacity[y] / k.capacity[y - 1])
        l, cp, tc = logs(k, y - 1, y)
        gap = v.real_gdp_constant_price - k.capacity
        drc = v.real_gdp_constant_price[y] - v.real_gdp_constant_price[y - 1]
        row = dict(case=c, year=y, d_real_gdp_trn=drc, d_capacity_trn=dcap,
                   labor_trn=dcap * l / tot, capital_trn=dcap * cp / tot, technology_and_disruption_trn=dcap * tc / tot,
                   price_ceiling_mismatch_trn=gap[y] - gap[y - 1], demand_shortfall_trn=0.0)
        row["residual_trn"] = drc - sum(row[n] for n in ("labor_trn", "capital_trn", "technology_and_disruption_trn", "price_ceiling_mismatch_trn", "demand_shortfall_trn"))
        row["unrealised_household_demand_nominal_trn"] = k.RAT_unrealised_C_hh[y]
        p0, p1 = demo.population[y - 1], demo.population[y]
        dl = demo.L_used[y] - demo.L_used[y - 1]
        size = demo.L_used[y - 1] * (p1 - p0) / p0
        row.update(d_employed_persons=k.labor[y] - k.labor[y - 1], of_which_population_size=size,
                   of_which_age_sex_nationality_composition=dl - size, of_which_sensitivity=(k.labor[y] - k.labor[y - 1]) - dl)
        dec.append(row)
pd.DataFrame(dec).to_csv(OUT / "Data/RealGDP_Decomposition_YoY.csv", index=False, float_format="%.10g")

# consumption: resource identity in volumes (year-on-year)
USES = ("owner_service", "C_npish", "HH_housing_inv", "I_firm", "I_gg", "I_npish", "G_cash", "G_noncash_cfc")
def uses(c):
    k, v = R[c][0], R[c][1]
    d = v.deflator
    u = {n: k[n] / d for n in USES}
    u["net_exports"] = (k.X - k.M) / d
    u["unpaid_orders_adjustment"] = -v.unpaid_domestic_orders / d
    return pd.DataFrame(u)
con = []
resid_identity = 0.0
for c in CASES:
    k, v = R[c][0], R[c][1]
    u = uses(c)
    market = v.market_volume_constant_price
    ident = v.real_gdp_constant_price - market - u.sum(axis=1)
    resid_identity = max(resid_identity, ident.loc[2027:].abs().max())
    for y in (2040, 2041, 2042, 2045, 2055):
        row = dict(case=c, year=y, d_household_market_consumption_volume_trn=market[y] - market[y - 1],
                   d_real_gdp_trn=v.real_gdp_constant_price[y] - v.real_gdp_constant_price[y - 1])
        for n in u.columns:
            row["minus_d_" + n + "_trn"] = -(u[n][y] - u[n][y - 1])
        row["residual_trn"] = ident[y] - ident[y - 1]
        row["d_household_cash_disposable_nominal_trn"] = k.HH_disposable[y] - k.HH_disposable[y - 1]
        row["d_price_deflator_times_factor"] = v.market_price_index[y] - v.market_price_index[y - 1]
        con.append(row)
pd.DataFrame(con).to_csv(OUT / "Data/Consumption_Decomposition_YoY.csv", index=False, float_format="%.10g")

# policy differences against the same-basis SQ
diff = []
def one(c, y):
    k, v, ks, vs = R[c][0], R[c][1], R["SQ_V" if c.endswith(("_V", "_VL")) else "SQ"][0], R["SQ_V" if c.endswith(("_V", "_VL")) else "SQ"][1]
    tot = math.log(k.capacity[y] / ks.capacity[y])
    l = 0.65 * math.log(k.b10_labor_index[y] / ks.b10_labor_index[y])
    cp = 0.35 * math.log(k.b10_capital_open[y] / ks.b10_capital_open[y])
    dcap = k.capacity[y] - ks.capacity[y]
    per = dcap / tot if tot else 0.0
    gap = (v.real_gdp_constant_price[y] - k.capacity[y]) - (vs.real_gdp_constant_price[y] - ks.capacity[y])
    d = v.real_gdp_constant_price[y] - vs.real_gdp_constant_price[y]
    return dict(d_real_gdp_trn=d, labor_trn=per * l, capital_trn=per * cp, price_ceiling_mismatch_trn=gap,
                residual_trn=d - per * l - per * cp - gap,
                d_consumption_volume_trn=v.market_volume_constant_price[y] - vs.market_volume_constant_price[y],
                d_nominal_gdp_trn=v.gdp_nominal[y] - vs.gdp_nominal[y])
for c in ("F", "N3", "F_V", "N3_V", "N3_L", "N3_VL"):
    for y in (2040, 2041, 2042, 2045, 2055):
        diff.append(dict(case=c, year=y, **one(c, y)))
    tot = pd.DataFrame([one(c, y) for y in SPAN]).sum()
    diff.append(dict(case=c, year="2027-2055_cumulative", **tot.to_dict()))
pd.DataFrame(diff).to_csv(OUT / "Data/Policy_Differences_vs_SQ.csv", index=False, float_format="%.10g")

# age-band population and employment (common to all policies)
band = cells.groupby(["year", "age_lower"])[["persons", "employed_conditional"]].sum().reset_index()
band["employment_to_population"] = band.employed_conditional / band.persons
band.to_csv(OUT / "Data/Age_Band_Population_Employment.csv", index=False, float_format="%.10g")

# checks
checks = []
def chk(i, name, value, tol, ok=None):
    checks.append(dict(id=i, check=name, value=value, tolerance=tol, result="PASS" if (value <= tol if ok is None else ok) else "FAIL"))
K0 = 3.660510817795365 * 580
cap_err = max((580 * k.b10_technology * k.b10_disruption * ((k.b10_capital_open - k.b10_damage) / K0) ** 0.35 * k.b10_labor_index ** 0.65 - k.capacity).loc[2027:].abs().max() for k, *_ in R.values())
chk("C02", "capacity formula reproduced (trn)", cap_err, 1e-8)
chk("C03", "capital stock identity close=open-depreciation+formation (trn)", max((k.capital_close - (k.capital_open - k.depreciation_real + k.formation_real)).loc[2027:].abs().max() for k, *_ in R.values()), 1e-8)
chk("C04", "capital continuity open(t)=close(t-1) (trn)", max((k.capital_open - k.capital_close.shift(1)).loc[2028:].abs().max() for k, *_ in R.values()), 1e-8)
chk("C05", "labor = fixed L_used + declared sensitivity (persons)", max((R[c][0].labor - demo.L_used - A[c].of_which_labor_sensitivity).loc[2027:].abs().max() for c in CASES), 1e-6)
chk("C06", "sum of age-sex cells = L_used (persons)", (cells.groupby("year").employed_conditional.sum() - demo.L_used).abs().max(), 1e-6)
chk("C07", "labor identical for SQ, F, N3 without sensitivity (persons)", max((R[c][0].labor - R["SQ"][0].labor).abs().max() for c in ("F", "N3", "SQ_V", "F_V", "N3_V")), 0.0)
chk("C08", "VOLUME switch: constant-price real GDP = capacity, 2027-55 (trn)", max((R[c][1].real_gdp_constant_price - R[c][0].capacity).loc[2027:].abs().max() for c in ("SQ_V", "F_V", "N3_V", "N3_VL")), 1e-8)
chk("C09", "supply binds: minimum unrealised household demand, all cases 2027-55 (trn, must be >0)", min(R[c][0].RAT_unrealised_C_hh.loc[2027:].min() for c in CASES), 0, ok=min(R[c][0].RAT_unrealised_C_hh.loc[2027:].min() for c in CASES) > 0)
chk("C10", "resource identity: real GDP = consumption volume + other uses (trn)", resid_identity, 1e-8)
chk("C11", "decomposition residuals (trn)", max(pd.DataFrame(dec).residual_trn.abs().max(), pd.DataFrame(diff).residual_trn.abs().max()), 1e-8)
chk("C12", "maximum solver iterations (ceiling 1800)", max(R[c][4].iteration.max() for c in CASES), 1800)
last = [R[c][4].groupby("year").tail(1) for c in CASES]
chk("C13", "last-iteration residual max over gdp/consumption/income/expenditure (all years, cases)", max(t[["gdp_residual", "consumption_residual", "income_residual", "expenditure_residual"]].abs().max().max() for t in last), 1e-8)
chk("C14", "labor sensitivity is zero before 2033 (persons)", A["N3_L"].of_which_labor_sensitivity.loc[:2032].abs().max(), 0.0)
m = cells[(cells.year == 2026)].groupby("age_lower")[["persons", "employed_conditional"]].sum()
obs = {"65-69": (m.loc[65], 54.5), "70-74": (m.loc[70], 36.2), "75+": (m.loc[75:].sum(), 12.6)}
dev = max(abs(100 * x.employed_conditional / x.persons - y) for x, y in obs.values())
chk("C15", "2026 elderly employment ratios vs LFS 2025 published 54.5/36.2/12.6 (points)", dev, 0.5)
pd.DataFrame(checks).to_csv(OUT / "Results/Checks.csv", index=False, float_format="%.6g")
print(pd.DataFrame(checks).to_string(index=False))
