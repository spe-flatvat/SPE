"""Independent check part 3: reuse checks (B9 recovery, B10-3/4 sensitivities), baseline identities,
and the economic-structure decomposition tables (implementation vs interpretation kept apart).
Usage: python3 -I Check_B10_part3.py TARGET_DIR B9_DIR B103_DIR B104_DIR OUT_DIR"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from Common import *

T, B9D, B103D, B104D, OUT = sys.argv[1:6]
A = load(T)
KEY = ["condition", "path", "risk_case", "policy", "year"]
SER = pd.read_csv(f"{T}/Series_Summary.csv"); SER["pathf"] = SER.condition + "_" + SER.path
mine = pd.read_csv(f"{OUT}/Recomputed_Series_Summary.csv")

# ---- identities between the three baselines
m = mine.copy()
chk("T01", "signed vs SQ-peacetime = signed vs own peacetime + (own peacetime - SQ peacetime)", m.signed_sq_bg, m.signed_own_bg + m.signed_bg_level_vs_sq, atol=1e-6)
chk("T02", "crisis level vs B9 = background level vs B9 + change of crisis gap vs B9", m.signed_level_vs_b9, m.signed_bg_level_vs_b9 + m.signed_crisis_gap_change_vs_b9, atol=1e-6)
# B9 recovery years reuse
b9s = pd.read_csv(f"{B9D}/Series_Summary.csv"); b9s = b9s[b9s.model == "b9"].copy(); b9s["pathf"] = b9s.condition + "_" + b9s.path
d = SER[(SER["mode"] == "B9") & (SER.risk_case != "BACKGROUND")].merge(b9s[b9s.risk_case != "BACKGROUND"], on=["pathf", "risk_case", "policy"], suffixes=("", "_b9"))
okc = 0
for a, b in (("physical_clear_year", "physical_clear_year_b9"), ("gdp_recovery_year", "gdp_recovery_year_b9"), ("household_recovery_year", "household_recovery_year_b9"), ("fiscal_recovery_year", "fiscal_flow_recovery_year")):
    x, y = d[a], d[b]; eq = ((x == y) | (x.isna() & y.isna()))
    rec(f"T03-{a}", f"B9-mode rows of the B10-5 summary carry the fixed B9 {a}", "PASS" if eq.all() else "FAIL", None, f"match {int(eq.sum())}/{len(eq)}")
chk("T04", "B9-mode real GDP 2055 equals fixed B9", d.gdp2055, d.real_gdp_2055, atol=1e-8)

# ---- B10-3 / B10-4 sensitivity reuse
sens = pd.read_csv(f"{T}/Sensitivity.csv")
b4c = pd.read_csv(f"{B104D}/Annual_Controls_Sensitivity.csv")
bad = []; mx = 0; n = 0
for mode in ("OFF", "LOW", "HIGH", "P3", "P3OFF"):
    s = sens[(sens["mode"] == mode) & (sens.source == "B104_FIXED")]
    o = b4c[(b4c["mode"] == mode) & (b4c.year == 2055)]
    z = s.merge(o, on=["condition", "path", "risk_case", "policy"], suffixes=("", "_o"))
    ok, m1, k = close(z.gdp2055, z.real_gdp_trn, atol=1e-8); mx = max(mx, m1); n += k
    if not ok: bad.append(mode)
rec("X01", "Sensitivity.csv B10-4 rows (OFF/LOW/HIGH/P3/P3OFF, 15 series) = fixed B10-4 control annual 2055 real GDP", "PASS" if not bad else "FAIL", mx, f"n={n} bad={bad}")
bad = []; mx = 0; n = 0
for pct, nm in ((0, "P0"), (1, "P1"), (3, "P3")):
    p = pd.read_csv(f"{B103D}/Sensitivity_{nm}.csv"); p = p[p.year == 2055]
    s = sens[(sens.source == "B103_FIXED") & (sens.reference_pct == pct)]
    z = s.merge(p, on=["condition", "path", "risk_case", "policy"], suffixes=("", "_o"))
    ok, m1, k = close(z.gdp2055, z.real_gdp_trn, atol=1e-8); mx = max(mx, m1); n += k
    if not ok: bad.append(nm)
rec("X02", "Sensitivity.csv B10-3 reference 0/1/3% rows = fixed B10-3 sensitivity annual 2055 real GDP", "PASS" if not bad else "FAIL", mx, f"n={n} bad={bad}")
# 2% and ON rows vs this deliverable
on = A[("C_NEGATIVE_M05", "ON")]; off = A[("C_NEGATIVE_M05", "OFF")]
z = sens[(sens["mode"] == "ON") & (sens.source == "ON")].merge(on[on.year == 2055], on=["condition", "path", "risk_case", "policy"])
chk("X03", "Sensitivity.csv ON rows = this deliverable 2055", z.gdp2055, z.real_gdp_trn, atol=1e-8)

# ---- economic structure tables (2055 and path summaries)
rows = []
for p in PATHS:
    for m in ("OFF", "ON"):
        d = A[(p, m)]; b = A[(p, "B9")]
        cap = pd.read_csv(f"{T}/Capital_{p}_{m}.csv")
        for (risk, pol), g in d.groupby(["risk_case", "policy"]):
            r = g[g.year == 2055].iloc[0]
            r9 = b[(b.risk_case == risk) & (b.policy == pol) & (b.year == 2055)].iloc[0]
            c = cap[(cap.risk_case == risk) & (cap.policy == pol)].set_index("year")
            c26 = c.loc[2026]; c55 = c.loc[2055]
            lab = (c55.labor / c26.labor) ** 0.65
            kt = ((c55.capital_open - c55.damage) / 1740) ** 0.35
            net = (c.formation - c.depreciation)[c.index > 2026]
            rows.append(dict(path=p, mode=m, risk_case=risk, policy=pol,
                real_b9=r9.real_gdp_trn, real_b10=r.real_gdp_trn, real_change=r.real_gdp_trn - r9.real_gdp_trn,
                desired_b9=r9.desired_real_trn, desired_b10=r.desired_real_trn, supply_b9=r9.supply_potential_real_trn, supply_b10=r.supply_potential_real_trn,
                binding_b9="supply" if r9.desired_real_trn > r9.supply_potential_real_trn + 1e-9 else "demand",
                binding_b10="supply" if r.desired_real_trn > r.supply_potential_real_trn + 1e-9 else "demand",
                tech_factor=c55.technology, direct_shock_factor=c55.disruption, capital_factor=kt, labor_factor=lab,
                capital_ratio_2055=c55.capital_open / 1740, cum_net_formation=net.sum(), mean_formation_over_depreciation=(c.formation / c.depreciation.replace(0, np.nan))[c.index > 2026].mean(),
                price_index_2055=r.price_index, nominal_2055=r.nominal_gdp_trn))
dec = pd.DataFrame(rows); dec.to_csv(f"{OUT}/Structure_Decomposition_2055.csv", index=False)
# check: supply identity reproduces the supply from the four factors
chk("E01", "2055 supply = 580 x tech x direct shock x capital factor x labor factor (recomputed from factors)", dec.supply_b10, 580 * dec.tech_factor * dec.direct_shock_factor * dec.capital_factor * dec.labor_factor, rtol=1e-8)
off = dec[dec["mode"] == "OFF"]
bg = off[off.risk_case == "BACKGROUND"]
bg[["path", "policy", "real_b9", "real_b10", "binding_b9", "binding_b10", "capital_ratio_2055", "mean_formation_over_depreciation", "cum_net_formation", "tech_factor", "labor_factor", "capital_factor"]].to_csv(f"{OUT}/Peacetime_Capital_Path.csv", index=False)
rec("E02", "peacetime capital: ratio K2055/1740 and mean formation/depreciation by path-policy (structure, not a data error)", "INFO", None,
    "; ".join(f"{r.path[:6]}/{r.policy}: K={r.capital_ratio_2055:.2f}, F/D={r.mean_formation_over_depreciation:.2f}" for r in bg.itertuples()))
# binding-side changes
chg = off[(off.binding_b9 != off.binding_b10)]
chg[["path", "risk_case", "policy", "binding_b9", "binding_b10"]].to_csv(f"{OUT}/Binding_Side_Change_2055.csv", index=False)
rec("E03", "series whose binding side (demand vs supply) at 2055 changed from B9 to B10-5 OFF", "INFO", None, f"{len(chg)} of {len(off)}")

# crisis above own peacetime (N3 etc.)
cnt = []
for p in PATHS:
    d = A[(p, "OFF")]
    for (risk, pol), g in d.groupby(["risk_case", "policy"]):
        if risk == "BACKGROUND": continue
        own = d[(d.risk_case == "BACKGROUND") & (d.policy == pol)].set_index("year").real_gdp_trn
        x = g.set_index("year")
        diff = x.real_gdp_trn - own
        cnt.append(dict(path=p, risk_case=risk, policy=pol, years_crisis_above_peacetime=int((diff > 1e-9).sum()), max_excess=float(diff.max()),
                        years_demand_bound_crisis=int((x.unmet_demand_real_trn <= 1e-9).sum()),
                        demand_bound_and_above=int(((diff > 1e-9) & (x.unmet_demand_real_trn <= 1e-9)).sum())))
cn = pd.DataFrame(cnt); cn.to_csv(f"{OUT}/Crisis_Above_Peacetime.csv", index=False)
rec("E04", "years in which crisis real GDP exceeds the same policy's peacetime (OFF)", "INFO", None, cn.groupby("policy").years_crisis_above_peacetime.sum().to_dict().__repr__())
rec("E05", "of those, years that are also demand-bound (no unmet demand) - supports the 'reconstruction demand lifts a demand-bound economy' reading", "INFO", None, cn.groupby("policy").demand_bound_and_above.sum().to_dict().__repr__())

# price: realized inflation vs 2% external reference
pi = []
for p in PATHS:
    for m in ("OFF", "ON"):
        pr = pd.read_csv(f"{T}/Price_{p}_{m}.csv")
        bg = pr[(pr.risk_case == "BACKGROUND")]
        for pol, g in bg.groupby("policy"):
            g = g.sort_values("year")
            pi.append(dict(path=p, mode=m, policy=pol, mean_log_inflation_2027_2055=g.log_inflation[g.year > 2026].mean(), cagr_adjusted=(g.adjusted_deflator.iloc[-1] / g.adjusted_deflator.iloc[0]) ** (1 / 29) - 1,
                           cagr_base=(g.base_deflator.iloc[-1] / g.base_deflator.iloc[0]) ** (1 / 29) - 1))
pd.DataFrame(pi).to_csv(f"{OUT}/Peacetime_Price_Summary.csv", index=False)
x = pd.DataFrame(pi)
rec("E06", "peacetime realized inflation (CAGR 2026-2055) vs the external reference 2% / base deflator", "INFO", None, "; ".join(f"{r.path[:6]}/{r.policy}: realized {100*r.cagr_adjusted:.2f}% base {100*r.cagr_base:.2f}%" for r in x[x["mode"] == "OFF"].itertuples()))
save(OUT, "Checks_part3")
