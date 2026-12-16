"""Part 7: B10-2 / B10-1 transmission relations on the native ledger columns of my own re-execution, using relations written
from the B10-2 report text (not copied from the delivered code). Usage: Check_B10_part7.py WORK OUT"""
import sys, os, warnings
warnings.filterwarnings("ignore")
sys.path.insert(0, os.path.dirname(__file__))
from Common import *
W, OUT = sys.argv[1:3]
dirs = [(f"{W}/representative/{m}", f"rep-{m}") for m in ("OFF", "ON")] + [(f"{W}/runs/{r}_{m}", f"{r}-{m}") for r in PATHS for m in ("OFF", "ON")]
for d, tag in dirs:
    f = f"{d}/Annual_BASE.csv"
    if not os.path.exists(f): rec(f"N-{tag}", "native output present", "未検証", None, "run not finished"); continue
    a = pd.read_csv(f).sort_values(["condition", "path", "policy", "risk_case", "year"]).reset_index(drop=True)
    g = a.groupby(["condition", "path", "policy", "risk_case"])
    m = a.year > 2027
    cw, ce = a.b5_b102_current_weakness, a.b5_b102_current_expansion
    pw = np.minimum(g.b5_b102_current_weakness.shift(1), g.b5_b102_current_weakness.shift(2)).fillna(0)
    pe = np.minimum(g.b5_b102_current_expansion.shift(1), g.b5_b102_current_expansion.shift(2)).fillna(0)
    chk(f"N1-{tag}", "prevailing weakness / expansion = minimum of the two previous annual observations", pd.concat([a.b5_b10_prevailing_weakness, a.b5_b10_prevailing_expansion]), pd.concat([pw, pe]), atol=1e-12)
    cap = a.b5_b10_before_price_funding_cap
    shift = cap * (-0.10 - np.minimum(2 * a.b5_b10_prevailing_weakness, 0.35) + np.minimum(2 * a.b5_b10_prevailing_expansion, 0.10))
    chk(f"N2-{tag}", "ordinary demand shift = authorized - cap (the realized deviation from the old 15% envelope)", a.b5_b102_current_weakness * 0 + a.b5_b10_demand_shift, a.b5_b10_ordinary_authorized - cap, atol=1e-9)
    chk(f"N2a-{tag}", "ordinary wanted = cap x (1 - 10% neutral - min(2 x weakness, 35pt) + min(2 x expansion, 10pt))", a.b5_b10_ordinary_wanted[a.year > 2026], (cap + shift)[a.year > 2026], atol=1e-9)
    rec(f"N2b-{tag}", "years in which the funding cap (prior profit proxy / price term) binds below the wanted investment", "INFO", None, f"{int((a.b5_b10_ordinary_unfunded > 1e-9).sum())} of {len(a)} rows; max unfunded {a.b5_b10_ordinary_unfunded.max():.3f}")
    chk(f"N3-{tag}", "skill/labor maintenance factor = 1 - min(0.10 x prevailing weakness, 0.5%)", a.b5_b10_skill_factor[a.year > 2026], (1 - np.minimum(0.10 * a.b5_b10_prevailing_weakness, 0.005))[a.year > 2026], atol=1e-12)
    chk(f"N4-{tag}", "ordinary wanted = cap + shift ; authorized = min(wanted, funding cap)", pd.concat([a.b5_b10_ordinary_wanted[m], a.b5_b10_ordinary_authorized[m]]), pd.concat([(cap + shift)[m], np.minimum(a.b5_b10_ordinary_wanted, a.b5_b10_ordinary_funding_cap)[m]]), atol=1e-9)
    idle = (1 - a.b5_b102_utilization).clip(lower=0); dec = np.maximum(-a.b5_b102_sales_growth, -a.b5_b102_order_growth).clip(lower=0)
    chk(f"N5-{tag}", "weakness signal = min(idle capacity, larger of realized-sales decline and desired-demand decline)", cw[a.year > 2026], np.minimum(idle, dec)[a.year > 2026], atol=1e-12)
    gp = g.real_gdp_trn.shift(1)
    chk(f"N6-{tag}", "ordinary funding cap before price = 15% of previous-year real GDP", cap[m], (0.15 * gp)[m], atol=1e-9)
    chk(f"N7-{tag}", "replacement shortfall = max(depreciation - realized formation, 0) (not deducted again)", a.b5_b102_replacement_shortfall[a.year > 2026], np.maximum(a.b5_b10_depreciation - a.b5_b10_formation, 0)[a.year > 2026], atol=1e-6)
    chk(f"N8-{tag}", "no-extra-disposal: weak years do not remove capital beyond depreciation/damage (extra disposal = 0)", a.b5_b102_extra_disposal.fillna(0), np.zeros(len(a)), atol=1e-12)
    chk(f"N9-{tag}", "ledger depreciation is 5% of opening capital", a.b5_b10_depreciation[a.year > 2026], 0.05 * a.b5_b10_capital_open[a.year > 2026], atol=1e-9)
    # B10-1 supply from native columns
    l0 = g.b5_b10_labor.transform("first")
    sup = 580 * a.b5_b10_technology * a.b5_b10_disruption * (np.maximum(a.b5_b10_capital_open - a.b5_b10_damage, 0) / 1740) ** 0.35 * (a.b5_b10_labor / l0) ** 0.65
    chk(f"N10-{tag}", "native supply capacity = 580 x tech x shock x ((K-damage)/1740)^0.35 x (L/L0)^0.65", a.b5_b10_capacity[a.year > 2026], sup[a.year > 2026], rtol=1e-8)
    chk(f"N11-{tag}", "ordinary investment authorized cannot exceed the funding cap; unfunded >= 0", a.b5_b10_ordinary_unfunded, np.maximum(a.b5_b10_ordinary_wanted - a.b5_b10_ordinary_funding_cap, 0), atol=1e-9)
save(OUT, "Checks_part7")
