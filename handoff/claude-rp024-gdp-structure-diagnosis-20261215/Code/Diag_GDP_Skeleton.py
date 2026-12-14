"""SPE RP-024 GDP skeleton diagnostic (read-only aggregation of fixed outputs; NO model re-execution).

Inputs (all fixed, hashed in Inputs.json):
  Annual_BASE.csv   B3 BASE annual output (a2a1e595.../handoff/rp024-b3-integration-20261215)
  Trace_FACILITY.csv  B3 FACILITY native trace (used ONLY for F's core real GDP 'coreY'; core does not depend on the facility ledger)
  M20 SQ common trace JSON (6ffd83bb.../chatgpt-common-labor-national-statistics-connection-20261123/BASE_SQ_UNCHANGED) for labor / population series

Fixed model relations used (source lines in Report.md):
  coreY_t   = 580 * NLF_t * (L_t/L_0)**0.65            (Resolved runtime l.199, labor_response=0.65)
  capacity  = coreY*(1+slack) + supply ; slack=0.02 ; supply = capital_yield*(1-dep)*K_prev (+H term, H=0) = 0.095*K_prev
  desired   = coreY + 0.5*supply + D                    (D = C + I + education + service terms)
  Y         = min(desired, capacity) ; unmet = desired - Y
  SQ demand term D_SQ is reproduced from the C4.1 common household-resource correction (C4.1 Run.py l.86-88, 'adjustment'):
      adj_t = share*coreN_t*(origin_t**(alpha-1)-1), origin_t=(coreY_t/L_t)/(coreY_0/L_0), alpha=0.5, share=0.6
      feedback_t = income_feedback*gap_{t-1}*coreD_t (gap = Y-coreY), income_feedback=0.08
      Ctarget_t = domestic_share*generic_mpc*(adj_t + feedback_t)/coreD_t, C_t=(1-lam)*C_{t-1}+lam*Ctarget_t, lam=0.6
Usage: python3 -I Diag_GDP_Skeleton.py IN_DIR OUT_DIR
"""
import csv, json, math, sys, hashlib
from pathlib import Path

IN, OUT = Path(sys.argv[1]), Path(sys.argv[2])
YEARS = list(range(2026, 2056))
PATHS = [("C", "NEGATIVE_M05"), ("C", "BASE_1PCT"), ("A", "NEGATIVE_M05")]
GROWTH = {"NEGATIVE_M05": -0.005, "BASE_1PCT": 0.01}
SLACK, ALPHA_L, SHARE, ALPHA_W, FB, LAM, DOM, MPC, KY = 0.02, 0.65, 0.6, 0.5, 0.08, 0.6, 0.8, 0.72, 0.095
EVENTS_BG = [(y, 0.01) for y in range(2029, 2056, 3)] + [(y, 0.005) for y in range(2028, 2056, 2)]  # disaster, climate (BACKGROUND)


def fl(x):
    return float(x) if x not in ("", None) else None


annual = list(csv.DictReader(open(IN / "Annual_BASE.csv")))
trace = list(csv.DictReader(open(IN / "Trace_FACILITY.csv")))
ctr = json.load(open(IN / "M20_SQ_Common_Trace_BASE_SQ_REPLAY.json"))["years"]
LAB = [r["labor"] for r in ctr]
POP = [r["population"] for r in ctr]
WAP = [r["working_age_population"] for r in ctr]


def series(c, p, pol, risk="BACKGROUND"):
    rows = [r for r in annual if r["condition"] == c and r["path"] == p and r["risk_case"] == risk and r["policy"] == pol]
    rows.sort(key=lambda r: int(r["year"]))
    assert len(rows) == 30, (c, p, pol, len(rows))
    return rows


def ftrace(c, p):
    rows = [r for r in trace if r["condition"] == c and r["path"] == p and r["risk_case"] == "BACKGROUND" and r["policy"] == "F"]
    rows.sort(key=lambda r: int(r["year"]))
    assert len(rows) == 30
    return rows


checks = {}
sk_rows, cagr_rows, diff_rows = [], [], []

for c, p in PATHS:
    key = f"{c}/{p}"
    S = {pol: series(c, p, pol) for pol in ("SQ", "F", "N3")}
    cap = {pol: [fl(r["supply_potential_real_trn"]) for r in S[pol]] for pol in S}
    Y = {pol: [fl(r["real_gdp_trn"]) for r in S[pol]] for pol in S}
    des = {pol: [fl(r["desired_real_trn"]) for r in S[pol]] for pol in S}
    unm = {pol: [fl(r["unmet_demand_real_trn"]) for r in S[pol]] for pol in S}
    Kpol = {pol: [fl(r["capital_policy_stock_real_trn"]) for r in S[pol]] for pol in S}
    defl = [fl(r["implicit_gdp_deflator"]) for r in S["SQ"]]
    core_sq = [v / (1 + SLACK) for v in cap["SQ"]]  # SQ K=0 => supply=0
    core_f = [fl(r["coreY"]) for r in ftrace(c, p)]
    core = {"SQ": core_sq, "F": core_f, "N3": core_sq}  # N3 core == SQ core (audit 12-03: 240/240 rows zero difference) -> verified below via supply identity
    sup = {pol: [cap[pol][i] - (1 + SLACK) * core[pol][i] for i in range(30)] for pol in S}
    D = {pol: [des[pol][i] - core[pol][i] - 0.5 * sup[pol][i] for i in range(30)] for pol in S}

    # --- identity checks
    chk = {}
    chk["Y_eq_min_desired_cap_maxabs"] = max(abs(Y[pol][i] - min(des[pol][i], cap[pol][i])) for pol in S for i in range(30))
    chk["unmet_eq_desired_minus_Y_maxabs"] = max(abs(unm[pol][i] - (des[pol][i] - Y[pol][i])) for pol in S for i in range(30))
    for pol in ("F", "N3"):
        pred = [0.0] + [KY * Kpol[pol][i - 1] for i in range(1, 30)]
        chk[f"supply_derived_vs_0.095*Kprev_maxabs_{pol}"] = max(abs(sup[pol][i] - pred[i]) for i in range(30))
    chk["supply_SQ_zero_maxabs"] = max(abs(v) for v in sup["SQ"])
    # labor implied by SQ core vs fixed M20 trace labor, through NLF model
    gm = GROWTH[p]
    nlf_der = [core_sq[i] / (580.0 * (LAB[i] / LAB[0]) ** ALPHA_L) for i in range(30)]
    if c == "C":
        fac = []
        for y in YEARS:
            f = 1.0
            for s, v in EVENTS_BG:
                if s == y:
                    f *= 1 - v
            fac.append(f)
        nlf_mod = [(1 + gm) ** i * fac[i] for i in range(30)]
        chk["NLF_derived_vs_model_maxabs(C: (1+g)^i*riskfactor)"] = max(abs(nlf_der[i] - nlf_mod[i]) for i in range(30))
    else:
        # A: permanent risk, NLF_i = prod(1+g-risk_k). risk_k = disaster/climate background (oil term not applied after 2026 baseline)
        nlf_mod = [1.0]
        for i in range(1, 30):
            y = YEARS[i]
            rk = sum(v for s, v in EVENTS_BG if s == y)
            nlf_mod.append(nlf_mod[-1] * (1 + gm - rk))
        chk["NLF_derived_vs_model_maxabs(A: prod(1+g-risk))"] = max(abs(nlf_der[i] - nlf_mod[i]) for i in range(30))

    # --- SQ demand-term reproduction
    Cst, gap_prev, sim = 0.0, 0.0, []
    for i in range(30):
        if i:
            o = (core_sq[i] / LAB[i]) / (core_sq[0] / LAB[0])
            adj_real = SHARE * core_sq[i] * (o ** (ALPHA_W - 1) - 1)  # = adj_nominal / coreD (C mode coreN = coreY*coreD)
            ct = DOM * MPC * (adj_real + FB * gap_prev)
            Cst = (1 - LAM) * Cst + LAM * ct
        sim.append(Cst)
        gap_prev = Y["SQ"][i] - core_sq[i]
    act = D["SQ"]
    chk["SQ_D_reproduction_maxabs(demand-bound years; A: Y<=cap years excluded none, compared on desired-core)"] = max(abs(sim[i] - act[i]) for i in range(30))
    checks[key] = chk

    for i, y in enumerate(YEARS):
        o_pop = POP[i] / POP[0]
        sk_rows.append(dict(
            condition=c, path=p, year=y, population=POP[i], working_age_population=WAP[i], labor_effective=LAB[i],
            labor_index=LAB[i] / LAB[0], labor_per_population_index=(LAB[i] / POP[i]) / (LAB[0] / POP[0]),
            nonlabor_factor_derived=nlf_der[i], nonlabor_factor_model=nlf_mod[i],
            core_real_SQ=core_sq[i], core_labor_part_index=(LAB[i] / LAB[0]) ** ALPHA_L,
            real_gdp_SQ=Y["SQ"][i], desired_SQ=des["SQ"][i], capacity_SQ=cap["SQ"][i], headroom_SQ=cap["SQ"][i] - des["SQ"][i],
            demand_term_D_SQ=act[i], demand_term_reproduced=sim[i], demand_term_reproduction_diff=sim[i] - act[i],
            deflator=defl[i], nominal_gdp_SQ=fl(S["SQ"][i]["nominal_gdp_trn"]),
            social_contributions_nominal=fl(S["SQ"][i]["social_contributions"]),
            household_resource_nominal_SQ=fl(S["SQ"][i]["household_resource_nominal_trn"]),
            tax_ratio_pct_SQ=fl(S["SQ"][i]["tax_ratio_pct"])))
    # --- CAGR decomposition (log contributions, additive) for each policy
    n = 29
    for pol in ("SQ", "F", "N3"):
        lnY = math.log(Y[pol][29] / Y[pol][0])
        ln_path = n * math.log(1 + gm)
        ln_nlf = math.log(nlf_der[29])
        ln_pop = ALPHA_L * math.log(POP[29] / POP[0])
        ln_lpp = ALPHA_L * math.log((LAB[29] / POP[29]) / (LAB[0] / POP[0]))
        ln_edu_labor = ALPHA_L * 0.0
        # policy core difference vs SQ core (education effective labor in F): ln(core_p/core_SQ)
        ln_corediff = math.log(core[pol][29] / core_sq[29])
        ln_incr = math.log(Y[pol][29] / core[pol][29])  # demand + supply-absorption - unmet increment over the policy's own core
        cagr_rows.append(dict(
            condition=c, path=p, policy=pol, years=n,
            real_gdp_2026=Y[pol][0], real_gdp_2055=Y[pol][29],
            real_cagr_discrete_pct=((Y[pol][29] / Y[pol][0]) ** (1 / n) - 1) * 100,
            real_cagr_log_pct=lnY / n * 100,
            c1_nonlabor_path_name_pct=ln_path / n * 100,
            c2_nonlabor_risk_residual_pct=(ln_nlf - ln_path) / n * 100,
            c3_labor_population_pct=ln_pop / n * 100,
            c4_labor_per_population_pct=ln_lpp / n * 100,
            c5_policy_core_labor_diff_pct=ln_corediff / n * 100,
            c6_demand_supply_increment_pct=ln_incr / n * 100,
            sum_c1_to_c6_pct=(ln_path + (ln_nlf - ln_path) + ln_pop + ln_lpp + ln_corediff + ln_incr) / n * 100,
            nominal_cagr_discrete_pct=((fl(S[pol][29]["nominal_gdp_trn"]) / fl(S[pol][0]["nominal_gdp_trn"])) ** (1 / n) - 1) * 100,
            deflator_cagr_discrete_pct=((fl(S[pol][29]["implicit_gdp_deflator"]) / fl(S[pol][0]["implicit_gdp_deflator"])) ** (1 / n) - 1) * 100))
    # --- policy difference decomposition vs SQ
    for pol in ("F", "N3"):
        for i, y in enumerate(YEARS):
            d_core = core[pol][i] - core_sq[i]
            d_sup = 0.5 * (sup[pol][i] - sup["SQ"][i])
            d_D = D[pol][i] - D["SQ"][i]
            d_unm = -(unm[pol][i] - unm["SQ"][i])
            dY = Y[pol][i] - Y["SQ"][i]
            diff_rows.append(dict(
                condition=c, path=p, policy=pol, year=y, dY_vs_SQ=dY,
                d_core_labor=d_core, d_supply_absorbed=d_sup, d_demand_term=d_D, d_unmet=d_unm,
                recon_residual=dY - (d_core + d_sup + d_D + d_unm),
                supply_binding=int(des[pol][i] > cap[pol][i] + 1e-9), headroom=cap[pol][i] - des[pol][i],
                dY_pct_of_SQ=dY / Y["SQ"][i] * 100))
    chk["policy_diff_recon_maxabs"] = max(abs(r["recon_residual"]) for r in diff_rows if r["condition"] == c and r["path"] == p)


def write(name, rows):
    with open(OUT / name, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, list(rows[0].keys()), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


OUT.mkdir(parents=True, exist_ok=True)
write("GDP_Skeleton_SQ_Annual.csv", sk_rows)
write("GDP_CAGR_Decomposition.csv", cagr_rows)
write("GDP_Policy_Difference_Annual.csv", diff_rows)
json.dump(checks, open(OUT / "Checks.json", "w"), ensure_ascii=False, indent=1, sort_keys=True)
for k, v in checks.items():
    print(k)
    for a, b in v.items():
        print("  ", a, f"{b:.3e}")
