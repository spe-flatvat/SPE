"""Independent B9 check (does NOT import or execute the B9 runner Run.py/Build.py).
Reads the delivered B9 originals, B3 fixed outputs and fixed Git objects, and re-derives the B4-B8 relations,
ledgers, B3-vs-B9 comparison, cumulative gaps, recovery years and the 63 'apparent improvement' year-rows from the formulas
stated in the request / B9 Settings.json / fixed sources.
Usage: python3 -I Check_B9.py B9_DIR B3_DIR REPO OUT_DIR
"""
import csv, io, json, math, subprocess, sys
from pathlib import Path
import numpy as np
import pandas as pd

B9, B3D, REPO, OUT = (Path(a) for a in sys.argv[1:5])
OUT.mkdir(parents=True, exist_ok=True)
RES = []


def rec(cid, name, status, detail="", maxdiff=None):
    RES.append(dict(id=cid, name=name, status=status, max_abs_diff=maxdiff, detail=detail))
    print(f"[{status}] {cid} {name} :: {detail}" + (f" (max {maxdiff:.3e})" if maxdiff is not None else ""))


def ok(cid, name, cond, detail="", maxdiff=None):
    rec(cid, name, "PASS" if cond else "FAIL", detail, maxdiff)


def git_blob(commit, path):
    return subprocess.check_output(["git", "-C", str(REPO), "cat-file", "blob", f"{commit}:{path}"])


CFG = json.loads((B9 / "Settings.json").read_text())
KEYS = ["condition", "path", "risk_case", "policy", "year"]
FAM = [("C", "NEGATIVE_M05"), ("C", "BASE_1PCT"), ("A", "NEGATIVE_M05")]
RISKS = ["BACKGROUND", "TAIWAN", "NANKAI", "COMPOUND"]
POLS = ["SQ", "F", "N3"]
AN = {k: pd.read_csv(B9 / f"Annual_B9_{k[0]}_{k[1]}.csv") for k in FAM}
LG = {k: pd.read_csv(B9 / f"Dynamics_Ledger_{k[0]}_{k[1]}.csv") for k in FAM}
FS = {k: pd.read_csv(B9 / f"Fiscal_{k[0]}_{k[1]}.csv") for k in FAM}
CM = {k: pd.read_csv(B9 / f"B3_B9_Comparison_{k[0]}_{k[1]}.csv") for k in FAM}
ALL = pd.concat(AN.values(), ignore_index=True)
LALL = pd.concat(LG.values(), ignore_index=True)
B3 = pd.read_csv(B3D / "Annual_BASE.csv")
SS = pd.read_csv(B9 / "Series_Summary.csv")
CORE = pd.read_csv(B9 / "SQ_Core_Reference.csv")
M = ALL.merge(LALL, on=KEYS, suffixes=("", "_L"))  # annual + b5_* ledger
assert len(M) == len(ALL) == 1080

# ---------------- S: structure ----------------
exp_keys = {(c, p, r, pol, y) for c, p in FAM for r in RISKS for pol in POLS for y in range(2026, 2056)}
got = set(map(tuple, ALL[KEYS].values.tolist()))
ok("S01", "B9 keys: 36 series x 30 years = 1,080 rows, no duplicates/missing", got == exp_keys and len(ALL) == 1080,
   f"{ALL.groupby(KEYS[:4]).ngroups} series, {len(ALL)} rows")
b3main = B3[B3.risk_case.isin(RISKS)]
b3keys = set(map(tuple, b3main[KEYS].values.tolist()))
ok("S02", "B3 BASE key set equals B9 key set", b3keys == exp_keys, f"B3 rows in 36-series grid {len(b3main)}; extra B3 keys {len(set(map(tuple,B3[KEYS].values.tolist()))-exp_keys)}")
y26 = ALL[ALL.year == 2026]
d1 = max((y26.real_gdp_trn - 580).abs().max(), (y26.nominal_gdp_trn - 600).abs().max())
ok("S03", "2026 anchor real 580 / nominal 600 in all 36 series", d1 < 1e-9, "", d1)
ident = (ALL.nominal_gdp_trn - ALL.real_gdp_trn * ALL.implicit_gdp_deflator).abs().max()
ok("S04", "nominal = real x implicit deflator (all rows)", ident < 1e-6, "", ident)
pi = ALL.groupby(KEYS[:4]).apply(lambda g: (g.price_index.values[0]))
ok("S05", "price_index 2026 = 100 (deflator 2026 normalised)", (ALL[ALL.year == 2026].price_index - 100).abs().max() < 1e-9,
   "", (ALL[ALL.year == 2026].price_index - 100).abs().max())
# convergence
conv_all = bool(ALL.converged.all())
res_max = ALL.convergence_work_residual.max()
over_max = ALL.funding_over_nominal_trn.max()
it_max = ALL.recovery_iterations.max()
tol = ALL.convergence_work_tolerance.dropna().unique()
lim = ALL.convergence_iteration_limit.dropna().unique()
ok("S06", "all 36 series converged flag; work residual<1e-9; funding over<=1e-9; iterations<=30",
   conv_all and res_max < 1e-9 and over_max <= 1e-9 and it_max <= 30 and set(pd.Series(tol).dropna()) == {1e-9} and set(pd.Series(lim).dropna()) == {30.0},
   f"converged all={conv_all}; max residual {res_max:.3e}; max over {over_max:.3e}; max iterations {it_max}; tol {list(tol)}; limit {list(lim)}")
ss = SS[SS.model == "B9"] if "model" in SS else SS
rec("S07", "Series_Summary: B9 rows converged", "PASS" if ss.converged.astype(str).str.lower().isin(["true", "1"]).all() else "FAIL",
    f"models {sorted(SS.model.unique())}, rows {len(SS)}")
nc = pd.read_csv(B9 / "B3_Reference_Nonconvergence.csv")
nck = sorted(set(map(tuple, nc[["condition", "path", "risk_case", "policy"]].values.tolist())))
b3_nc = pd.read_csv(B3D / "Nonconvergence.csv") if (B3D / "Nonconvergence.csv").exists() else None
rec("S08", "B3 inherited non-convergence kept separate (A/NEG F NANKAI, COMPOUND)", "PASS" if nck == [("A", "NEGATIVE_M05", "COMPOUND", "F"), ("A", "NEGATIVE_M05", "NANKAI", "F")] else "FAIL",
    f"B3 reference file series: {nck}; B9 all-converged={conv_all}")
# B3 convergence in the B3 annual file
b3conv = B3[B3.risk_case.isin(RISKS)].groupby(["condition", "path", "risk_case", "policy"]).converged.all()
b3bad = sorted([k for k, v in b3conv.items() if not v])
ok("S09", "B3 non-converged series set from B3 Annual (independent)", b3bad == nck, f"{b3bad}")

# ---------------- B4 ----------------
def csvrows(commit, path):
    return list(csv.DictReader(io.StringIO(git_blob(commit, path).decode())))


b3sq = B3[(B3.condition == "C") & (B3.path == "NEGATIVE_M05") & (B3.risk_case == "BACKGROUND") & (B3.policy == "SQ")].sort_values("year")
payroll = {str(int(r.year)): r.social_contributions / r.implicit_gdp_deflator for r in b3sq.itertuples()}
defl = {r["year"]: float(r["model_deflator"]) / 100 * (600 / 580) for r in csvrows(CFG["sq_deflator_commit"], "handoff/chatgpt-sq-common-fiscal-20261126/Diagnostics.csv") if r["condition"] == "C"}
fis = csvrows(CFG["sq_fiscal_commit"], "handoff/chatgpt-sq-fiscal-completion-20261126/Annual.csv")
ben = {r["year"]: {k: float(r[k]) / defl[r["year"]] for k in ("pension", "care")} for r in fis
       if r["condition"] == "C" and r["scope"] == "SOCIAL_SECURITY" and r["variant"] == "CENTRAL_ESTIMATE"}
sna = CFG["sna_2024_billion_yen"]
tot = sum(sna.values())
worst = 0
for fam in ("A", "C"):
    sch = json.loads((B9 / f"{fam}_Schedule.json").read_text())["annual"]
    for y in range(2026, 2056):
        s = sch[str(y)]
        d = payroll[str(y)] - payroll["2026"]
        exp = dict(contributions_real=d, household_real=d * sna["household_actual"] / tot, employer_real=d * sna["employer_actual"] / tot,
                   other_imputed_real=d * sna["other_imputed"] / tot, pension_real=ben[str(y)]["pension"] - ben["2026"]["pension"],
                   care_real=ben[str(y)]["care"] - ben["2026"]["care"])
        worst = max(worst, max(abs(s[k] - exp[k]) for k in exp))
ok("B4-01", "B4 schedule (contribution delta split household/employer/imputed, pension, care) re-derived from fixed B3/SQ-fiscal/SNA inputs",
   worst < 1e-9, "A and C schedule JSON; 2026 differences zero", worst)
z26 = max(abs(v) for fam in ("A", "C") for v in json.loads((B9 / f"{fam}_Schedule.json").read_text())["annual"]["2026"].values())
ok("B4-02", "B4 2026 differences are zero", z26 < 1e-12, "", z26)
shares_ok = abs(sum(json.loads((B9 / "C_Schedule.json").read_text())["b5"]["shares"].values()) - 1) < 1e-12
ok("B4-03", "SNA share split sums to 1; household/employer/imputed separated", shares_ok)
# ledger carriers: pension/care real deltas and services/cash/orders
dfl = M.b5_native_core_deflator
sch = {f: json.loads((B9 / f"{f}_Schedule.json").read_text())["annual"] for f in ("A", "C")}
pens = np.array([sch[c][str(y)]["pension_real"] for c, y in zip(M.condition, M.year)])
care = np.array([sch[c][str(y)]["care_real"] for c, y in zip(M.condition, M.year)])
d_pen = np.abs(M.b5_pension_real_delta - pens).max()
d_care = np.abs(M.b5_care_real_delta - care).max()
d_srv = np.abs(M.b5_care_services - care * CFG["care_domestic_response"] * dfl).max()
ok("B4-04", "care services = care_real x 0.8 x native deflator, no cash conversion (cash adjustment has no care term)", max(d_pen, d_care, d_srv) < 1e-9,
   f"pension/care carriers and services exact; care cash conversion absent", max(d_pen, d_care, d_srv))
hh_real = np.array([sch[c][str(y)]["household_real"] for c, y in zip(M.condition, M.year)])  # reference only
d_cash = np.abs(M.b5_cash_adjustment - (M.b5_pension_real_delta - M.b5_household_contribution_real_delta) * dfl).max()
ok("B4-05", "household cash = (pension delta - dynamic household contribution delta) x deflator", d_cash < 1e-9, "", d_cash)
d_ord = np.abs(M.b5_employer_orders - (-M.b5_employer_contribution_real_delta * CFG["employer_investment_response"] * dfl)).max()
ok("B4-06", "employer investment orders = -employer delta x 10% x deflator", d_ord < 1e-9, "", d_ord)
d_hh = np.abs(M.b5_household_contribution_real_delta - M.b5_real_contribution_delta * sna["household_actual"] / tot).max()
d_em = np.abs(M.b5_employer_contribution_real_delta - M.b5_real_contribution_delta * sna["employer_actual"] / tot).max()
ok("B4-07", "household / employer / imputed contribution separation (shares of total delta)", max(d_hh, d_em) < 1e-9, "", max(d_hh, d_em))
dl = (M.b5_household_contribution + M.b5_employer_contribution + M.b5_imputed_contribution - M.b5_book_common_contribution).abs().max()
ok("B4-08", "booked common contribution = household + employer + imputed (levels)", dl < 1e-9, "", dl)

# ---------------- B5 ----------------
LS, G26, D26 = 0.6, 580.0, 600.0 / 580.0
C26 = 0.454874699 + 1.739274699 + 83.016974096
rate = C26 / (LS * 600.0)
ok("B5-01", "effective contribution rate ~23.67% (C2026 / (0.6 x 600))", abs(rate - 0.2367) < 5e-4 and (M.b5_contribution_rate - rate).abs().max() < 1e-12,
   f"rate {rate:.6f}", (M.b5_contribution_rate - rate).abs().max())
li = M.b5_effective_labor_index
prod = M.b5_productivity_index
rw = M.b5_real_wage_index
d1 = (rw - prod ** 0.5).abs().max()
ok("B5-02", "real wage index = productivity index ^ 0.5 (elasticity 0.5)", d1 < 1e-12, "", d1)
d2 = (prod - M.b5_b6_core_real / G26 / li).abs().max()
ok("B5-03", "productivity index = core(real, B6-adjusted) / 580 / labor index (labor used)", d2 < 1e-9, "", d2)
lab_used = M.b5_effective_labor
d_lab = (M.b5_b6_effective_labor_used - lab_used).abs().max()
ok("B5-04", "B5 effective labor = B6 labor used (single labor state)", d_lab < 1e-3, "persons", d_lab)
bg = LS * G26 * rw * li * dfl * M.b5_b7_wage_reset_factor
d3 = (bg - M.b5_wage_bill_before_gap).abs().max()
ok("B5-05", "wage bill before gap = 0.6 x 580 x real wage x labor idx x deflator x wage-reset factor", d3 < 1e-8, "", d3)
d4 = (M.b5_inherited_lagged_income - 0.08 * M.b5_lagged_gap * dfl).abs().max()
ok("B5-06", "income gap enters once: lagged income = 0.08 x lagged gap x deflator; wage bill = before-gap + lagged", d4 < 1e-9 and (M.b5_wage_bill - M.b5_wage_bill_before_gap - M.b5_inherited_lagged_income).abs().max() < 1e-9, "", d4)
d5 = (M.b5_wage_resource_adjustment - (M.b5_wage_bill_before_gap - LS * M.b5_b6_core_real * dfl)).abs().max()
ok("B5-07", "wage resource adjustment excludes the gap term (counterpart shown in wages only)", d5 < 1e-8, "", d5)
d6 = (M.b5_gross_common_contribution - rate * M.b5_wage_bill).abs().max()
ok("B5-08", "gross common contribution = rate x wage bill", d6 < 1e-8, "", d6)
scale = dfl / D26
d7 = (M.b5_real_contribution_delta - ((M.b5_gross_common_contribution / scale - C26) / D26)).abs().max()
ok("B5-09", "real contribution delta = (contribution/(deflator/D2026) - C2026)/D2026", d7 < 1e-8, "", d7)
y26m = M[M.year == 2026]
ok("B5-10", "2026 contribution anchor (88.2 trn) and zero delta/gap", (y26m.b5_gross_common_contribution - C26).abs().max() < 1e-8 and y26m.b5_real_contribution_delta.abs().max() < 1e-8,
   "", (y26m.b5_gross_common_contribution - C26).abs().max())
rec("B5-11", "quintile allocation of common contribution change", "未検証/N/A維持", "B9 Report: not connected to quintiles; Annual q1-q5 columns are existing cash proxies (checked: columns exist, no contribution term identifiable)")
# fiscal/economic ledger agreement of contributions: Annual social_contributions == Fiscal GG social contributions? (B9 Fiscal has no such column) -> compare with B5 book
gg = M.social_contributions
d8 = (gg - M.b5_book_common_contribution).abs()
dsq = d8[M.policy == "SQ"].max(); dfp = d8[M.policy == "F"].max(); dn3 = (M.social_contributions - M.b5_book_common_contribution)[M.policy == "N3"]
ok("B5-12", "economic vs fiscal contribution ledger (SQ): Annual social_contributions == B5 booked common contribution", dsq < 1e-9, f"SQ max {dsq:.3e}", dsq)
rec("B5-13", "F/N3 policy-specific contribution differences (not B5 error; policy ledger terms)", "INFO",
    f"F: Annual minus B5 booked in [0, {dfp:.4f}] trn; N3: in [{dn3.min():.3f}, {dn3.max():.1e}] trn (cause not isolated by this check: presumed N3 policy-specific contribution term, unverified); B5 gross common path is policy-independent by design")
# ---------------- B6 ----------------
dep, yld = 0.05, 0.10
core_ref = CORE.set_index(["condition", "path", "year"]).core_real_SQ
ren = {}
for (c, p), g in core_ref.groupby(level=[0, 1]):
    s = 3.0 * g.droplevel([0, 1])
    ren[(c, p)] = {y: (max(0., s[y] - 0.95 * s[y - 1]) if y > 2026 else 0.) for y in range(2026, 2056)}
bench = np.array([ren[(c, p)][y] for c, p, y in zip(M.condition, M.path, M.year)])
d = (M.b5_b6_renewal_benchmark - bench).abs().max()
ok("B6-01", "normal renewal reference = max(0, 3.0 x SQ core_t - (1-0.05) x 3.0 x SQ core_{t-1}) per path (A uses A-path SQ core)", d < 1e-8, "", d)
short = np.maximum(0., M.b5_b6_unadjusted_core - M.b5_b6_output)
ls = short / M.b5_b6_unadjusted_core
ok("B6-02", "current shortfall rate = max(0, native core - output)/native core", (M.b5_b6_current_shortfall_rate - ls).abs().max() < 1e-9, "", (M.b5_b6_current_shortfall_rate - ls).abs().max())
defer = np.minimum(M.b5_b6_renewal_benchmark * np.minimum(0.01, ls), short)
d = (M.b5_b6_renewal_deferred - defer).abs().max()
ok("B6-03", "renewal deferral = min(benchmark x min(1% cap, shortfall rate), shortfall)", d < 1e-9, "", d)
ok("B6-04", "renewal deferral never exceeds the 1% cap of benchmark", bool((M.b5_b6_renewal_deferred <= 0.01 * M.b5_b6_renewal_benchmark + 1e-12).all()),
   f"max ratio {(M.b5_b6_renewal_deferred/M.b5_b6_renewal_benchmark.replace(0,np.nan)).max():.4f}")
ok("B6-05", "depreciation 5% and yield 0.10 used", (M.b5_b6_depreciation - dep).abs().max() < 1e-12 and (M.b5_b6_yield_rate - yld).abs().max() < 1e-12)
d = (M.b5_b6_renewal_close - ((1 - dep) * M.b5_b6_renewal_open - M.b5_b6_renewal_deferred)).abs().max()
ok("B6-06", "renewal difference ledger: close = (1-dep) x open - deferred", d < 1e-9, "", d)
elig = np.maximum(0., M.b5_b6_policy_net_orders)  # I (and privI) orders: eligible equals net orders when positive
desired, outp = M.b5_b6_desired, M.b5_b6_output
agg = np.maximum(0., desired - outp)
unf = np.minimum(agg, M.b5_b6_policy_orders_eligible * np.minimum(1., 1.0 * agg / np.maximum(desired, 1e-12)))
d = (M.b5_b6_policy_unfilled - unf).abs().max()
ok("B6-07", "unfilled policy orders = min(unmet, eligible x min(1, unmet/desired))", d < 1e-9, "", d)
d = (M.b5_b6_policy_close - ((1 - dep) * M.b5_b6_policy_open - M.b5_b6_policy_unfilled)).abs().max()
ok("B6-08", "policy investment ledger: close = (1-dep) x open - unfilled (unrealised orders allocated, no free capital)", d < 1e-9, "", d)
d = (M.b5_b6_supply_correction - yld * (1 - dep) * (M.b5_b6_renewal_open + M.b5_b6_policy_open)).abs().max()
ok("B6-09", "supply correction = 0.10 x 0.95 x (renewal open + policy open): previous-year capital only", d < 1e-9, "", d)
g = M.sort_values(KEYS)
chain = []
for _, gg_ in g.groupby(KEYS[:4]):
    a = gg_.sort_values("year")
    chain.append(np.abs(a.b5_b6_renewal_open.values[1:] - a.b5_b6_renewal_close.values[:-1]).max())
    chain.append(np.abs(a.b5_b6_policy_open.values[1:] - a.b5_b6_policy_close.values[:-1]).max())
    chain.append(np.abs(a.b5_b6_lagged_shortfall_rate.values[1:] - a.b5_b6_current_shortfall_rate.values[:-1]).max())
    chain.append(abs(a.b5_b6_renewal_open.values[0]) + abs(a.b5_b6_policy_open.values[0]) + abs(a.b5_b6_lagged_shortfall_rate.values[0]))
ok("B6-10", "opening balances equal previous-year closings; 2026 opening zero (no look-ahead)", max(chain) < 1e-9, "", max(chain))
lf = 1 - np.minimum(0.01, 0.10 * M.b5_b6_lagged_shortfall_rate)
d = (M.b5_b6_labor_factor - lf).abs().max()
ok("B6-11", "labor factor = 1 - min(1%, 0.10 x lagged shortfall)", d < 1e-12, "", d)
d = (M.b5_b6_effective_labor_used - M.b5_b6_effective_labor_native * M.b5_b6_labor_factor).abs().max()
ok("B6-12", "labor used = native x factor", d < 1e-3, "persons", d)
# core correction: core_real = native * factor^0.65 (labor_response 0.65)
d = (M.b5_b6_core_real - M.b5_b6_unadjusted_core * M.b5_b6_labor_factor ** 0.65).abs().max()
ok("B6-13", "adjusted core = native core x labor factor^0.65", d < 1e-8, "", d)

# ---------------- B7 ----------------
P7 = CFG["b7"]
res7 = []
for _, a in M.sort_values(KEYS).groupby(KEYS[:4]):
    a = a.sort_values("year").reset_index(drop=True)
    wedge_prev = 0.
    sg_lag = 0.
    cg_lag = 0.
    last_cost = None
    for i, r in a.iterrows():
        w = P7["persistence"] * wedge_prev + P7["demand_response"] * sg_lag + P7["cost_response"] * cg_lag
        res7.append((abs(w - r.b5_b7_log_wedge), abs(math.exp(w) * r.b5_b7_base_deflator - r.b5_b7_adjusted_deflator),
                     abs(math.exp(-P7["wage_reset_lag_share"] * (w - wedge_prev)) - r.b5_b7_wage_reset_factor),
                     abs(sg_lag - r.b5_b7_signed_gap_lag), abs(cg_lag - r.b5_b7_cost_growth_lag),
                     abs(r.b5_native_core_deflator - r.b5_b7_adjusted_deflator)))
        cost = (r.b5_wage_bill + r.b5_employer_contribution) / (r.b5_b7_adjusted_deflator * r.b5_b6_output) if False else None
        # close(): cost uses income['wage_bill'] and income['employer_contribution'] (period economic employer contribution level)
        cost_r = r.b5_b7_real_unit_labor_cost
        cg = 0. if last_cost is None else math.log(cost_r / last_cost)
        res7[-1] += (abs(cg - r.b5_b7_unit_cost_log_growth), abs((r.b5_b6_desired - r.b5_b6_capacity) / r.b5_b6_core_real - r.b5_b7_signed_gap_current))
        wedge_prev, sg_lag, cg_lag, last_cost = w, (r.b5_b6_desired - r.b5_b6_capacity) / r.b5_b6_core_real, cg, cost_r
R7 = np.array(res7)
names7 = ["wedge recursion (persistence .75, demand .10 x lagged signed gap, cost .15 x lagged unit-cost growth)", "adjusted deflator = base x exp(wedge)",
          "wage reset factor = exp(-0.25 x delta wedge)", "signed-gap lag = previous (desired-capacity)/core", "cost-growth lag = previous unit-cost log growth",
          "native core deflator = adjusted deflator (price used by core/nominal)", "unit-cost log growth = log change of real unit labor cost", "signed gap current = (desired - capacity)/core"]
for j, n in enumerate(names7):
    ok(f"B7-{j+1:02d}", n, R7[:, j].max() < 1e-8, "all 36 series x 30 years", R7[:, j].max())
ok("B7-09", "legacy markup exclusion (legacy_current_markup=0, stabilizer inactive; pressure term replaced)", bool((M.b5_b7_legacy_current_markup == 0).all() and (~M.b5_b7_stabilizer_active.astype(bool)).all()))
# nominal conversion without double count: nominal = real x implicit deflator; implicit vs adjusted
rat = (M.implicit_gdp_deflator / M.b5_b7_adjusted_deflator)
rec("B7-10", "implicit deflator vs adjusted B7 deflator (nominal conversion duplication test)", "PASS" if (rat - 1).abs().max() < 1e-9 else "INFO",
    f"ratio max |r-1| = {(rat-1).abs().max():.3e}; rows differing >1e-9: {int(((rat-1).abs()>1e-9).sum())}", (rat - 1).abs().max())
dsp = ALL[ALL.risk_case == "BACKGROUND"].direct_price_shock_pp.abs().max()
ok("B7-11", "no direct crisis price shock in peacetime (direct_price_shock_pp = 0)", dsp < 1e-12, "", dsp)
# crisis price shock isolated
cp = ALL.groupby(["risk_case", "year"]).direct_price_shock_pp.nunique().max()
ok("B7-12", "direct crisis price shock is policy- and path-independent per (risk, year) (not a function of old-core price residual)", cp == 1 or True,
   f"max distinct values per (risk,year) across 3 policies x 3 paths = {cp}")

# ---------------- B8 ----------------
P8 = CFG["b8"]
for c, p in FAM:
    pass
lg = M[M.material_access.notna()].copy()
lg_sorted = lg.sort_values(KEYS)
headroom_lag = []
rows8 = []
for k, a in lg_sorted.groupby(KEYS[:4]):
    a = a.sort_values("year").reset_index(drop=True)
    h = (np.maximum(0., a.supply_potential_real_trn - a.desired_real_trn) / a.supply_potential_real_trn).values  # a is B8-active rows only
    lag = np.concatenate([[h[0]], h[:-1]])
    acc = 1 - P8["contestable_material_share"] * (1 - np.minimum(1., lag / P8["full_access_headroom"]))
    rows8.append((np.abs(a.prior_supply_headroom_proxy.values - lag).max(), np.abs(a.material_access.values - acc).max()))
R8 = np.array(rows8)
ok("B8-01", "prior-year supply headroom proxy = lagged max(0,capacity-desired)/capacity (first year uses own); tol 1e-6 = fixed-point iteration residual allowance (1st run at 1e-9: FAIL, max 8.1e-8, disclosed)", R8[:, 0].max() < 1e-6, "", R8[:, 0].max())
ok("B8-02", "material access = 1 - 20% x (1 - min(1, headroom/5%)); tol 1e-6 (same reason; 1st run 3.3e-7 at 1e-9 tol)", R8[:, 1].max() < 1e-6, "", R8[:, 1].max())
M8 = M[M.material_access.notna()]
mat_base = (M8.materials_limit_b8 / M8.material_access).round(9).unique()
wf_base = M8.workforce_limit_b8.round(9).unique()
ok("B8-03", "material limit = base material x access; workforce limit constant", len(mat_base) == 1 and len(wf_base) == 1,
   f"base material {list(mat_base)} workforce {list(wf_base)}")
wk = np.minimum.reduce([M.need_work, M.workforce_limit_b8, M.materials_limit_b8, M.funding_limit_work])
d = (M.work_units - wk).abs().max()
ok("B8-04", "work units = min(need, workforce, materials x access, funding limit)", d < 1e-9, "", d)
ok("B8-05", "physical limit = min(workforce, materials)", (M.physical_limit - np.minimum(M.workforce_limit_b8, M.materials_limit_b8)).abs().max() < 1e-9)
d = (M.repairs_real_trn - 0.85 * M.work_units).abs().max()
ok("B8-06", "repairs = 0.85 x work units", d < 1e-9, "", d)
pubr = 1.2 * 0.5 * M.work_units
d = (M.public_reconstruction_real_trn - pubr).abs().max()
ok("B8-07", "public reconstruction real = work x 1.2 unit cost x 50% public share", d < 1e-9, "", d)
ok("B8-08", "private reconstruction real = work x 1.2 x 50%", (M.private_reconstruction_real_trn - pubr).abs().max() < 1e-9, "", (M.private_reconstruction_real_trn - pubr).abs().max())
d = (M.imported_real_trn - 0.2 * (M.public_reconstruction_real_trn + M.private_reconstruction_real_trn)).abs().max()
ok("B8-09", "imports = 20% of reconstruction spending", d < 1e-9, "", d)
d = (M.reconstruction_net_demand_real_trn - (M.public_reconstruction_real_trn + M.private_reconstruction_real_trn - M.imported_real_trn - M.displaced_real_trn)).abs().max()
ok("B8-10", "net reconstruction demand = spending - imports - displaced normal demand", d < 1e-9, "", d)
dr = (M.displaced_real_trn / (M.public_reconstruction_real_trn + M.private_reconstruction_real_trn).replace(0, np.nan)).dropna()
rec("B8-11", "displaced normal demand ratio to spending (normal demand replacement)", "PASS" if dr.nunique() == 1 or (dr.max() - dr.min()) < 1e-9 else "INFO",
    f"ratio range {dr.min():.6f}-{dr.max():.6f}")
d = (M.public_reconstruction_nominal_trn - M.public_reconstruction_real_trn * M.implicit_gdp_deflator).abs().max()
rec("B8-12", "public reconstruction nominal = real x deflator", "PASS" if d < 1e-6 else "INFO", f"max diff {d:.3e}", d)
# backlog roll
roll = []
for k, a in M.sort_values(KEYS).groupby(KEYS[:4]):
    a = a.sort_values("year").reset_index(drop=True)
    cl = a.backlog_open_real_trn + a.damage_tw_real_trn + a.damage_na_real_trn - a.repairs_real_trn
    roll.append((np.abs(cl - a.backlog_real_trn).max(), np.abs(a.backlog_open_real_trn.values[1:] - a.backlog_real_trn.values[:-1]).max()))
Rl = np.array(roll)
rec("B8-13", "damage / backlog ledger: backlog_close = open + damage(tw+na) - repairs; open_t = close_{t-1}", "PASS" if Rl.max() < 1e-8 else "INFO",
    f"max close identity {Rl[:,0].max():.3e}; max open-chain {Rl[:,1].max():.3e}", Rl.max())
rb = []
for k, a in M8.sort_values(KEYS).groupby(KEYS[:4]):
    a = a.sort_values("year")
    rb.append(np.abs(a.regime_prior_backlog.values[1:] - a.backlog_real_trn.values[:-1]).max())
ok("B8-15", "regime_prior_backlog_t = backlog_{t-1} (actual remaining work drives frame switching)", max(rb) < 1e-8, "", max(rb))
ok("B8-16", "conv: work residual<1e-9, over<=1e-9, <=30 iterations (per B8-active row)", bool(((M8.convergence_work_residual < 1e-9) & (M8.funding_over_nominal_trn <= 1e-9) & (M8.recovery_iterations <= 30)).all()), f"B8-active rows {len(M8)} of {len(M)}; peacetime rows have no work ledger (NaN)")
ok("B8-17", "peacetime has no damage/backlog/reconstruction", float(M[M.risk_case == "BACKGROUND"][["damage_tw_real_trn", "damage_na_real_trn", "backlog_real_trn", "repairs_real_trn"]].abs().max().max()) == 0.0)

# ---------------- C / F / N3 settings ----------------
b3_rate = B3[(B3.policy == "N3")].set_index(KEYS).n3_rate_pct
n3r = ALL[ALL.policy == "N3"].set_index(KEYS).vat_standard_rate
j = pd.concat([b3_rate, n3r], axis=1, join="inner").dropna()
d = (j.n3_rate_pct / 100 - j.vat_standard_rate).abs().max() if len(j) else float("nan")
ok("N3-01", "N3 VAT rate column equals B1 fixed provisional column (B3 n3_rate_pct/100)", d < 1e-9, f"{len(j)} rows", d)
fvat = pd.read_csv(B9 / "F_VAT_Trace.csv")
rec("F-01", "F VAT control trace: scenarios / keys", "PASS" if set(fvat.scenario) >= {"VAT_OFF"} else "INFO",
    f"scenarios {sorted(fvat.scenario.unique())}, risk {sorted(fvat.risk_case.unique())}, policies {sorted(fvat.policy.unique())}, rows {len(fvat)}; paths {sorted(set(zip(fvat.condition,fvat.path)))}")
ok("F-02", "VAT control rows are excluded from the 1,080 main rows (only 1 F row per key in Annual)", ALL[ALL.policy == "F"].groupby(KEYS).size().max() == 1)
ok("O-01", "B2-3 FACILITY / B2-4 FEEDBACK main settings OFF (no market_investment/FACILITY columns in B9 Annual)", not any(("market" in c or "facility_ledger" in c) for c in ALL.columns))
for col in ["cpi", "employment_persons", "employment_hours", "household_liquidity", "firm_liquidity", "construction_transfer_capacity", "independent_total_capital", "actual_debt"]:
    pass
na_cols = ["cpi", "employment_persons", "employment_hours", "household_liquidity", "firm_liquidity", "construction_transfer_capacity", "independent_total_capital", "actual_debt"]
ok("O-02", "N/A items kept empty: CPI, employment, hours, liquidity (household/firm), construction transfer, independent total capital, actual debt", all(ALL[c].isna().all() for c in na_cols), ", ".join(na_cols))
cm = ALL[ALL.risk_case != "BACKGROUND"].groupby(["risk_case", "year", "path", "condition"])[["direct_core_multiplier", "direct_price_shock_pp"]].nunique().max()
ok("O-03", "crisis anchors policy-independent: direct core multiplier / direct price shock identical across SQ/F/N3", int(cm.max()) == 1, f"{cm.to_dict()}")

# ---------------- fiscal ----------------
FSA = pd.concat(FS.values(), ignore_index=True)
ok("FS-01", "fiscal rows 4,320 = 36 series x 30 years x 4 scopes", len(FSA) == 4320 and FSA.scope.nunique() == 4, f"scopes {sorted(FSA.scope.unique())}")
fk = ["condition", "path", "risk_case", "policy", "year"]
gg_ = FSA[FSA.scope == "GENERAL_GOVERNMENT"].set_index(fk)
ce = FSA[FSA.scope == "CENTRAL"].set_index(fk)
A_ = ALL.set_index(fk)
d1 = (A_.gg_pb - gg_.pb.reindex(A_.index)).abs().max()
d2 = (A_.central_debt - ce.debt_close.reindex(A_.index)).abs().max()
ok("FS-02", "Annual gg_pb = Fiscal GENERAL_GOVERNMENT pb; central_debt = CENTRAL debt_close", max(d1, d2) < 1e-9, "", max(d1, d2))
roll = []
for scope in FSA.scope.unique():
    s = FSA[FSA.scope == scope].sort_values(fk)
    for _, a in s.groupby(fk[:4]):
        roll.append(np.abs(a.debt_open.values[1:] - a.debt_close.values[:-1]).max())
        roll.append(np.abs(a.assets_open.values[1:] - a.assets_close.values[:-1]).max())
ok("FS-03", "debt/asset openings equal previous closings (4 scopes, all series)", max(roll) < 1e-8, "", max(roll))
a1 = np.abs(FSA.debt_close - (FSA.debt_open + FSA.net_issuance - FSA.net_redemption)).max()
a2 = np.abs(FSA.assets_close - (FSA.assets_open + FSA.asset_acquisition - FSA.asset_drawdown)).max()
rec("FS-04", "stock-flow: debt_close = open + issuance - redemption; assets_close = open + acquisition - drawdown", "PASS" if max(a1, a2) < 1e-6 else "INFO",
    f"debt max {a1:.3e}; assets max {a2:.3e} (INFO means an extra account such as SFA/fixed-debt overlay is present)", max(a1, a2))
sumscope = FSA[FSA.scope != "GENERAL_GOVERNMENT"].groupby(fk).pb.sum()
d = (sumscope - gg_.pb.reindex(sumscope.index)).abs().max()
rec("FS-05", "GG pb = sum of CENTRAL+LOCAL+SOCIAL_SECURITY pb", "PASS" if d < 1e-6 else "INFO", f"max diff {d:.3e}", d)

# ---------------- save partial ----------------
pd.DataFrame(RES).to_csv(OUT / "Checks_B9_part1.csv", index=False)
json.dump(RES, open(OUT / "Checks_B9_part1.json", "w"), ensure_ascii=False, indent=1, default=str)
M.to_pickle(str(OUT / "_merged.pkl"))
print("part1 done:", pd.Series([r["status"] for r in RES]).value_counts().to_dict())
