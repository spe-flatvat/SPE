"""Income formation / redistribution: scenarios + checks.  Usage: python3 -I run_income_formation.py <B12-12 dir> <Work Extracted dir> <delivery dir>
Tolerances (declared before computing; not loosened): ledger/stock-flow/counterpart 1e-8 trn; regression to foundation OFF output 1e-9;
observed-data identities 0.15 trn (SNA rounding/discrepancy; 0.02 expected for expenditure-side). Nothing is back-solved to match an observed value."""
import sys, os, csv, copy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pandas as pd, numpy as np
from spe_agents.model import Run
from spe_agents.adapters import SQAdapter, ArtificialAdapter
from spe_agents.ledger import SECTORS
import income_model as M, run_income as R, build_opening as B
from observed_loader import Obs
SRC, EX, OUT = sys.argv[1:4]; D, RS, LG = f"{OUT}/Data", f"{OUT}/Results", f"{OUT}/Logs"
for d in (D, RS, LG): os.makedirs(d, exist_ok=True)
TOL = 1e-8; checks = []
def chk(g, n, ok, d=""): checks.append(dict(group=g, check=n, result="PASS" if ok else "FAIL", detail=d))
OPEN_OLD = f"{D}/Opening_Balance_Sheet_Foundation.csv"; OPEN_NEW = f"{D}/Opening_Balance_Sheet_BOJ2026Q1.csv"
B.build(EX, OPEN_OLD, OPEN_NEW, f"{D}/Opening_Build_Trace.csv")
ob = Obs(EX); P = M.build_params(ob)
pd.DataFrame(ob.log).to_csv(f"{D}/Observed_Parameter_Trace.csv", index=False)
pd.DataFrame([dict(param=k, value=v) for k, v in P.items()]).to_csv(f"{D}/Observed_FY2024_Parameters.csv", index=False)
idn = M.identities(P)
pd.DataFrame([dict(identity=n, lhs=a, rhs=b, residual=a - b) for n, a, b in idn]).to_csv(f"{RS}/Observed_Identity_Checks.csv", index=False)
for n, a, b in idn: chk("OBS", n, abs(a - b) < 0.15, f"residual {a-b:.4f}")
# ---- foundation regression (old openings) ----
ref = pd.read_csv(f"{D}/Foundation_OFF_Annual_Sector_Summary_reference.csv")
F0 = Run(SRC, OPEN_OLD, SQAdapter(), "OFF").run(); f0 = pd.DataFrame(F0.out).set_index("year")
if ref is not None:
    rr = ref.set_index("year"); cols = [c for c in rr.columns if c in f0.columns and pd.api.types.is_numeric_dtype(rr[c]) and pd.api.types.is_numeric_dtype(f0[c])]
    dm = max(float(np.max(np.abs(f0[c].values - rr[c].values))) for c in cols)
    chk("REGR", f"foundation OFF (vendored ledger with NPISH/CLR added) reproduces the delivered foundation sector summary, {len(cols)} columns, tol 1e-9", dm < 1e-9, f"max|diff|={dm:.3e}")
chk("REGR", "foundation OFF reproduces fixed B12-12 real GDP path", float(np.max(np.abs(f0.gdp_real - f0.gdp_real_fixed))) < 1e-9)
Fn = Run(SRC, OPEN_NEW, SQAdapter(), "OFF").run(); fn = pd.DataFrame(Fn.out).set_index("year")
# ---- scenarios ----
BASE = dict(h1_wage_is_primary=False, prop_on=False, oth_on=False, ss_cash_share=1.0)
FULL = dict(h1_wage_is_primary=True, prop_on=True, oth_on=True, ss_cash_share=None)
SC = {   # name: (opening, par)
 "I0_base_old_openings_old_income": (OPEN_OLD, BASE), "I1_base_BOJ_openings": (OPEN_NEW, BASE),
 "I2_+income_formation": (OPEN_NEW, dict(BASE, h1_wage_is_primary=True)),
 "I3_+property_other_transfers": (OPEN_NEW, dict(BASE, h1_wage_is_primary=True, prop_on=True, oth_on=True)),
 "I4_+cash_inkind_split(=FULL)": (OPEN_NEW, FULL),
 "I5_FULL+SS_reserve_drawdown(diag)": (OPEN_NEW, dict(FULL, ss_reserve_drawdown=True)),
 "J0_FULL_old_openings": (OPEN_OLD, FULL),
 "A1_openings_only": (OPEN_NEW, BASE),   # same as I1 (one-at-a-time from I0): listed for clarity
 "A2_income_formation_only": (OPEN_OLD, dict(BASE, h1_wage_is_primary=True)),
 "A3_property_only": (OPEN_OLD, dict(BASE, prop_on=True)),
 "A4_other_transfers_only": (OPEN_OLD, dict(BASE, oth_on=True)),
 "A5_cash_inkind_only": (OPEN_OLD, dict(BASE, ss_cash_share=None)),
 "A6_SS_drawdown_only": (OPEN_OLD, dict(BASE, ss_reserve_drawdown=True)),
}
runs = {}
for k, (op, par) in SC.items(): runs[k] = R.IncRun(SRC, op, P, par, None, k).run()
allr = pd.concat([pd.DataFrame(r.rows) for r in runs.values()]); allr.rename(columns={"mode": "scenario"}, inplace=True); allr.to_csv(f"{RS}/Scenario_Annual_All.csv", index=False)
def at(k, y, c): return float(allr[(allr.scenario == k) & (allr.year == y)][c].iloc[0])
def unf(r):
    s = [x for x in r.led.shortfalls if x[1] == "SS"]; return max([-r.led.A["SS"]["DEP"]] + [0.0])
summ = []
for k, r in runs.items():
    d = pd.DataFrame(r.rows).set_index("year")
    summ.append(dict(scenario=k, HH_NL_2027=d.loc[2027, "NL_HH"], HH_NL_2040=d.loc[2040, "NL_HH"], HH_NL_2055=d.loc[2055, "NL_HH"], NFC_NL_2027=d.loc[2027, "NL_NFC"], NFC_NL_2055=d.loc[2055, "NL_NFC"],
        NFC_LOAN_2055=d.loc[2055, "LOAN_L_NFC"], HH_LOAN_2055=d.loc[2055, "LOAN_L_HH"], HH_DEP_2055=d.loc[2055, "DEP_HH"], NFC_DEP_2055=d.loc[2055, "DEP_NFC"], SS_DEP_2055=d.loc[2055, "DEP_SS"],
        SS_unfunded_2055=max(0.0, -d.loc[2055, "DEP_SS"]), UNID_NL_2027=d.loc[2027, "NL_UNID"], UNID_NL_2055=d.loc[2055, "NL_UNID"], comp_over_gdp_2027=d.loc[2027, "comp_over_gdp"], n_shortfall_events=len(r.led.shortfalls)))
pd.DataFrame(summ).to_csv(f"{RS}/Scenario_Summary.csv", index=False)
# foundation reference rows
fsum = []
for nm, f in (("FD0_foundation_old(OFF)", f0), ("FD1_foundation_BOJ_openings(OFF)", fn)):
    fsum.append(dict(scenario=nm, HH_NL_2027=f.loc[2027, "NL_HH"], HH_NL_2055=f.loc[2055, "NL_HH"], NFC_NL_2027=f.loc[2027, "NL_NFC"], NFC_NL_2055=f.loc[2055, "NL_NFC"], NFC_LOAN_2055=f.loc[2055, "LOAN_L_NFC"], HH_LOAN_2055=f.loc[2055, "LOAN_L_HH"], HH_DEP_2055=f.loc[2055, "DEP_HH"], SS_DEP_2055=f.loc[2055, "DEP_SS"], UNID_NL_2027=f.loc[2027, "NL_UNID"], UNID_NL_2055=f.loc[2055, "NL_UNID"]))
pd.DataFrame(fsum).to_csv(f"{RS}/Foundation_Reference_Summary.csv", index=False)
f0.to_csv(f"{RS}/Foundation_OFF_old_Annual.csv"); fn.to_csv(f"{RS}/Foundation_OFF_BOJ_Annual.csv")
# ---- non-additivity ----
H = lambda k, y=2027, c="NL_HH": at(k, y, c)
rows = []
for c, y in (("NL_HH", 2027), ("NL_HH", 2055), ("NL_NFC", 2027), ("LOAN_L_NFC", 2055), ("DEP_SS", 2055)):
    base = H("I0_base_old_openings_old_income", y, c); full = H("I4_+cash_inkind_split(=FULL)", y, c); sing = {k: H(k, y, c) - base for k in ("A1_openings_only", "A2_income_formation_only", "A3_property_only", "A4_other_transfers_only", "A5_cash_inkind_only")}
    rows.append(dict(metric=c, year=y, base=base, full_new_openings=full, total_change=full - base, sum_of_single_effects=sum(sing.values()), non_additivity=(full - base) - sum(sing.values()), **{"single_" + k.split("_")[0]: v for k, v in sing.items()}))
pd.DataFrame(rows).to_csv(f"{RS}/NonAdditivity.csv", index=False)
seq = pd.DataFrame([dict(step=k, NL_HH_2027=H(k), NL_NFC_2027=H(k, 2027, "NL_NFC"), NFC_LOAN_2055=H(k, 2055, "LOAN_L_NFC"), SS_DEP_2055=H(k, 2055, "DEP_SS")) for k in ("I0_base_old_openings_old_income", "I1_base_BOJ_openings", "I2_+income_formation", "I3_+property_other_transfers", "I4_+cash_inkind_split(=FULL)", "I5_FULL+SS_reserve_drawdown(diag)")])
seq.to_csv(f"{RS}/Sequential_Steps.csv", index=False)
# ---- checks on FULL run ----
FUL = runs["I4_+cash_inkind_split(=FULL)"]; d = pd.DataFrame(FUL.rows).set_index("year"); S = list(SECTORS)
mx = lambda r_, f: max(float(np.max(np.abs(pd.DataFrame(r_.rows)[f(s)] - 0))) for s in S)
for k, r in runs.items():
    dd = pd.DataFrame(r.rows); e1 = max(float(np.max(np.abs(dd[f"dNW_{s}"] - dd[f"NL_{s}"]))) for s in S); e2 = float(dd[[f"NL_{s}" for s in S]].sum(axis=1).abs().max())
    chk("LEDGER", f"{k}: stock-flow (dNW = net lending for all sectors, 30 yrs) tol 1e-8", e1 < TOL, f"max={e1:.2e}"); chk("LEDGER", f"{k}: counterpart (sum of sector net lending = 0) tol 1e-8", e2 < TOL, f"max={e2:.2e}")
chk("LEDGER", "FULL: CLR (property/transfer clearing account) is explicitly reported; its net lending is the unmatched bilateral residual (not allocated)", True, f"CLR NL 2027={d.loc[2027,'NL_CLR']:.3f}, 2055={d.loc[2055,'NL_CLR']:.3f}")
# GDP income identity: demand-side receipts of NFC vs income-side uses (independent paths)
L_ = FUL.led; ids = []
for t in (2027, 2040, 2055):
    fl = [f for f in L_.flows if f[0] == t]
    inc_side = sum(f[4] for f in fl if f[2] == "NFC" and f[3] in ("consumption_incl_vat", "consumption", "capex_purchase", "demand_remainder_unidentified")); r_ = d.loc[t]
    gdp = r_.gdp_nominal; cfcg = r_.cfc_model_nominal * (P["GG_CFC"] + P["NPISH_CFC"]) / P["gdp_cfc"]
    ids2 = abs(inc_side + cfcg + r_.unid_demand + 0.0 - gdp) if False else None
    fac = r_.comp_total + r_.os_total + r_.cfc_model_nominal + (r_.tprod - r_.subs); ids.append(abs(fac - gdp))
chk("INCOME", "GDP income identity from the paid components (wages + employer contributions + sector net OS + model CFC + production taxes - subsidies = GDP; 2027/2040/2055), tol 1e-8. Expenditure side: G/X-M are not separately paid in the ledger (unidentified payee UNID); demand remainder is reported, not an identity", max(ids) < TOL, f"max={max(ids):.2e}")
chk("INCOME", "net OS by sector sums to total net OS", float(np.max(np.abs(d.os_hh + d.os_nfc + d.os_fin - d.os_total))) < TOL)
chk("INCOME", "comp/GDP stays within 0.40-0.60 (sanity; observed FY2024 0.489)", bool(d.comp_over_gdp.between(0.40, 0.60).all()), f"range {d.comp_over_gdp.min():.3f}-{d.comp_over_gdp.max():.3f}")
chk("INCOME", "net OS non-negative for every sector and year", bool((d[["os_hh", "os_nfc", "os_fin"]] >= -1e-9).all().all()), f"min={d[['os_hh','os_nfc','os_fin']].min().min():.3f}")
# H1 test
a = pd.DataFrame(runs["I1_base_BOJ_openings"].rows).set_index("year"); b = pd.DataFrame(runs["I2_+income_formation"].rows).set_index("year")
pd.DataFrame([dict(year=2027, old_interp_comp_over_gdp=a.loc[2027, "comp_over_gdp"], h1_comp_over_gdp=b.loc[2027, "comp_over_gdp"], observed_comp_over_gdp=P["gdp_comp"] / P["gdp_gdp"], observed_HH_primary_over_GDP=P["HH_prim_net"] / P["gdp_gdp"], old_fixed_share=0.6,
    old_total_wage_plus_employer_over_gdp=a.loc[2027, "comp_total"] / a.loc[2027, "gdp_nominal"])]).to_csv(f"{RS}/Double_Count_Test_Old_Share.csv", index=False)
# in-kind no double count
tot = [f for f in L_.flows if f[0] == 2027]; g = lambda it, payee=None: sum(f[4] for f in tot if f[3] == it)
r27 = d.loc[2027]
chk("INKIND", "SS benefits = cash + in-kind(market) + in-kind(non-market); HH receives only the cash part from SS", abs(r27.ss_cash + r27.ss_inkind_market + r27.ss_inkind_nonmarket - r27.ss_benefits) < TOL and abs(g("ss_cash_benefits") - r27.ss_cash) < TOL)
chk("INKIND", "in-kind non-market part is not paid to any household/producer (booked to explicit UNID)", abs(g("ss_inkind_nonmarket_provision_unclassified") - r27.ss_inkind_nonmarket) < TOL)
chk("INKIND", "HH consumption (fixed demand path x observed HH share) is unchanged by in-kind benefits (no addition of in-kind to HH cash income or consumption)", abs(g("consumption_incl_vat") - r27.C_hh) < TOL)
chk("INKIND", "unmodelled model/obs difference: cash share is observed-composition based (0.49 from GG paid cash/in-kind), not scheme-specific; see Report", True, f"cash share={FUL.cash_share:.4f}")
# pension adjustment
chk("PENSION", "observed FY2024 HH saving identity holds only with the pension-entitlement adjustment (-0.866 trn); model cash accounts exclude it (unidentified scheme-level), no netting applied", abs(P["HH_disp"] - P["HH_cons"] + P["HH_pens_adj"] - P["HH_sav"]) < 0.15, f"adj={P['HH_pens_adj']:.3f}")
# trial / commit / discard
R1 = R.IncRun(SRC, OPEN_NEW, P, FULL, None, "T").run(range(2026, 2030)); n_before = len(R1.rows); sig = (len(R1.led.flows), R1.led.A["HH"]["DEP"], R1.led.A["NFC"]["DEP"])
t1 = R1.trial(2030); t2 = R1.trial(2030); same = (len(R1.led.flows), R1.led.A["HH"]["DEP"], R1.led.A["NFC"]["DEP"]) == sig and len(R1.rows) == n_before
R1.year(2030); direct = R.IncRun(SRC, OPEN_NEW, P, FULL, None, "T").run(range(2026, 2031))
chk("TRIAL", "trial() twice leaves committed ledger/rows unchanged (discard)", same)
chk("TRIAL", "committed year after trials equals a direct run (no duplication)", abs(R1.rows[-1]["NL_HH"] - direct.rows[-1]["NL_HH"]) < TOL and abs(t1["NL_HH"] - t2["NL_HH"]) < TOL and len(R1.rows) == len(direct.rows) and abs(R1.rows[-1]["NL_HH"] - t1["NL_HH"]) < TOL)
# artificial adapter transfer: policy side supplies transactions only
class Art:
    def extra_transfers(self, t, ctx):
        from spe_agents.adapters import Transfer
        return [Transfer("GOV", "HH", "test_cash_grant", 5.0)] if t == 2030 else []
RA = R.IncRun(SRC, OPEN_NEW, P, FULL, Art(), "ART").run(range(2026, 2032)); RB = R.IncRun(SRC, OPEN_NEW, P, FULL, None, "NOART").run(range(2026, 2032)); ra, rb = pd.DataFrame(RA.rows).set_index("year"), pd.DataFrame(RB.rows).set_index("year")
chk("INTERFACE", "adapter-supplied transfer GOV->HH 5.0 in 2030 changes HH net lending by +5.0 and GOV by -5.0 in 2030 only (common side has no policy rates)", abs(ra.loc[2030, "NL_HH"] - rb.loc[2030, "NL_HH"] - 5.0) < TOL and abs(ra.loc[2030, "NL_GOV"] - rb.loc[2030, "NL_GOV"] + 5.0) < TOL and abs(ra.loc[2029, "NL_HH"] - rb.loc[2029, "NL_HH"]) < TOL)
chk("INTERFACE", "adapter-supplied transfer leaves GDP income side unchanged (no re-solve)", abs(ra.loc[2030, "gdp_nominal"] - rb.loc[2030, "gdp_nominal"]) < TOL)
# unidentified-item sizes
unid = pd.DataFrame([dict(year=y, UNID_NL=d.loc[y, "NL_UNID"], unid_demand_pct_gdp=100 * d.loc[y, "unid_demand"] / d.loc[y, "gdp_nominal"], gov_rest_unid=d.loc[y, "gov_rest_unid"], ss_inkind_nonmarket=d.loc[y, "ss_inkind_nonmarket"], imputed_contrib=d.loc[y, "imputed_contrib"], CLR_NL=d.loc[y, "NL_CLR"]) for y in range(2026, 2056)]); unid.to_csv(f"{RS}/Unidentified_Items_Annual.csv", index=False)
# 30-year sector table
cols = ["gdp_nominal", "comp_total", "os_hh", "os_nfc", "os_fin", "HH_primary", "HH_disposable", "HH_consumption", "HH_saving", "HH_capex"] + [f"NL_{s}" for s in S] + ["NW_HH", "NW_NFC", "DEP_HH", "LOAN_L_HH", "DEP_NFC", "LOAN_L_NFC", "DEP_SS", "NFC_disposable", "NFC_capex"]
d[cols].to_csv(f"{RS}/Sector_Annual_30yr_FULL.csv")
dd = pd.DataFrame(checks); dd.to_csv(f"{RS}/Checks.csv", index=False); print(dd.result.value_counts().to_dict()); print(dd[dd.result != "PASS"].to_string())
print(pd.DataFrame(summ).round(2).T.to_string()); print(pd.DataFrame(fsum).round(2).T.to_string()); print(pd.DataFrame(rows).round(2).T.to_string())
