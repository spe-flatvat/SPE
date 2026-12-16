"""Part 4: interpretation support tables (hypotheses are labelled as such). Usage: Check_B10_part4.py TARGET_DIR OUT_DIR"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from Common import *
T, OUT = sys.argv[1:3]
A = load(T); KEY = ["condition", "path", "risk_case", "policy", "year"]
# N3 C/-0.5: compound vs peacetime
cap = pd.read_csv(f"{T}/Capital_C_NEGATIVE_M05_OFF.csv"); an = A[("C_NEGATIVE_M05", "OFF")]
m = cap.merge(an[KEY + ["real_gdp_trn", "supply_potential_real_trn", "desired_real_trn"]], on=KEY)
m["utilization"] = m.real_gdp_trn / m.supply_potential_real_trn
rows = []
for pol in ("SQ", "F", "N3"):
    bg = m[(m.policy == pol) & (m.risk_case == "BACKGROUND")].set_index("year"); cp = m[(m.policy == pol) & (m.risk_case == "COMPOUND")].set_index("year")
    for y in range(2026, 2056):
        rows.append(dict(policy=pol, year=y, bg_formation=bg.formation[y], cp_formation=cp.formation[y], bg_capital_close=bg.capital_close[y], cp_capital_close=cp.capital_close[y],
                         bg_utilization=bg.utilization[y], cp_utilization=cp.utilization[y], bg_real=bg.real_gdp_trn[y], cp_real=cp.real_gdp_trn[y], bg_supply=bg.supply_potential_real_trn[y], cp_supply=cp.supply_potential_real_trn[y]))
tr = pd.DataFrame(rows); tr.to_csv(f"{OUT}/Compound_vs_Peacetime_Trace_C_NEG.csv", index=False)
for pol in ("SQ", "F", "N3"):
    t = tr[tr.policy == pol]
    rec(f"I01-{pol}", "C/-0.5% OFF: compound vs peacetime - cumulative realized formation, 2055 capital, mean utilization 2030-2055", "INFO", None,
        f"formation cum {t.cp_formation.sum():.1f} vs {t.bg_formation.sum():.1f}; K2055 {t.cp_capital_close.iloc[-1]:.0f} vs {t.bg_capital_close.iloc[-1]:.0f}; utilization {t[t.year>=2030].cp_utilization.mean():.3f} vs {t[t.year>=2030].bg_utilization.mean():.3f}")
# A vs C peacetime
rows = []
for pol in ("SQ", "F", "N3"):
    a = pd.read_csv(f"{T}/Capital_A_NEGATIVE_M05_OFF.csv"); c = cap
    for nm, d, an_ in (("A", a, A[("A_NEGATIVE_M05", "OFF")]), ("C", c, an)):
        x = d[(d.policy == pol) & (d.risk_case == "BACKGROUND") & (d.year == 2055)].iloc[0]
        y = an_[(an_.policy == pol) & (an_.risk_case == "BACKGROUND") & (an_.year == 2055)].iloc[0]
        rows.append(dict(condition=nm, policy=pol, legacy_demand_core=x.legacy_demand_core, desired=x.desired, supply=x.capacity, real=y.real_gdp_trn, tech=x.technology, capital_close=x.capital_close,
                         binding="demand" if x.desired < x.capacity else "supply"))
ac = pd.DataFrame(rows); ac.to_csv(f"{OUT}/A_vs_C_Peacetime_2055.csv", index=False)
rec("I02", "peacetime 2055: A vs C legacy demand core, desired, supply, binding side", "INFO", None, "; ".join(f"{r.condition}/{r.policy}: core {r.legacy_demand_core:.0f} desired {r.desired:.0f} supply {r.supply:.0f} {r.binding}" for r in ac.itertuples()))
# neutral investment structure: ordinary envelope vs depreciation
for p in PATHS:
    c_ = pd.read_csv(f"{T}/Capital_{p}_OFF.csv"); c_ = c_[(c_.risk_case == "BACKGROUND") & (c_.policy == "SQ")].set_index("year")
    ratio = (c_.formation / c_.depreciation.replace(0, np.nan)).loc[2027:2035]
    rec(f"I03-{p}", "SQ peacetime: realized formation / depreciation, 2027-2035 mean (a value below 1 means net capital decline from the start)", "INFO", None, f"{ratio.mean():.3f}; K2055/K2026 = {c_.capital_close[2055]/1740:.3f}; ordinary cap/GDP 2027 = {c_.ordinary_funding_cap[2027]/580:.3f}")
# old price basis vs realized price at 2055 (the part of fixed SQ fiscal / pension-care / medical / VAT contracts that still runs on the old basis)
rows = []
for p in PATHS:
    for m in ("OFF", "ON"):
        pr = pd.read_csv(f"{T}/Price_{p}_{m}.csv"); z = pr[pr.year == 2055]
        for r in z.itertuples():
            rows.append(dict(path=p, mode=m, risk_case=r.risk_case, policy=r.policy, adjusted_over_base_2055=r.adjusted_deflator / r.base_deflator, contract_over_adjusted_2055=r.contract_price / r.adjusted_deflator, finance_price_factor_2055=r.finance_price_factor))
pb = pd.DataFrame(rows); pb.to_csv(f"{OUT}/Price_Base_Divergence_2055.csv", index=False)
q = pb[(pb["mode"] == "OFF") & (pb.risk_case == "BACKGROUND")]
rec("I04", "2055 realized price level / old 2% base price level (peacetime, OFF); values below 1 mean fixed old-basis nominal items outgrow the realized price", "INFO", None, "; ".join(f"{r.path[:6]}/{r.policy}: {r.adjusted_over_base_2055:.3f}" for r in q.itertuples()))
rec("I05", "2055 contract price / realized deflator (peacetime, OFF)", "INFO", None, "; ".join(f"{r.path[:6]}/{r.policy}: {r.contract_over_adjusted_2055:.3f}" for r in q.itertuples()))
save(OUT, "Checks_part4")
