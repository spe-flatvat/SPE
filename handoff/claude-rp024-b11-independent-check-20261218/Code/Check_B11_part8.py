"""Part 8: mechanism decomposition of the method difference (peacetime 2055) and accounting-closure scope, from delivered ledgers.
Usage: Check_B11_part8.py T OUT"""
import sys, os, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from Common import *
T, OUT = sys.argv[1], sys.argv[2]
K0 = 2.8387741187228124 * 580
rows = []
for p in PATHS:
    for pol in POL:
        u = pd.read_csv(f"{T}/Investment/B113_uniform__{p}__BACKGROUND.csv"); r = pd.read_csv(f"{T}/Investment/B113_reallocation__{p}__BACKGROUND.csv")
        au = pd.read_csv(f"{T}/Annual/{p}__B113_uniform__BACKGROUND.csv"); ar = pd.read_csv(f"{T}/Annual/{p}__B113_reallocation__BACKGROUND.csv")
        g = lambda d: d[d.policy == pol].set_index("year")
        iu, ir, xu, xr = g(u), g(r), g(au), g(ar)
        cap_effect = 0.35 * np.log((ir.capital_open[2055] - ir.damage[2055]) / (iu.capital_open[2055] - iu.damage[2055]))
        lab_effect = 0.65 * np.log(ir.labor_index[2055] / iu.labor_index[2055]); tech = np.log(ir.technology[2055] / iu.technology[2055])
        ds = xr.supply_potential_real_trn[2055] - xu.supply_potential_real_trn[2055]
        rows.append(dict(route=p, policy=pol, dK_open_2055=ir.capital_open[2055] - iu.capital_open[2055], dK_pct=100 * (ir.capital_open[2055] / iu.capital_open[2055] - 1), dSupply_2055=ds, dlnSupply_capital=cap_effect, dlnSupply_labor=lab_effect, dlnSupply_tech=tech,
            dlnSupply_total=np.log(xr.supply_potential_real_trn[2055] / xu.supply_potential_real_trn[2055]), dGDP_2055=xr.real_gdp_trn[2055] - xu.real_gdp_trn[2055], dConsumption_2055=xr.consumption_real_trn[2055] - xu.consumption_real_trn[2055],
            cum_transfer=float(ir.allocation_transfer.fillna(0).sum()), cum_dConsumption=float((xr.consumption_real_trn - xu.consumption_real_trn).sum()), cum_dGDP=float((xr.real_gdp_trn - xu.real_gdp_trn).sum()),
            supply_bound_years_u=int((xu.binding == "SUPPLY").sum()), supply_bound_years_r=int((xr.binding == "SUPPLY").sum()), mean_util_u=float((xu.real_gdp_trn / xu.supply_potential_real_trn).iloc[1:].mean()), mean_util_r=float((xr.real_gdp_trn / xr.supply_potential_real_trn).iloc[1:].mean())))
D = pd.DataFrame(rows); D.to_csv(f"{OUT}/Mechanism_Decomposition_Peacetime_B11.csv", index=False)
rec("X01", "decomposition identity: ln(supply_realloc/supply_uniform) = capital + labor + technology terms (peacetime 2055, 9 series)", "PASS" if np.allclose(D.dlnSupply_capital + D.dlnSupply_labor + D.dlnSupply_tech, D.dlnSupply_total, atol=1e-9) else "FAIL", float((D.dlnSupply_capital + D.dlnSupply_labor + D.dlnSupply_tech - D.dlnSupply_total).abs().max()), "")
c = D[D.route == "C_NEGATIVE_M05"]
rec("X02", "C/-0.5% peacetime 2055: GDP gain is carried by the capital term (supply-bound all years); consumption falls (INFO)", "INFO", None, "; ".join(f"{r.policy}: dK={r.dK_open_2055:+.1f} ({r.dK_pct:+.1f}%) dGDP={r.dGDP_2055:+.2f} dC={r.dConsumption_2055:+.2f} cap/labor ln share={r.dlnSupply_capital:.4f}/{r.dlnSupply_labor:.4f}" for r in c.itertuples()))
a = D[D.route == "A_NEGATIVE_M05"]
rec("X03", "A/-0.5% peacetime 2055 (INFO): small differences; mixture of demand-bound and supply-bound years", "INFO", None, "; ".join(f"{r.policy}: dGDP={r.dGDP_2055:+.2f} dC={r.dConsumption_2055:+.2f} supply-bound years {r.supply_bound_years_u}->{r.supply_bound_years_r}" for r in a.itertuples()))
b = D[D.route == "C_BASE_1PCT"]
rec("X04", "C/+1% peacetime (INFO): method difference negligible because uniform delivery already covers wear", "INFO", None, "; ".join(f"{r.policy}: dGDP={r.dGDP_2055:+.4f} cum transfer={r.cum_transfer:.3f}" for r in b.itertuples()))
# accounting closure scope
rows = []
for mode in MODE2:
    for p in PATHS:
        a_ = pd.read_csv(f"{T}/Annual/{p}__{mode}__BACKGROUND.csv"); i_ = pd.read_csv(f"{T}/Investment/{mode}__{p}__BACKGROUND.csv")
        m = a_.year > 2026
        rows.append(dict(mode=mode, route=p, mean_formation=float(i_.formation[m].mean()), mean_annual_investment_real=float(a_.investment_real_trn[m].mean()), mean_consumption=float(a_.consumption_real_trn[m].mean()), mean_desired=float(a_.desired_real_trn[m].mean()),
                         mean_other_demand_residual=float((a_.desired_real_trn - a_.consumption_real_trn - a_.investment_real_trn)[m].mean())))
Z = pd.DataFrame(rows); Z.to_csv(f"{OUT}/Accounting_Closure_Scope_B11.csv", index=False)
rec("X05", "closure scope (INFO): realized capital formation is not the same quantity as Annual investment_real_trn (see values below); desired demand minus consumption minus annual investment leaves a large residual with no ledger breakdown, so full demand-account closure cannot be verified; only the transferred amount (consumption down = investment up) closes", "INFO", None, f"mean formation {Z.mean_formation.mean():.1f}, annual investment {Z.mean_annual_investment_real.mean():.1f}, residual demand {Z.mean_other_demand_residual.mean():.1f}")
save(OUT, "Checks_B11_part8")
