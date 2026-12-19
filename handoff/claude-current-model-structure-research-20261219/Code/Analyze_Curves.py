"""Static (arithmetic-only) analysis of the fixed B12-12 policy-compliant OFF annual originals.
No model is run. Reads fixed CSV originals, writes CSV tables. Python3 + pandas + numpy.
Usage: python3 -I -B Analyze_Curves.py SRC_DIR OUT_DIR
SRC_DIR = fixed B12-12 delivery folder (commit 2812582f...), flat layout; OUT_DIR = Results folder."""
import sys, json
from pathlib import Path
import numpy as np, pandas as pd

SRC, OUT = Path(sys.argv[1]), Path(sys.argv[2]); OUT.mkdir(parents=True, exist_ok=True)
PATHS = [("A", "NEGATIVE_M05", "A-0.5"), ("C", "NEGATIVE_M05", "C-0.5"), ("C", "BASE_1PCT", "C+1")]
POL = ("SQ", "F", "N3")
K0, ALPHA, Y0 = 1646.488988859231, 0.35, 580.0   # B113 k=2.8387741187228124*580 ; B10-3 CAPITAL_ELASTICITY ; anchor
TOL = 1e-9  # declared before computation: identity residual tolerance (relative)

ann = pd.read_csv(SRC/"Annual.csv"); inv = pd.read_csv(SRC/"Investment.csv")
idec = pd.read_csv(SRC/"Investment_Decision.csv"); vat = pd.read_csv(SRC/"VAT.csv")
alloc = pd.read_csv(SRC/"Allocation.csv")
def nat(c, p, r="BACKGROUND"): return pd.read_csv(SRC/f"Native_Annual_{c}_{p}__{r}.csv")
def natf(c, p, r="BACKGROUND"): return pd.read_csv(SRC/f"Native_Fiscal_{c}_{p}__{r}.csv")

def sel(df, c, p, risk, pol): return df[(df.condition==c)&(df.path==p)&(df.risk_case==risk)&(df.policy==pol)].sort_values("year").reset_index(drop=True)

log = []
def chk(name, ok, detail=""): log.append(dict(check=name, result="PASS" if ok else "FAIL", detail=detail))

# ---------- R1 annual curves ----------
rows = []
for c, p, lab in PATHS:
    s = sel(ann, c, p, "BACKGROUND", "SQ")
    for pol in POL:
        x = sel(ann, c, p, "BACKGROUND", pol)
        assert list(x.year) == list(range(2026, 2056))
        r = x.real_gdp_trn.values; n = x.nominal_gdp_trn.values
        for i, y in enumerate(x.year):
            rows.append(dict(path=lab, policy=pol, year=int(y), real_gdp_trn=r[i], nominal_gdp_trn=n[i],
                real_index_2026_100=100*r[i]/r[0], nominal_index_2026_100=100*n[i]/n[0],
                real_growth_pct=(100*(r[i]/r[i-1]-1) if i else np.nan), nominal_growth_pct=(100*(n[i]/n[i-1]-1) if i else np.nan),
                real_diff_vs_SQ=r[i]-s.real_gdp_trn.values[i], real_ratio_vs_SQ=r[i]/s.real_gdp_trn.values[i],
                nominal_diff_vs_SQ=n[i]-s.nominal_gdp_trn.values[i], nominal_ratio_vs_SQ=n[i]/s.nominal_gdp_trn.values[i],
                implicit_deflator=n[i]/r[i], binding=x.binding.values[i]))
R1 = pd.DataFrame(rows); R1.to_csv(OUT/"GDP_Curve_Annual.csv", index=False)
chk("R1 rows = 3 paths x 3 policies x 30 years", len(R1)==270, str(len(R1)))
chk("2026 anchor real=580 nominal=600 all series", np.allclose(R1[R1.year==2026].real_gdp_trn,580) and np.allclose(R1[R1.year==2026].nominal_gdp_trn,600))
chk("no missing values in real/nominal GDP", R1[["real_gdp_trn","nominal_gdp_trn"]].notna().all().all())

# ---------- R2 shape indicators ----------
def ind(a, b, la, lb):
    ga, gb = np.diff(np.log(a)), np.diff(np.log(b))
    ia, ib = 100*a/a[0], 100*b/b[0]
    rho = np.corrcoef(ga, gb)[0,1]
    lr = np.log(b/a)
    # level vs shape: variance of log-ratio path decomposed into level part (mean) and shape part (de-meaned)
    return dict(path=la, comparator=lb, n_growth_obs=len(ga),
        growth_corr_real=rho, mean_abs_growth_diff_pp=100*np.mean(np.abs(ga-gb)), max_abs_growth_diff_pp=100*np.max(np.abs(ga-gb)),
        rmse_growth_diff_pp=100*np.sqrt(np.mean((ga-gb)**2)),
        cagr_a_pct=100*((a[-1]/a[0])**(1/29)-1), cagr_b_pct=100*((b[-1]/b[0])**(1/29)-1),
        cagr_diff_pp=100*(((b[-1]/b[0])**(1/29))-((a[-1]/a[0])**(1/29))),
        index_gap_2055_pt=ib[-1]-ia[-1], level_ratio_2055=b[-1]/a[-1], level_diff_2055_trn=b[-1]-a[-1],
        max_abs_level_diff_trn=np.max(np.abs(b-a)), max_abs_log_ratio_pct=100*np.max(np.abs(lr)),
        mean_log_ratio_pct=100*lr.mean(), sd_log_ratio_pct=100*lr.std(ddof=0),
        sign_changes_in_diff=int(np.sum(np.diff(np.sign(b[1:]-a[1:]))!=0)),
        years_b_above_a=int(np.sum(b[1:]>a[1:])))
rows = []
for c, p, lab in PATHS:
    g = {pol: sel(ann, c, p, "BACKGROUND", pol).real_gdp_trn.values for pol in POL}
    for pol in ("F","N3"): rows.append(ind(g["SQ"], g[pol], lab, f"{pol} vs SQ"))
    rows.append(ind(g["F"], g["N3"], lab, "N3 vs F"))
R2 = pd.DataFrame(rows); R2.to_csv(OUT/"Curve_Shape_Indicators.csv", index=False)

# nominal-side indicators (same definitions) for supplement
rows = []
for c, p, lab in PATHS:
    g = {pol: sel(ann, c, p, "BACKGROUND", pol).nominal_gdp_trn.values for pol in POL}
    for pol in ("F","N3"):
        d = ind(g["SQ"], g[pol], lab, f"{pol} vs SQ"); d["basis"]="nominal"; rows.append(d)
pd.DataFrame(rows).to_csv(OUT/"Curve_Shape_Indicators_Nominal.csv", index=False)

# ---------- R3 constraint ----------
rows = []
for c, p, lab in PATHS:
    for pol in POL:
        x = sel(ann, c, p, "BACKGROUND", pol)
        dem = [int(y) for y, b in zip(x.year, x.binding) if b=="DEMAND"]
        sup = int((x.binding=="SUPPLY").sum())
        resid = (x.real_gdp_trn - np.minimum(x.desired_real_trn, x.supply_potential_real_trn)).abs().max()
        rows.append(dict(path=lab, policy=pol, supply_binding_years=sup, demand_binding_years=len(dem),
            demand_binding_year_list=" ".join(map(str, dem)), mean_unmet_trn=x.unmet_demand_real_trn[1:].mean(), max_unmet_trn=x.unmet_demand_real_trn.max(),
            mean_desired_over_capacity=(x.desired_real_trn/x.supply_potential_real_trn)[1:].mean(),
            min_desired_over_capacity=(x.desired_real_trn/x.supply_potential_real_trn)[1:].min(),
            max_abs_resid_gdp_minus_min_desired_capacity=resid))
        chk(f"GDP=min(desired,capacity) {lab} {pol}", resid < 1e-6, f"max resid {resid:.2e}")
R3 = pd.DataFrame(rows); R3.to_csv(OUT/"Constraint_Years.csv", index=False)

# ---------- R4 capacity identity + log decomposition vs SQ ----------
rows = []; idn = []
for c, p, lab in PATHS:
    I = {pol: sel(inv, c, p, "BACKGROUND", pol) for pol in POL}
    for pol in POL:
        x = I[pol]
        calc = Y0*x.technology*x.disruption*((x.capital_open-x.damage)/K0)**ALPHA*x.labor_index**(1-ALPHA)
        rel = float(np.max(np.abs(calc/x.capacity-1)))
        idn.append(dict(path=lab, policy=pol, max_rel_residual=rel)); chk(f"capacity identity {lab} {pol}", rel<TOL, f"{rel:.2e}")
    for pol in ("F","N3"):
        a, b = I["SQ"], I[pol]
        for i in range(30):
            dK = ALPHA*np.log(((b.capital_open[i]-b.damage[i])/(a.capital_open[i]-a.damage[i])))
            dL = (1-ALPHA)*np.log(b.labor_index[i]/a.labor_index[i])
            dT = np.log((b.technology[i]*b.disruption[i])/(a.technology[i]*a.disruption[i]))
            dcap = np.log(b.capacity[i]/a.capacity[i])
            ga = sel(ann, c, p, "BACKGROUND", "SQ").real_gdp_trn[i]; gb = sel(ann, c, p, "BACKGROUND", pol).real_gdp_trn[i]
            rows.append(dict(path=lab, policy=pol, year=2026+i, dln_capacity=dcap, part_capital=dK, part_labor=dL, part_technology_disruption=dT,
                parts_sum_minus_total=dK+dL+dT-dcap, dln_real_gdp=np.log(gb/ga), capacity_diff_trn=b.capacity[i]-a.capacity[i],
                real_gdp_diff_trn=gb-ga, K_open_diff=b.capital_open[i]-a.capital_open[i], labor_index_diff=b.labor_index[i]-a.labor_index[i],
                technology_diff=b.technology[i]-a.technology[i]))
R4 = pd.DataFrame(rows); R4.to_csv(OUT/"Capacity_Decomposition_vs_SQ.csv", index=False)
pd.DataFrame(idn).to_csv(OUT/"Capacity_Identity_Check.csv", index=False)
chk("log decomposition closes (capital+labor+tech = total)", R4.parts_sum_minus_total.abs().max()<1e-12, f"{R4.parts_sum_minus_total.abs().max():.2e}")

# own-growth contribution 2026->2055 for each series (what is common vs policy dependent)
rows = []
for c, p, lab in PATHS:
    for pol in POL:
        x = sel(inv, c, p, "BACKGROUND", pol)
        tot = np.log(x.capacity.iloc[-1]/x.capacity.iloc[0])
        cT = np.log((x.technology*x.disruption).iloc[-1]/(x.technology*x.disruption).iloc[0])
        cK = ALPHA*np.log(((x.capital_open-x.damage).iloc[-1])/((x.capital_open-x.damage).iloc[0]))
        cL = (1-ALPHA)*np.log(x.labor_index.iloc[-1]/x.labor_index.iloc[0])
        rows.append(dict(path=lab, policy=pol, dln_capacity_2026_2055=tot, technology_disruption=cT, capital=cK, labor=cL, sum_check=cT+cK+cL-tot,
            technology_2055=x.technology.iloc[-1], labor_index_2055=x.labor_index.iloc[-1], K_open_2055=x.capital_open.iloc[-1]))
pd.DataFrame(rows).to_csv(OUT/"Own_Growth_Contributions.csv", index=False)

# ---------- R5 capital chain ----------
rows = []
for c, p, lab in PATHS:
    I = {pol: sel(inv, c, p, "BACKGROUND", pol) for pol in POL}
    D = {pol: sel(idec, "x", p, "BACKGROUND", pol) if False else None for pol in POL}
    for pol in POL:
        x = I[pol]; s = I["SQ"]
        idc = idec[(idec.route==f"{c}_{p}")&(idec.risk=="BACKGROUND")&(idec.policy==pol)].sort_values("year").reset_index(drop=True)
        ids = idec[(idec.route==f"{c}_{p}")&(idec.risk=="BACKGROUND")&(idec.policy=="SQ")].sort_values("year").reset_index(drop=True)
        for i in range(30):
            rows.append(dict(path=lab, policy=pol, year=2026+i, capital_open=x.capital_open[i], capital_close=x.capital_close[i],
                formation=x.formation[i], depreciation=x.depreciation[i], net_formation=x.formation[i]-x.depreciation[i],
                ordinary_wanted=x.ordinary_wanted[i], ordinary_funding_cap=x.ordinary_funding_cap[i], ordinary_authorized=x.ordinary_authorized[i],
                policy_net_orders=x.policy_net_orders[i], delivery_ratio=x.delivery_ratio[i], investment_unfilled=x.investment_unfilled[i],
                allocation_transfer=x.allocation_transfer[i], uniform_formation=x.uniform_formation[i],
                capital_sufficiency=idc.capital_sufficiency[i], expansion_addition=idc.expansion_addition[i], maintenance_uplift=idc.maintenance_uplift[i],
                ordinary_frame=idc.ordinary_frame[i], utilization=idc.utilization[i],
                d_capital_close_vs_SQ=x.capital_close[i]-s.capital_close[i], d_formation_vs_SQ=x.formation[i]-s.formation[i],
                d_depreciation_vs_SQ=x.depreciation[i]-s.depreciation[i], d_policy_net_orders_vs_SQ=x.policy_net_orders[i]-s.policy_net_orders[i],
                d_ordinary_wanted_vs_SQ=x.ordinary_wanted[i]-s.ordinary_wanted[i], d_ordinary_authorized_vs_SQ=x.ordinary_authorized[i]-s.ordinary_authorized[i]))
R5 = pd.DataFrame(rows); R5.to_csv(OUT/"Capital_Chain.csv", index=False)
# capital stock identity: close(t)=open(t)-dep-damage+formation+repair  (BACKGROUND damage=repair=0)
cc = inv[inv.risk_case=="BACKGROUND"]
res = (cc.capital_close-(cc.capital_open-cc.depreciation-cc.damage+cc.formation+cc.repair)).abs().max()
chk("capital stock identity (BACKGROUND, 270 rows)", res<1e-6, f"{res:.2e}")
res2 = (cc.groupby(["condition","path","policy"]).apply(lambda g: (g.capital_open.values[1:]-g.capital_close.values[:-1]), include_groups=False)).apply(lambda v: np.abs(v).max()).max()
chk("capital_open(t)=capital_close(t-1)", res2<1e-6, f"{res2:.2e}")

# ---------- R6 demand components / GDP accounting with residual ----------
rows = []
for c, p, lab in PATHS:
    n = {pol: nat(c, p) for pol in [0]}
    N = nat(c, p)
    for pol in POL:
        x = sel(ann, c, p, "BACKGROUND", pol); m = N[N.policy==pol].sort_values("year").reset_index(drop=True)
        s = sel(ann, c, p, "BACKGROUND", "SQ"); ms = N[N.policy=="SQ"].sort_values("year").reset_index(drop=True)
        for i in range(30):
            cons, invs = x.consumption_real_trn[i], x.investment_real_trn[i]
            rows.append(dict(path=lab, policy=pol, year=2026+i, real_gdp=x.real_gdp_trn[i], desired=x.desired_real_trn[i], capacity=x.supply_potential_real_trn[i],
                consumption_real=cons, investment_real=invs, other_residual_gdp_minus_C_minus_I=x.real_gdp_trn[i]-cons-invs,
                desired_minus_gdp=x.desired_real_trn[i]-x.real_gdp_trn[i], legacy_demand_core=m.b5_b10_legacy_demand_core[i],
                b125_target=m.b5_b125_target[i], b125_increment=m.b5_b125_increment[i], b125_policy_cash=m.b5_b125_policy_cash[i], b125_feedback=m.b5_b125_feedback[i],
                b125_utilization=m.b5_b125_utilization[i], b125_income_main_delta=m.b5_b125_income_main_delta[i],
                b126_consumption=m.b5_b126_consumption[i], b126_policy_cash=m.b5_b126_policy_cash[i], b126_extra_private_investment=m.b5_b126_extra_private_investment[i],
                b126_extra_public_investment=m.b5_b126_extra_public_investment[i], b126_education=m.b5_b126_education[i], b126_service=m.b5_b126_service[i],
                b126_supply_absorption=m.b5_b126_supply_absorption[i], b126_extra_government_purchases=m.b5_b126_extra_government_purchases[i],
                d_desired_vs_SQ=x.desired_real_trn[i]-s.desired_real_trn[i], d_consumption_vs_SQ=cons-s.consumption_real_trn[i], d_investment_vs_SQ=invs-s.investment_real_trn[i],
                d_gdp_vs_SQ=x.real_gdp_trn[i]-s.real_gdp_trn[i], d_capacity_vs_SQ=x.supply_potential_real_trn[i]-s.supply_potential_real_trn[i]))
R6 = pd.DataFrame(rows); R6.to_csv(OUT/"Demand_Components.csv", index=False)

# pass-through of policy demand differences to GDP in supply-bound years
rows = []
for c, p, lab in PATHS:
    for pol in ("F","N3"):
        x = R6[(R6.path==lab)&(R6.policy==pol)&(R6.year>2026)]
        sb = ann[(ann.condition==c)&(ann.path==p)&(ann.risk_case=="BACKGROUND")&(ann.policy==pol)].sort_values("year")
        sbq = ann[(ann.condition==c)&(ann.path==p)&(ann.risk_case=="BACKGROUND")&(ann.policy=="SQ")].sort_values("year")
        both = [int(y) for y, a, b in zip(sb.year, sb.binding, sbq.binding) if a=="SUPPLY" and b=="SUPPLY" and y>2026]
        z = x[x.year.isin(both)]
        rows.append(dict(path=lab, policy=pol, n_years_both_supply_bound=len(z), sum_abs_d_desired=z.d_desired_vs_SQ.abs().sum(), sum_abs_d_gdp=z.d_gdp_vs_SQ.abs().sum(),
            ratio_sum_abs_dgdp_over_ddesired=(z.d_gdp_vs_SQ.abs().sum()/z.d_desired_vs_SQ.abs().sum() if len(z) else np.nan),
            sum_d_desired=z.d_desired_vs_SQ.sum(), sum_d_gdp=z.d_gdp_vs_SQ.sum(), sum_d_capacity=z.d_capacity_vs_SQ.sum(),
            corr_d_gdp_d_desired=(np.corrcoef(z.d_gdp_vs_SQ, z.d_desired_vs_SQ)[0,1] if len(z)>2 else np.nan),
            corr_d_gdp_d_capacity=(np.corrcoef(z.d_gdp_vs_SQ, z.d_capacity_vs_SQ)[0,1] if len(z)>2 else np.nan)))
pd.DataFrame(rows).to_csv(OUT/"PassThrough_Supply_Bound.csv", index=False)

# ---------- R7 money flow (nominal) ----------
cols = ["household_resource_nominal_trn","consumption_tax","income_tax","corporate_tax","other_tax","social_contributions","tax_revenue_trn","gg_pb","pb","net_interest",
        "central_debt","central_interest_paid","central_net_issuance","gross_issuance","ordinary_room_nominal","central_uncovered_need","room_frame","wage_lag",
        "b5_wage_bill","b5_employer_contribution","b5_household_contribution","b5_gross_resource","b5_real_wage_proxy_man","b5_nominal_wage_proxy_man"]
rows = []
for c, p, lab in PATHS:
    N = nat(c, p); NF = natf(c, p)
    for pol in POL:
        m = N[N.policy==pol].sort_values("year").reset_index(drop=True)
        for i in range(30):
            d = dict(path=lab, policy=pol, year=2026+i, nominal_gdp=m.nominal_gdp_trn[i])
            for k in cols:
                d[k] = m[k][i] if k in m.columns else np.nan
            rows.append(d)
R7 = pd.DataFrame(rows)
R7["tax_over_nominal_gdp"] = R7.tax_revenue_trn/R7.nominal_gdp
R7["debt_over_nominal_gdp"] = R7.central_debt/R7.nominal_gdp
R7.to_csv(OUT/"Money_Flow_Annual.csv", index=False)
# tax revenue identity (four taxes) -- static check, tolerance declared
sumt = R7.consumption_tax+R7.income_tax+R7.corporate_tax+R7.other_tax
rel = ((sumt-R7.tax_revenue_trn).abs()/R7.tax_revenue_trn.abs()).max()
chk("tax_revenue = consumption+income+corporate+other (rel)", rel<1e-6, f"{rel:.2e} (reported; INFO if >1e-6)")

summ = []
for (lab, pol), g in R7.groupby(["path","policy"]):
    s = R7[(R7.path==lab)&(R7.policy=="SQ")]
    summ.append(dict(path=lab, policy=pol, cum_tax_revenue_30y=g.tax_revenue_trn.sum(), cum_consumption_tax=g.consumption_tax.sum(), cum_income_tax=g.income_tax.sum(),
        cum_corporate_tax=g.corporate_tax.sum(), cum_social_contrib=g.social_contributions.sum(), cum_pb=g.pb.sum(), cum_net_interest=g.net_interest.sum(),
        debt_2055=g.central_debt.iloc[-1], debt_gdp_2055=g.debt_over_nominal_gdp.iloc[-1], tax_gdp_2035=g[g.year==2035].tax_over_nominal_gdp.iloc[0], tax_gdp_2055=g.tax_over_nominal_gdp.iloc[-1],
        d_cum_tax_vs_SQ=g.tax_revenue_trn.sum()-s.tax_revenue_trn.sum(), d_cum_pb_vs_SQ=g.pb.sum()-s.pb.sum(), d_debt_2055_vs_SQ=g.central_debt.iloc[-1]-s.central_debt.iloc[-1]))
pd.DataFrame(summ).to_csv(OUT/"Money_Flow_Summary.csv", index=False)

# F VAT mechanism (BASE scenario, BACKGROUND)
v = vat[(vat.scenario=="BASE")&(vat.risk_case=="BACKGROUND")&(vat.policy=="F")]
v.to_csv(OUT/"F_VAT_Mechanism_Annual.csv", index=False)
# household bridge summary (B12-5 consumption path) all policies
hh = R6[["path","policy","year","legacy_demand_core","b125_target","b125_increment","b125_policy_cash","b125_feedback","b125_utilization","b125_income_main_delta",
         "b126_consumption","b126_policy_cash","b126_extra_private_investment","b126_extra_public_investment","b126_education","b126_service","b126_supply_absorption","b126_extra_government_purchases"]]
hh.to_csv(OUT/"Household_Consumption_Bridge.csv", index=False)

# ---------- R8 supplement: crisis risks (OFF) curve indicators; ON is NOT mixed ----------
rows = []
for c, p, lab in PATHS:
    for risk in ("TAIWAN","NANKAI","COMPOUND"):
        g = {pol: sel(ann, c, p, risk, pol).real_gdp_trn.values for pol in POL}
        for pol in ("F","N3"):
            d = ind(g["SQ"], g[pol], lab, f"{pol} vs SQ"); d["risk_case"]=risk; rows.append(d)
pd.DataFrame(rows).to_csv(OUT/"Supplement_Crisis_OFF_Curve_Indicators.csv", index=False)

# ---------- Heterogeneity of the SQ/F pair: when does F-SQ gap arise? ----------
rows = []
for c, p, lab in PATHS:
    d = R4[(R4.path==lab)&(R4.policy=="F")].set_index("year")
    cum = d.real_gdp_diff_trn
    first_year_abs_gt1 = next((int(y) for y, v in cum.items() if abs(v) > 1.0), None)
    rows.append(dict(path=lab, first_year_abs_gdp_diff_gt_1trn=first_year_abs_gt1, gdp_diff_2030=cum[2030], gdp_diff_2035=cum[2035], gdp_diff_2040=cum[2040], gdp_diff_2045=cum[2045], gdp_diff_2050=cum[2050], gdp_diff_2055=cum[2055],
        share_capital_part_2055=d.part_capital[2055]/d.dln_capacity[2055] if d.dln_capacity[2055] else np.nan,
        share_labor_part_2055=d.part_labor[2055]/d.dln_capacity[2055] if d.dln_capacity[2055] else np.nan,
        share_tech_part_2055=d.part_technology_disruption[2055]/d.dln_capacity[2055] if d.dln_capacity[2055] else np.nan))
pd.DataFrame(rows).to_csv(OUT/"F_vs_SQ_Gap_Timing.csv", index=False)


# ---------- R9 tax elasticity (implied) and 30% monitoring indicator (SQ text 8.x / N3 4.5: a re-examination trigger, not a cap) ----------
rows = []
for (lab, pol), g in R7.groupby(["path","policy"]):
    g = g.sort_values("year")
    el = np.log(g.tax_revenue_trn.iloc[-1]/g.tax_revenue_trn.iloc[0])/np.log(g.nominal_gdp.iloc[-1]/g.nominal_gdp.iloc[0])
    over = g[g.tax_over_nominal_gdp>=0.30]
    rows.append(dict(path=lab, policy=pol, implied_tax_elasticity_2026_2055=el, tax_gdp_2026=g.tax_over_nominal_gdp.iloc[0], tax_gdp_max=g.tax_over_nominal_gdp.max(),
        tax_gdp_2055=g.tax_over_nominal_gdp.iloc[-1], first_year_tax_gdp_ge_30pct=(int(over.year.iloc[0]) if len(over) else None), years_tax_gdp_ge_30pct=len(over),
        social_contrib_gdp_2026=(g.social_contributions/g.nominal_gdp).iloc[0], social_contrib_gdp_2055=(g.social_contributions/g.nominal_gdp).iloc[-1]))
pd.DataFrame(rows).to_csv(OUT/"Tax_Elasticity_and_30pct_Monitor.csv", index=False)


# ---------- R10 exact accounting split of the capital-stock gap vs SQ (not a causal attribution) ----------
# Identities used (checked below on all 270 BACKGROUND rows): available_orders = max(0, ordinary_authorized + policy_net_orders - displaced);
# formation = available_orders x delivery_ratio + allocation_transfer  (allocation_transfer = B113 renewal-priority reallocation term).
rows = []
for c, p, lab in PATHS:
    I = {pol: sel(inv, c, p, "BACKGROUND", pol) for pol in POL}
    for pol in POL:
        x = I[pol]
        av = np.maximum(0., x.ordinary_authorized + x.policy_net_orders - x.displaced) if "displaced" in x else np.maximum(0., x.ordinary_authorized + x.policy_net_orders)
        r1 = np.abs(x.available_orders.values[1:] - av.values[1:]).max()
        r2 = np.abs(x.formation.values[1:] - (x.available_orders*x.delivery_ratio + x.allocation_transfer).values[1:]).max()
        chk(f"available_orders identity {lab} {pol}", r1 < 1e-6, f"{r1:.2e}")
        chk(f"formation = available x delivery + allocation_transfer {lab} {pol}", r2 < 1e-6, f"{r2:.2e}")
    s_ = I["SQ"]
    for pol in ("F","N3"):
        x = I[pol]
        T = slice(1, 30)
        d_auth = ((x.ordinary_authorized - s_.ordinary_authorized)*s_.delivery_ratio).values[T].sum()
        d_pol = ((x.policy_net_orders - s_.policy_net_orders)*s_.delivery_ratio).values[T].sum()
        d_fill = (x.available_orders*(x.delivery_ratio - s_.delivery_ratio)).values[T].sum()
        d_alloc = (x.allocation_transfer - s_.allocation_transfer).values[T].sum()
        d_form = (x.formation - s_.formation).values[T].sum()
        d_dep = (x.depreciation - s_.depreciation).values[T].sum()
        dK = x.capital_close.iloc[-1]-s_.capital_close.iloc[-1]
        rows.append(dict(path=lab, policy=pol, sum_dformation_2027_2055=d_form, part_ordinary_authorized=d_auth, part_policy_net_orders=d_pol,
            part_delivery_ratio=d_fill, part_allocation_transfer=d_alloc, parts_minus_dformation=d_auth+d_pol+d_fill+d_alloc-d_form,
            sum_ddepreciation=d_dep, dK_close_2055=dK, closure_check=(d_form-d_dep)-dK))
R10 = pd.DataFrame(rows); R10.to_csv(OUT/"Capital_Gap_Accounting_vs_SQ.csv", index=False)
chk("capital gap closure: sum(dform)-sum(ddep)=dK_close_2055", R10.closure_check.abs().max() < 1e-6, f"{R10.closure_check.abs().max():.2e}")
chk("formation split closes (4 parts = dformation)", R10.parts_minus_dformation.abs().max() < 1e-6, f"{R10.parts_minus_dformation.abs().max():.2e}")

pd.DataFrame(log).to_csv(OUT/"Static_Checks.csv", index=False)
print(pd.DataFrame(log).to_string())
