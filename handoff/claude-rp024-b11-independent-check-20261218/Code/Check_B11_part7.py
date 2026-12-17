"""Part 7: B10-2 transmission, B10-3 price recursion and B11 capital parameters on the NATIVE ledger columns of my own re-execution.
Relations are written from the B10-2/B10-3/B11 reports' wording (not copied from delivered code). Usage: Check_B11_part7.py OUT WORKDIR [WORKDIR...]"""
import sys, os, glob, warnings
warnings.filterwarnings("ignore")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from Common import *
OUT, WORKS = sys.argv[1], sys.argv[2:]
K0 = 2.8387741187228124 * 580; DELTA = 0.07790225103535901; CAPS = 0.2576219467189541
agg = {}
def A_(i, name, a, b, atol=TOL_ABS, rtol=TOL_REL):
    ok, mx, n = close(a, b, atol, rtol); s = agg.setdefault(i, dict(name=name, ok=True, mx=0.0, n=0, dirs=0)); s["ok"] &= ok; s["mx"] = max(s["mx"], mx); s["n"] += n
exc = []
for W in WORKS:
    for nd in sorted(glob.glob(f"{W}/native/*")):
        tag = os.path.basename(nd)
        f = f"{nd}/Annual_BASE.csv"
        if not os.path.exists(f"{nd}/Validation.json"): rec(f"N-{tag}", "native output present", "未検証", None, "run not finished"); continue
        a = pd.read_csv(f); a = a[a.scenario == "BASE"].sort_values(["condition", "path", "policy", "risk_case", "year"]).reset_index(drop=True)
        g = a.groupby(["condition", "path", "policy", "risk_case"]); m = a.year > 2027; m1 = a.year > 2026
        cw, ce = a.b5_b102_current_weakness, a.b5_b102_current_expansion
        pw = np.minimum(g.b5_b102_current_weakness.shift(1), g.b5_b102_current_weakness.shift(2)).fillna(0)
        pe = np.minimum(g.b5_b102_current_expansion.shift(1), g.b5_b102_current_expansion.shift(2)).fillna(0)
        A_("N1", "prevailing weakness / expansion = min of the previous two annual observations", pd.concat([a.b5_b10_prevailing_weakness, a.b5_b10_prevailing_expansion]), pd.concat([pw, pe]), 1e-12)
        A_("N2", "demand shift = authorized - 0.15 x previous real GDP (B11 pre-existing envelope)", a.b5_b10_demand_shift[m1], (a.b5_b10_ordinary_authorized - a.b5_b10_b11_preexisting_demand_envelope)[m1], 1e-9)
        A_("N2b", "pre-existing demand envelope = 0.15 x previous-year real GDP", a.b5_b10_b11_preexisting_demand_envelope[m1], 0.15 * g.real_gdp_trn.shift(1)[m1], 1e-9)
        A_("N3", "ordinary wanted = ordinary finance x (0.9 - min(2 x weakness, 35pt) + min(2 x expansion, 10pt))", a.b5_b10_ordinary_wanted[m1], (a.b5_b10_ordinary_finance * (0.9 - np.minimum(2 * a.b5_b10_prevailing_weakness, 0.35) + np.minimum(2 * a.b5_b10_prevailing_expansion, 0.10)))[m1], 1e-9)
        A_("N4", "authorized = min(wanted, funding cap) and unfunded = max(wanted - cap, 0)", pd.concat([a.b5_b10_ordinary_authorized[m1], a.b5_b10_ordinary_unfunded[m1]]), pd.concat([np.minimum(a.b5_b10_ordinary_wanted, a.b5_b10_ordinary_funding_cap)[m1], np.maximum(a.b5_b10_ordinary_wanted - a.b5_b10_ordinary_funding_cap, 0)[m1]]), 1e-9)
        A_("N5", "skill factor = 1 - min(0.10 x prevailing weakness, 0.5%)", a.b5_b10_skill_factor[m1], (1 - np.minimum(0.10 * a.b5_b10_prevailing_weakness, 0.005))[m1], 1e-12)
        idle = (1 - a.b5_b102_utilization).clip(lower=0); dec = np.maximum(-a.b5_b102_sales_growth, -a.b5_b102_order_growth).clip(lower=0)
        A_("N6", "weakness signal = min(idle capacity, larger of realized-sales decline and desired-demand decline)", cw[m1], np.minimum(idle, dec)[m1], 1e-12)
        A_("N7", "replacement shortfall = max(depreciation - realized formation, 0)", a.b5_b102_replacement_shortfall[m1], np.maximum(a.b5_b10_depreciation - a.b5_b10_formation, 0)[m1], 1e-6)
        A_("N8", "no extra disposal of capital", a.b5_b102_extra_disposal.fillna(0), np.zeros(len(a)), 1e-12)
        A_("N9", "ledger depreciation = 0.0779 x opening capital (B11 parameter)", a.b5_b10_depreciation[m1], DELTA * a.b5_b10_capital_open[m1], 1e-9)
        l0 = g.b5_b10_labor.transform("first")
        sup = 580 * a.b5_b10_technology * a.b5_b10_disruption * (np.maximum(a.b5_b10_capital_open - a.b5_b10_damage, 0) / K0) ** 0.35 * (a.b5_b10_labor / l0) ** 0.65
        A_("N10", "native supply = 580 x tech x shock x ((K-damage)/K0)^0.35 x (L/L0)^0.65 with K0 = 2.8388 x 580", a.b5_b10_capacity[m1], sup[m1], 1e-9, 1e-8)
        A_("N11", "ordinary finance = 0.2576 x previous real GDP", a.b5_b10_ordinary_finance[m1], (CAPS * g.real_gdp_trn.shift(1))[m1], 1e-9)
        odd = (a.b5_b10_before_price_funding_cap - CAPS * g.real_gdp_trn.shift(1)).abs()[m1] > 1e-6
        if odd.any(): exc.append((tag, int(odd.sum())))
        # price recursion (B10-3)
        comp = a.b5_b7_external_log_inflation + a.b5_b7_inertia_log_inflation + a.b5_b7_demand_log_inflation + a.b5_b7_idle_log_inflation + a.b5_b7_cost_log_inflation + a.b5_b7_productivity_log_inflation + a.b5_b7_shock_log_inflation
        A_("P1", "log inflation = sum of seven components (external, inertia, demand, idle, cost, productivity, shock)", a.b5_b7_log_inflation[m1], comp[m1], 1e-9)
        A_("P2", "adjusted deflator(t) = adjusted deflator(t-1) x exp(log inflation)", a.b5_b7_adjusted_deflator[m1], (g.b5_b7_adjusted_deflator.shift(1) * np.exp(a.b5_b7_log_inflation))[m1], 1e-9, 1e-9)
        A_("P3", "external reference enters at 0.5 x ln(1.02) per year (2% reference)", a.b5_b7_external_log_inflation[m1], 0.5 * np.log(1.02), 1e-12)
        A_("P4", "GDP deflator in the ledger = adjusted deflator (one price state; no second price path multiplied)", a.implicit_gdp_deflator, a.b5_b7_adjusted_deflator, 1e-12, 1e-12)
for i, s in agg.items(): rec(i, s["name"], "PASS" if s["ok"] else "FAIL", s["mx"], f"n={s['n']}")
rec("N11x", "native ordinary funding base exceptions (A/N3 demand-bound years; rows where before-price cap != 0.2576 x previous GDP) (INFO)", "INFO", None, f"{exc}")
save(OUT, "Checks_B11_part7")
