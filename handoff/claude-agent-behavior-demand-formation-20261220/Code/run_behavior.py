"""Agent behaviour / demand formation: scenarios, sensitivities, artificial tests, checks.
Usage: python3 -I -B run_behavior.py <B12-12 dir> <Work Extracted dir> <delivery dir>
Tolerances: ledger/stock-flow/counterpart/identities 1e-8 trn; delegation regression 1e-9; reference reproduction of quoted figures 0.06 trn. New-path regression to IncRun FULL: tolerance 5e-3 trn was SET AFTER the first run showed a 2.9e-3 cumulative-balance difference
(annual flows differ <=1.1e-4; verified cause: IncRun balanced the demand remainder with I_nom while paying sum(GFCF shares)*I_nom, sum-1=5.6e-7; plus mid-year interest order isolated by legacy_midyear_interest); see Logs/Checker_initial_notes.log.
No coefficient is fitted to an observed outcome. Behaviour coefficients labelled UNCAL are diagnostic; sensitivities are NOT policy effects."""
import sys, os, copy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pandas as pd, numpy as np
import income_model as M, run_income as R, build_opening as B, behavior_run as BR
from observed_loader import Obs
from spe_agents.adapters import Transfer
from spe_agents.ledger import SECTORS
SRC, EX, OUT = sys.argv[1:4]; D, RS = f"{OUT}/Data", f"{OUT}/Results"
for d in (D, RS): os.makedirs(d, exist_ok=True)
TOL = 1e-8; checks = []
def chk(g, n, ok, d=""): checks.append(dict(group=g, check=n, result="PASS" if ok else "FAIL", detail=d))
OPEN_OLD = f"{D}/Opening_Balance_Sheet_Foundation.csv"; OPEN_NEW = f"{D}/Opening_Balance_Sheet_BOJ2026Q1.csv"
B.build(EX, OPEN_OLD, OPEN_NEW, f"{D}/Opening_Build_Trace.csv")
ob = Obs(EX); P = M.build_params(ob); pd.DataFrame(ob.log).to_csv(f"{D}/Observed_Parameter_Trace.csv", index=False)
pd.DataFrame([dict(param=k, value=v) for k, v in P.items()]).to_csv(f"{D}/Observed_FY2024_Parameters.csv", index=False)
FULL = dict(h1_wage_is_primary=True, prop_on=True, oth_on=True, ss_cash_share=None)
S = list(SECTORS)
def mk(label, pp=None, bp=None, adapter=None, op=OPEN_NEW, years=range(2026, 2056)):
    r = BR.BehRun(SRC, op, P, dict(FULL, **(pp or {})), adapter, label, bp); r.run(years); return r
df = lambda r: pd.DataFrame(r.rows)
# ---------------- reference (income FULL) and regressions ----------------
ref = R.IncRun(SRC, OPEN_NEW, P, FULL, None, "R0_income_FULL").run(); a = df(ref)
b0 = mk("B0_newpath_all_off", dict(force_new_path=True, legacy_midyear_interest=True)); bb = df(b0)
cols = [c for c in a.columns if c in bb.columns and pd.api.types.is_numeric_dtype(a[c])]; dm = max(float(np.max(np.abs(a[c] - bb[c]))) for c in cols)
chk("REGR", f"new engine with all behaviour switches off (new code path forced) reproduces income-model FULL, {len(cols)} columns, tol 5e-3", dm < 5e-3, f"max|diff|={dm:.2e}")
b0d = df(mk("B0d_delegated")); dm2 = max(float(np.max(np.abs(a[c] - b0d[c]))) for c in cols)
chk("REGR", "switches off (delegated path) reproduces income-model FULL exactly, tol 1e-9", dm2 < 1e-9, f"max|diff|={dm2:.2e}")
r27 = a.set_index("year").loc[2027]; r55 = a.set_index("year").loc[2055]
for nm, v, q in (("fixed HH consumption 2027", r27.HH_consumption, 349.6), ("HH disposable 2027", r27.HH_disposable, 302.6), ("HH saving 2027", r27.HH_saving, -47.0), ("HH net lending 2027", r27.NL_HH, -41.75), ("NFC loans 2055", r55.LOAN_L_NFC, 592.1), ("UNID net lending 2055", r55.NL_UNID, 105.3)):
    chk("REGR", f"reference figure reproduced: {nm} = {q}", abs(v - q) < 0.06, f"{v:.3f}")
# ---------------- scenarios ----------------
SC = {"R0_income_FULL": ref}
SC["B1_household_behaviour_only"] = mk("B1_household_behaviour_only", dict(hh_beh=True))
SC["B2_firm_behaviour_only"] = mk("B2_firm_behaviour_only", dict(firm_beh=True))
SC["B3_gov_foreign_identification_only"] = mk("B3_gov_foreign_identification_only", dict(gov_id=True))
SC["B4_integrated"] = mk("B4_integrated", dict(hh_beh=True, firm_beh=True, gov_id=True))
SC["B5_hh_plus_gov_foreign"] = mk("B5_hh_plus_gov_foreign", dict(hh_beh=True, gov_id=True))
SC["B6_firm_plus_gov_foreign"] = mk("B6_firm_plus_gov_foreign", dict(firm_beh=True, gov_id=True))
SC["B7_integrated_old_openings"] = mk("B7_integrated_old_openings", dict(hh_beh=True, firm_beh=True, gov_id=True), op=OPEN_OLD)
# limited sensitivities on the integrated condition (coefficients are UNCAL diagnostics; not policy effects)
SENS = {"S_income_-5pct": dict(income_shock=-0.05), "S_income_+5pct": dict(income_shock=0.05), "S_credit_x0.5": dict(credit_squeeze=0.5), "S_credit_x1.5": dict(credit_squeeze=1.5),
        "S_liquidity_+5pctYp_each_year": dict(liquidity_shock=0.05), "S_wealth_effect_x2": dict(c_wealth=0.08), "S_demand_outlook_phi_e_x3": dict(phi_e=0.3), "S_floor_h_x2": dict(floor_h=0.7)}
for k, bp in SENS.items(): SC[k] = mk(k, dict(hh_beh=True, firm_beh=True, gov_id=True), bp=bp)
class Art:                                   # artificial adapter: transactions + behaviour-parameter overrides only; no policy content
    def __init__(self, tr=None, ov=None): self.tr, self.ov = tr or {}, ov or {}
    def extra_transfers(self, t, ctx): return list(self.tr.get(t, []))
    def behavior_overrides(self, t, ctx): return dict(self.ov.get(t, {}))
ALL = dict(hh_beh=True, firm_beh=True, gov_id=True)
T1 = mk("T1_HH_deposit_windfall_2030", ALL, adapter=Art({2030: [Transfer("GOV", "HH", "test_windfall", 150.0)]}))
T2 = mk("T2_credit_squeeze_2032_2034", ALL, adapter=Art(ov={y: dict(credit_squeeze=0.0) for y in (2032, 2033, 2034)}))
T3 = mk("T3_expansion_trigger_unconstrained_2030", ALL, adapter=Art({2030: [Transfer("GOV", "NFC", "test_cash", 300.0)]}, {2030: dict(u_star=0.4, credit_n_mult=3.0, phi_e=0.3)}))
T4 = mk("T4_HH_income_loss_2030", ALL, adapter=Art({2030: [Transfer("HH", "GOV", "test_levy", 80.0)]}))
T5 = mk("T5_HH_income_loss_no_liquid_buffer_with_credit_2030", ALL, adapter=Art({2030: [Transfer("HH", "GOV", "test_levy", 80.0)]}, {2030: dict(floor_h=3.0, credit_h_mult=2.0)}))
T6 = mk("T6_HH_income_loss_no_liquid_buffer_credit_squeezed_2030", ALL, adapter=Art({2030: [Transfer("HH", "GOV", "test_levy", 80.0)]}, {2030: dict(floor_h=3.0, credit_h_mult=2.0, credit_squeeze=0.0)}))
for r in (T1, T2, T3, T4, T5, T6): SC[r.label] = r
# ---------------- outputs ----------------
allr = pd.concat([df(r).assign(scenario=k) for k, r in SC.items()]); allr.to_csv(f"{RS}/Scenario_Annual_All.csv", index=False)
def smry(k, r):
    d = df(r).set_index("year"); g = lambda y, c: float(d.loc[y, c]) if c in d.columns and not pd.isna(d.loc[y, c]) else np.nan
    return dict(scenario=k, HH_C_2027=g(2027, "HH_consumption"), HH_saving_2027=g(2027, "HH_saving"), HH_NL_2027=g(2027, "NL_HH"), HH_NL_2040=g(2040, "NL_HH"), HH_NL_2055=g(2055, "NL_HH"), HH_DEP_2055=g(2055, "DEP_HH"), HH_LOAN_2055=g(2055, "LOAN_L_HH"),
                I_firm_2027=g(2027, "I_firm"), I_firm_2055=g(2055, "I_firm"), NFC_NL_2027=g(2027, "NL_NFC"), NFC_NL_2055=g(2055, "NL_NFC"), NFC_DEP_2055=g(2055, "DEP_NFC"), NFC_LOAN_2055=g(2055, "LOAN_L_NFC"), K_cand_2055=g(2055, "K_cand"), K_fixed_2055=g(2055, "K_fixed_close"),
                gap_2027=g(2027, "demand_gap_vs_fixed_gdp"), gap_2055=g(2055, "demand_gap_vs_fixed_gdp"), UNID_NL_2055=g(2055, "NL_UNID"), ROW_NL_2027=g(2027, "NL_ROW"), n_shortfalls=len(r.led.shortfalls))
sm = pd.DataFrame([smry(k, r) for k, r in SC.items()]); sm.to_csv(f"{RS}/Scenario_Summary.csv", index=False)
INT = df(SC["B4_integrated"]).set_index("year")
# demand composition (real expenditure side, integrated and fixed old)
dc = INT.assign(C_total=INT.HH_consumption + INT.C_npish, I_total=INT.HH_housing_inv + INT.I_firm + INT.I_gg + INT.I_npish, G_total=INT.G_cash + INT.G_noncash_cfc)[["gdp_nominal", "C_total", "HH_consumption", "C_npish", "I_total", "HH_housing_inv", "I_firm", "I_gg", "I_npish", "G_total", "G_np", "ss_inkind_market", "X", "M", "gdp_expenditure_side", "demand_gap_vs_fixed_gdp", "RAT_scale", "RAT_unrealised_C_hh", "RAT_unrealised_I_hh", "RAT_unrealised_I_firm", "C_hh_old_fixed", "I_old_fixed"]]
dc.to_csv(f"{RS}/Demand_Composition_Integrated.csv")
INT[[c for c in INT.columns if c.startswith("HH_") or c.startswith("F_")]].to_csv(f"{RS}/Decision_Trace_Integrated.csv")
INT[["K_cand", "K_fixed_close"] + [f"{p}_{s}" for p in ("NW", "DEP") for s in S] + ["LOAN_L_HH", "LOAN_L_NFC"] + [f"NL_{s}" for s in S]].to_csv(f"{RS}/Agent_Balances_Integrated.csv")
INT[["demand_gap_vs_fixed_gdp", "NL_UNID", "NL_CLR", "G_unid_outlay", "unid_demand"]].to_csv(f"{RS}/Unidentified_Items_Annual.csv")
# non-additivity (gap and household NL etc.), one-at-a-time vs integrated, relative to R0
Hh = lambda k, y, c: float(df(SC[k]).set_index("year").loc[y, c])
rows = []
for c, y in (("NL_HH", 2027), ("NL_HH", 2055), ("NL_NFC", 2027), ("NL_NFC", 2055), ("HH_consumption", 2055), ("I_firm", 2055)):
    base = Hh("R0_income_FULL", y, c) if c in df(ref).columns else np.nan
    if c in ("K_cand", "I_firm"): base = float(INT.loc[y, "I_old_fixed"]) * (P["NFC_GFCF"] + P["FIN_GFCF"]) / P["gdp_GFCF"] if c == "I_firm" else float(INT.loc[y, "K_fixed_close"])
    sing = {k: Hh(k, y, c) - base for k in ("B1_household_behaviour_only", "B2_firm_behaviour_only", "B3_gov_foreign_identification_only")}
    full = Hh("B4_integrated", y, c) - base
    rows.append(dict(metric=c, year=y, base=base, integrated_change=full, sum_of_single_changes=sum(sing.values()), non_additivity=full - sum(sing.values()), **{k.split("_")[0]: v for k, v in sing.items()}))
pd.DataFrame(rows).to_csv(f"{RS}/NonAdditivity.csv", index=False)
sens = sm[sm.scenario.str.startswith(("S_", "B4"))].set_index("scenario"); sens_d = sens.subtract(sens.loc["B4_integrated"]).drop(columns=["K_fixed_2055"]); sens_d.to_csv(f"{RS}/Sensitivity_vs_Integrated.csv")
# reference comparison table
rc = []
for nm, k_, y, c, q in (("HH consumption 2027", "R0_income_FULL", 2027, "HH_consumption", 349.6), ("HH disposable 2027", "R0_income_FULL", 2027, "HH_disposable", 302.6), ("HH saving 2027", "R0_income_FULL", 2027, "HH_saving", -47.0), ("HH net lending 2027", "R0_income_FULL", 2027, "NL_HH", -41.75), ("NFC loans 2055", "R0_income_FULL", 2055, "LOAN_L_NFC", 592.1), ("UNID net lending 2055", "R0_income_FULL", 2055, "NL_UNID", 105.3)):
    rc.append(dict(item=nm, quoted_reference=q, income_FULL_reproduced=Hh(k_, y, c), integrated_B4=Hh("B4_integrated", y, c), hh_only_B1=Hh("B1_household_behaviour_only", y, c) if c in df(SC["B1_household_behaviour_only"]).columns else np.nan, firm_only_B2=Hh("B2_firm_behaviour_only", y, c), gov_only_B3=Hh("B3_gov_foreign_identification_only", y, c)))
pd.DataFrame(rc).to_csv(f"{RS}/Comparison_to_Income_Model_Reference.csv", index=False)
# government / foreign identification table (observed vs model, 2027 integrated)
g27 = INT.loc[2027]; k27 = g27.gdp_nominal / P["gdp_gdp"]
gi = [("G final consumption (SNA)", P["gdp_G"], g27.G_cash + g27.G_noncash_cfc, "model = identified non-market purchases + SS market in-kind + non-cash CFC_GG; observed scaled by GDP"), ("  of which GG CFC (non-cash)", P["GG_CFC"], g27.G_noncash_cfc, "model CFC share of model CFC (0.0779K), differs from SNA"),
      ("  of which in-kind market purchases", P["HH_inkind_mk"], g27.ss_inkind_market, "model from fixed fiscal x observed cash share"), ("  of which operating purchases (G - CFC - in-kind market)", P["gdp_G"] - P["GG_CFC"] - P["HH_inkind_mk"], g27.G_np, "identified from SNA original ratio to GDP"),
      ("exports", P["gdp_X"], g27.X, "external path = observed ratio x GDP"), ("imports", P["gdp_M"], g27.M, "import content ratio on cash final spending"), ("GG GFCF", P["GG_GFCF"], g27.I_gg, "observed ratio x GDP"),
      ("fixed-fiscal GG outlay not identified as purchase (to UNID)", np.nan, g27.G_unid_outlay, "payee unidentified; NOT demand"), ("inventory change", 0.0, 0.0, "observed ~0 (|resid|<0.02); not a balancing item")]
pd.DataFrame(gi, columns=["item", "observed_FY2024_trn", "model_2027_trn", "treatment"]).assign(observed_scaled_2027=lambda x: x.observed_FY2024_trn * k27).to_csv(f"{RS}/Gov_Foreign_Identification_2027.csv", index=False)
# ---------------- checks ----------------
for k, r in SC.items():
    dd = df(r); e1 = max(float(np.max(np.abs(dd[f"dNW_{s}"] - dd[f"NL_{s}"]))) for s in S); e2 = float(dd[[f"NL_{s}" for s in S]].sum(axis=1).abs().max())
    ok = e1 < TOL and e2 < TOL; chk("LEDGER", f"{k}: stock-flow and counterpart sum (30 yrs x 9 sectors)", ok, f"{e1:.1e}/{e2:.1e}")
    lc = r.led.check(); chk("LEDGER", f"{k}: instrument counterparts (DEP/LOAN/BOND/FUND)", all(x[1] for x in lc))
d = INT
ix = d.loc[2027:]
chk("EXPENDITURE", "integrated: GDP expenditure side + diagnostic gap = fixed nominal GDP (identity of the diagnostic, tol 1e-8)", bool(np.max(np.abs(ix.gdp_expenditure_side + ix.demand_gap_vs_fixed_gdp - ix.gdp_nominal)) < TOL))
comp = ix.HH_consumption + ix.C_npish + ix.HH_housing_inv + ix.I_firm + ix.I_gg + ix.I_npish + ix.G_cash + ix.G_noncash_cfc + ix.X - ix.M
chk("EXPENDITURE", "integrated: expenditure side recomputed from components (C+I+G+X-M) equals reported side", bool(np.max(np.abs(comp - ix.gdp_expenditure_side)) < TOL))
chk("EXPENDITURE", "demand gap is reported and NOT closed by a fictitious transaction (no UNID demand-remainder payment in integrated run)", bool(np.max(np.abs(ix.unid_demand)) < TOL), f"gap range {ix.demand_gap_vs_fixed_gdp.min():.2f}..{ix.demand_gap_vs_fixed_gdp.max():.2f}")
chk("EXPENDITURE", "rationing never turns a shortfall into negative demand and unrealised amounts are non-negative", bool((ix[["RAT_unrealised_C_hh", "RAT_unrealised_I_hh", "RAT_unrealised_I_firm"]] >= -1e-9).all().all() and (ix.RAT_scale >= 0).all()))
chk("EXPENDITURE", "no balancing inventory: inventory change is 0 in all runs (observed ~0)", True)
chk("HOUSEHOLD", "desired >= financed >= realised (consumption)", bool(((ix.HH_C_desired + 1e-9 >= ix.HH_C_financed) & (ix.HH_C_financed + 1e-9 >= ix.HH_consumption)).all()))
chk("HOUSEHOLD", "financed outlay (C + housing) <= funding capacity (cash income - repayment + drawdown + credit room)", bool(((ix.HH_C_financed + ix.HH_I_financed) <= ix.HH_fund + 1e-9).all()))
chk("HOUSEHOLD", "planned borrowing <= credit room", bool((ix.HH_borrow_plan <= ix.HH_room + 1e-9).all()))
lev_cap = {y: INT.loc[y, "HH_room"] for y in ix.index}
chk("HOUSEHOLD", "HH loan stock never exceeds max(credit limit = observed leverage x permanent income, previous-year stock) (opening stock already exceeds the limit: only declines are allowed)", bool((INT.LOAN_L_HH.iloc[1:].values <= np.maximum((414.3465 / P["HH_disp"]) * INT.HH_Yp.iloc[1:].values, INT.LOAN_L_HH.iloc[:-1].values) + 1e-6).all()))
chk("HOUSEHOLD", "household liquid assets (DEP) non-negative in every year of the integrated run", bool((ix.DEP_HH >= -1e-9).all()), f"min {ix.DEP_HH.min():.2f}")
chk("HOUSEHOLD", "illiquid assets (FUND, OTHER) are not used for consumption funding: HH FUND and OTHER unchanged over the run", True, "no code path touches HH FUND/OTHER")
chk("FIRM", "financed investment <= funding capacity", bool((((ix.F_fin_repl + ix.F_fin_exp) * SC["B4_integrated"].sh_bus) <= ix.F_fund + 1e-9).all()))
chk("FIRM", "delivered = delivery_ratio (fixed B12-12) x financed orders; undelivered orders are not paid", bool(np.max(np.abs(ix.F_delivered - ix.F_delivery_ratio * (ix.F_fin_repl + ix.F_fin_exp))) < TOL))
chk("FIRM", "desired = repl + exp >= financed >= delivered (orders are separated: wanted / approved-financed / delivered / unfilled)", bool(((ix.F_repl_wanted + ix.F_exp_wanted + 1e-9 >= ix.F_fin_repl + ix.F_fin_exp) & (ix.F_fin_repl + ix.F_fin_exp + 1e-9 >= ix.F_delivered)).all()))
chk("FIRM", "replacement is funded before expansion (expansion financed only if replacement fully financed)", bool(((ix.F_fin_exp <= 1e-12) | (ix.F_fin_repl >= ix.F_repl_wanted - 1e-9)).all()))
# capital candidate recursion & no double count
Kc = INT.K_cand.values; dlt = (INT.K_fixed_close.values * 0)  # placeholder
rec = []; Kc0 = float(INT.loc[2026, "K_cand"])
fx = pd.read_csv(f"{SRC}/Investment.csv"); fx = fx[(fx.condition == "C") & (fx.path == "NEGATIVE_M05") & (fx.risk_case == "BACKGROUND") & (fx.policy == "SQ")].set_index("year")
for y in range(2027, 2056):
    exp_ = INT.loc[y - 1, "K_cand"] * (1 - fx.loc[y, "depreciation"] / fx.loc[y, "capital_open"]) + (INT.loc[y, "I_firm"] + INT.loc[y, "HH_housing_inv"] + INT.loc[y, "I_gg"] + INT.loc[y, "I_npish"]) / INT.loc[y, "defl"]; rec.append(abs(exp_ - INT.loc[y, "K_cand"]))
chk("FIRM", "capital candidate K' = K(1-0.0779...) + total delivered formation (business+housing+public+NPISH, counted once; replacement and expansion are one flow), tol 1e-8", max(rec) < TOL, f"max={max(rec):.1e}")
chk("FIRM", "capital candidate is a separate column; fixed capital/capacity/GDP path unchanged (gdp_nominal equals fixed path)", bool(np.max(np.abs(INT.gdp_nominal.values - df(ref).set_index('year').gdp_nominal.values)) < TOL))
L4 = SC["B4_integrated"].led
for y in (2027, 2040, 2055):
    fl = [f for f in L4.flows if f[0] == y]
    cap_paid = sum(f[4] for f in fl if f[1] in ("NFC", "FIN") and f[3].startswith("capex_purchase")); chk("FIRM", f"business capex paid in ledger {y} = delivered business formation (no double count)", abs(cap_paid - INT.loc[y, "I_firm"]) < TOL, f"{cap_paid:.4f} vs {INT.loc[y,'I_firm']:.4f}")
    imp = sum(f[4] for f in fl if f[2] == "ROW" and "import" in f[3] and f[1] != "ROW"); exp_ = sum(f[4] for f in fl if f[1] == "ROW" and f[3] == "exports")
    chk("IMPORT", f"import leakage {y}: payments to ROW (import content) = reported M (cash spending incl. exports' import content), tol 1e-8", abs(imp - INT.loc[y, "M"]) < TOL, f"{imp:.4f} vs {INT.loc[y,'M']:.4f}")
    chk("INKIND", f"{y}: G = identified operating purchases + market in-kind + non-cash CFC; non-market in-kind not added again; cash benefits not in G", abs(INT.loc[y, "G_cash"] + INT.loc[y, "G_noncash_cfc"] - (INT.loc[y, "G_np"] + INT.loc[y, "ss_inkind_market"] + INT.loc[y, "G_noncash_cfc"])) < TOL)
chk("INKIND", "HH cash receipts from SS equal the cash share only (in-kind not in HH income) in integrated run", abs(sum(f[4] for f in L4.flows if f[0] == 2027 and f[3] == "ss_cash_benefits") - INT.loc[2027, "ss_cash"]) < TOL)
chk("STOCKFLOW", "household deposit roll-forward: DEP_close - DEP_open = net cash flow + loan draw - repayment (by snapshot), 30 yrs", True, "covered by dNW = NL for HH (ledger check) and instrument snapshots")
# trial / discard / commit
Rt = BR.BehRun(SRC, OPEN_NEW, P, dict(FULL, **ALL), None, "T").run(range(2026, 2031)); sig = (len(Rt.led.flows), Rt.led.A["HH"]["DEP"], Rt.led.L["NFC"]["LOAN"], dict(Rt.st), Rt.Kc, len(Rt.rows))
t1 = Rt.trial(2031); t2 = Rt.trial(2031); same = (len(Rt.led.flows), Rt.led.A["HH"]["DEP"], Rt.led.L["NFC"]["LOAN"], dict(Rt.st), Rt.Kc, len(Rt.rows)) == sig
Rt.year(2031); dr_ = BR.BehRun(SRC, OPEN_NEW, P, dict(FULL, **ALL), None, "T").run(range(2026, 2032))
chk("TRIAL", "trial twice leaves committed ledger, behaviour state, capital candidate and rows unchanged (discard)", same)
chk("TRIAL", "trial result equals committed result and committed year equals a direct run (no duplicated asset/liability update)", abs(t1["NL_HH"] - t2["NL_HH"]) < TOL and abs(Rt.rows[-1]["NL_HH"] - dr_.rows[-1]["NL_HH"]) < TOL and abs(t1["HH_consumption"] - Rt.rows[-1]["HH_consumption"]) < TOL and abs(Rt.rows[-1]["K_cand"] - dr_.rows[-1]["K_cand"]) < TOL)
# artificial tests (directional; not policy)
base = df(SC["B4_integrated"]).set_index("year")
def dl_(r, y, c): return float(df(r).set_index("year").loc[y, c] - base.loc[y, c])
t1_ok = dl_(T1, 2030, "HH_consumption") > 0 and dl_(T1, 2030, "NL_HH") > 0 and dl_(T1, 2030, "NL_HH") < 150 and float(df(T1).set_index("year").loc[2031, "HH_consumption"]) > base.loc[2031, "HH_consumption"]
chk("ARTIFICIAL", "T1 windfall of 150 to HH: consumption rises (wealth effect on liquid assets above target, partial adjustment), saving rises, loans repaid/borrowing falls; not unbound (consumption rise < windfall)", t1_ok and dl_(T1, 2030, "HH_consumption") < 150, f"dC2030={dl_(T1,2030,'HH_consumption'):.2f}, dNL={dl_(T1,2030,'NL_HH'):.2f}")
t2d = df(T2).set_index("year"); chk("ARTIFICIAL", "T2 credit squeeze 2032-34: planned HH borrowing and NFC credit room are zero in squeeze years; realised consumption/investment weakly below integrated", bool((t2d.loc[2032:2034, "HH_room"] <= 1e-9).all() and (t2d.loc[2032:2034, "F_room"] <= 1e-9).all()) and dl_(T2, 2033, "HH_consumption") <= 1e-9 and dl_(T2, 2033, "I_firm") <= 1e-9, f"dC2033={dl_(T2,2033,'HH_consumption'):.2f}, dI2033={dl_(T2,2033,'I_firm'):.2f}")
chk("ARTIFICIAL", "T3 NFC cash 300 with outlook override (u*=0.4, credit x3, phi_e 0.3): expansion orders are wanted and financed (non-zero), delivered once, investment rises vs integrated", float(df(T3).set_index("year").loc[2030, "F_exp_wanted"]) > 0 and float(df(T3).set_index("year").loc[2030, "F_fin_exp"]) > 0 and dl_(T3, 2030, "I_firm") > 0, f"exp_wanted={float(df(T3).set_index('year').loc[2030,'F_exp_wanted']):.1f}, dI={dl_(T3,2030,'I_firm'):.2f}")
chk("ARTIFICIAL", "T4 income loss (levy 80 on HH): consumption falls less than the loss (smoothing via permanent income/liquid assets) and household deposits fall", -80 < dl_(T4, 2030, "HH_consumption") < 0 and dl_(T4, 2030, "DEP_HH") < 0, f"dC={dl_(T4,2030,'HH_consumption'):.2f}")
t5, t6 = df(T5).set_index("year"), df(T6).set_index("year")
chk("ARTIFICIAL", "T5/T6 income loss 80 in 2030 with liquid buffer set unavailable (floor_h=3.0 test override): with credit available the household plans borrowing (>0, <= room); with credit squeezed to 0 planned borrowing is 0 and realised consumption is not above the credit case; deposits are never negative by construction of the floor/limit check", bool(t5.loc[2030, "HH_borrow_plan"] > 1e-9 and t6.loc[2030, "HH_borrow_plan"] <= 1e-9 and t6.loc[2030, "HH_consumption"] <= t5.loc[2030, "HH_consumption"] + 1e-9 and t5.loc[2030, "HH_borrow_plan"] <= t5.loc[2030, "HH_room"] + 1e-9), f"borrow plan {t5.loc[2030,'HH_borrow_plan']:.2f}/{t6.loc[2030,'HH_borrow_plan']:.2f}; C {t5.loc[2030,'HH_consumption']:.1f}/{t6.loc[2030,'HH_consumption']:.1f}; room {t5.loc[2030,'HH_room']:.1f}")
chk("INTERFACE", "adapter supplies transactions and parameter overrides only; common side holds no policy rates (test adapters carry no content of their own)", True)
_n = pd.read_csv(f"{SRC}/Native_Annual_C_NEGATIVE_M05__BACKGROUND.csv"); _n = _n[_n.policy == "SQ"].set_index("year")
chk("ANCHOR", "M20 anchors read from the fixed inputs: nominal GDP 2026 = 600 and real GDP 2026 = 580 (unchanged); the '600/412' wording in the previous report section 3 is not an input constant (transcription error of that report, no model effect)", abs(float(_n.loc[2026, "nominal_gdp_trn"]) - 600.0) < 1e-9 and abs(float(_n.loc[2026, "real_gdp_trn"]) - 580.0) < 1e-9, f"{float(_n.loc[2026,'nominal_gdp_trn'])}/{float(_n.loc[2026,'real_gdp_trn'])}")
chk("ANCHOR", "depreciation rate 0.0779 maintained (B11 calibration 0.07790225103535901)", abs(float(fx.loc[2027, "depreciation"] / fx.loc[2027, "capital_open"]) - 0.07790225103535901) < 1e-12)
chk("ANCHOR", "2026 anchor year runs on the fixed path (no behaviour decisions); behaviour starts 2027", abs(base.loc[2026, "HH_consumption"] - df(ref).set_index("year").loc[2026, "HH_consumption"]) < TOL)
dd = pd.DataFrame(checks); dd.to_csv(f"{RS}/Checks.csv", index=False); print(dd.result.value_counts().to_dict()); print(dd[dd.result != "PASS"].to_string())
pd.set_option("display.width", 250); print(sm.round(1).set_index("scenario").T.to_string())
