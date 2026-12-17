"""Part 4: economic diagnostics reproduced from the annual ledgers (Report tables, frame switches, N3 above peacetime, A vs C,
C/+1% null difference) and written as result tables. Usage: Check_B11_part4.py T OUT"""
import sys, os, re, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from Common import *
T, OUT = sys.argv[1], sys.argv[2]
YEARS = list(range(2026, 2056))
ROUTE = {"A/−0.5%": "A_NEGATIVE_M05", "C/−0.5%": "C_NEGATIVE_M05", "C/+1%": "C_BASE_1PCT"}
def an(mode, route, risk): return pd.read_csv(f"{T}/Annual/{route}__{mode}__{risk}.csv")
def inv(mode, route, risk): return pd.read_csv(f"{T}/Investment/{mode}__{route}__{risk}.csv")
rep = open(f"{T}/Report.md", encoding="utf-8").read()
def nums(x): return [float(v.replace("−", "-")) for v in re.findall(r"[+\-−]?\d+\.?\d*", x)]
# --- T1: peacetime table
rows = []
for line in rep.splitlines():
    m = re.match(r"\| (A/−0.5%|C/−0.5%|C/\+1%) \| (SQ|F|N3) \|(.*)\|$", line)
    if m: rows.append((m.group(1), m.group(2), m.group(3)))
bad = []; outrows = []; mx = 0
for lab, pol, rest in rows:
    cells = [c.strip() for c in rest.split("|")]
    route = ROUTE[lab]
    u = an("B113_uniform", route, "BACKGROUND"); r = an("B113_reallocation", route, "BACKGROUND")
    iu = inv("B113_uniform", route, "BACKGROUND"); ir = inv("B113_reallocation", route, "BACKGROUND")
    f = lambda d: d[d.policy == pol].set_index("year")
    gdp = f(r).real_gdp_trn[2055] - f(u).real_gdp_trn[2055]
    cons = f(r).consumption_real_trn[2055] - f(u).consumption_real_trn[2055]
    def ratio(i):
        x = i[(i.policy == pol) & (i.year >= 2027)]; return float((x.formation / x.depreciation).mean())
    sup = lambda d: int((f(d).binding == "SUPPLY").sum())
    mine = dict(route=lab, policy=pol, dGDP2055=gdp, dCons2055=cons, ratio_uniform=ratio(iu), ratio_realloc=ratio(ir), supply_years_uniform=sup(u), supply_years_realloc=sup(r))
    outrows.append(mine)
    # delivered cells: [gdp, cons, "a → b", "x → y"]
    g = nums(cells[0])[0]; c = nums(cells[1])[0]; rr = nums(cells[2]); ss = nums(cells[3])
    for nm, d, v, tol in (("gdp", gdp, g, 0.006), ("cons", cons, c, 0.006), ("ratio_u", mine["ratio_uniform"], rr[0], 0.0006), ("ratio_r", mine["ratio_realloc"], rr[1], 0.0006), ("sup_u", mine["supply_years_uniform"], ss[0], 0), ("sup_r", mine["supply_years_realloc"], ss[1], 0)):
        mx = max(mx, abs(d - v))
        if abs(d - v) > tol: bad.append((lab, pol, nm, round(d, 4), v))
pd.DataFrame(outrows).to_csv(f"{OUT}/Peacetime_Method_Difference_B11.csv", index=False)
rec("T01", "Report peacetime table (9 rows x 6 columns) reproduced from annual CSVs", "PASS" if not bad and len(rows) == 9 else "FAIL", mx, f"rows={len(rows)} bad={bad[:3]}")
# --- T2: crisis table (N3 above own peacetime, loss only, F backlog, F central uncovered)
S = pd.read_csv(f"{T}/Series_Summary.csv"); S["route"] = S.condition + "_" + S.path
cr = {"台湾": "TAIWAN", "南海": "NANKAI", "複合": "COMPOUND"}
bad = []; n = 0; outc = []
for line in rep.splitlines():
    m = re.match(r"\| (A/−0.5%|C/−0.5%|C/\+1%)・(台湾|南海|複合) \|(.*)\|$", line)
    if not m: continue
    lab, rk = m.group(1), cr[m.group(2)]; route = ROUTE[lab]
    cells = [c.strip() for c in m.group(3).split("|")]
    vals = [nums(c) for c in cells]
    def pick(mode, pol, col):
        return float(S[(S["mode"] == mode) & (S.route == route) & (S.risk_case == rk) & (S.policy == pol)][col].iloc[0])
    def f2055(mode, col, pol="F"): 
        d = an(mode, route, rk); return float(d[(d.policy == pol) & (d.year == 2055)][col].iloc[0])
    mine = [[pick("B113_uniform", "N3", "own_above"), pick("B113_reallocation", "N3", "own_above")],
            [pick("B113_uniform", "N3", "loss_only"), pick("B113_reallocation", "N3", "loss_only")],
            [f2055("B113_uniform", "backlog_real_trn"), f2055("B113_reallocation", "backlog_real_trn")],
            [f2055("B113_uniform", "central_uncovered_need"), f2055("B113_reallocation", "central_uncovered_need")]]
    outc.append(dict(route=lab, risk=rk, n3_above=mine[0], n3_loss=mine[1], F_backlog2055=mine[2], F_uncovered2055=mine[3]))
    for k in range(4):
        for j in range(2):
            n += 1
            if abs(mine[k][j] - vals[k][j]) > (0.006 if k else 0): bad.append((lab, rk, k, j, mine[k][j], vals[k][j]))
pd.DataFrame(outc).to_csv(f"{OUT}/Crisis_Method_Difference_B11.csv", index=False)
rec("T02", "Report crisis table (9 rows x 8 values): N3 years above peacetime, N3 loss-only, F backlog 2055, F central uncovered 2055", "PASS" if not bad and n == 72 else "FAIL", None, f"cells={n} bad={bad[:3]}")
# --- T3: frame switch years
bad = []; tr = []
for _, s in S[(S["mode"].isin(["B113_uniform", "B113_reallocation"])) & (S.policy == "F") & (S.risk_case != "BACKGROUND")].iterrows():
    rcs = pd.read_csv(f"{T}/Recovery/{s['mode']}__{s.route}__{s.risk_case}.csv"); rf = rcs[rcs.policy == "F"].set_index("year")
    op = (rf.backlog_open_real_trn > 1e-9).astype(int); sw = [int(y) for y in YEARS[1:] if op[y] != op[y - 1]]
    d = s.frame_switch_years; dl = [] if pd.isna(d) else [int(v) for v in str(d).split(";")]
    if sw != dl: bad.append((s["mode"], s.route, s.risk_case, sw, dl))
    # trace around switches
    Fi = pd.read_csv(f"{T}/Fiscal/{s['mode']}__{s.route}__{s.risk_case}.csv"); c = Fi[(Fi.policy == "F") & (Fi.scope == "CENTRAL")].set_index("year")
    for y in sw:
        for yy in range(y - 1, min(y + 2, 2055) + 1):
            tr.append(dict(mode=s["mode"], route=s.route, risk=s.risk_case, switch_year=y, year=yy, backlog_open=rf.backlog_open_real_trn[yy], backlog_close=rf.backlog_real_trn[yy], frame_cap_nominal=c.frame_cap_nominal[yy], ordinary_issuance=c.ordinary_issuance[yy], uncovered=c.uncovered_need[yy], interest=c.interest_paid[yy], tax=c.tax[yy], primary_expenditure=c.primary_expenditure[yy], pb=c.pb[yy], debt_close=c.debt_close[yy]))
pd.DataFrame(tr).to_csv(f"{OUT}/Frame_Switch_Traces_B11.csv", index=False)
rec("T03", "frame_switch_years = years where 'backlog open > 0' flips (recovery-frame on/off), all F crisis series, both methods", "PASS" if not bad else "FAIL", None, f"bad={bad[:3]}")
# --- T4: N3 crisis above own peacetime: attributes
rows = []
for mode in ("B113_uniform", "B113_reallocation"):
    for lab, route in ROUTE.items():
        for rk in ("TAIWAN", "NANKAI", "COMPOUND"):
            c = an(mode, route, rk); b = an(mode, route, "BACKGROUND"); ic = inv(mode, route, rk); ib = inv(mode, route, "BACKGROUND")
            for pol in ("SQ", "F", "N3"):
                x = c[c.policy == pol].set_index("year"); y = b[b.policy == pol].set_index("year")
                xc = ic[ic.policy == pol].set_index("year"); yb = ib[ib.policy == pol].set_index("year")
                above = (x.real_gdp_trn - y.real_gdp_trn) > 1e-12; a = above[above.index > 2026]
                rows.append(dict(mode=mode, route=lab, risk=rk, policy=pol, years_above=int(a.sum()), above_and_demand_bound=int((a & (x.binding == "DEMAND")).sum()),
                    peace_demand_bound_years=int((y.binding == "DEMAND").sum()), crisis_demand_bound_years=int((x.binding == "DEMAND").sum()),
                    K2055_crisis=xc.capital_close[2055], K2055_peace=yb.capital_close[2055], mean_util_crisis=(x.real_gdp_trn / x.supply_potential_real_trn).iloc[1:].mean(), mean_util_peace=(y.real_gdp_trn / y.supply_potential_real_trn).iloc[1:].mean(),
                    cum_repair_work=float(c[c.policy == pol].work_units.fillna(0).sum()), cum_transfer=float(x.allocation_transfer.fillna(0).sum())))
D4 = pd.DataFrame(rows); D4.to_csv(f"{OUT}/N3_Above_Peacetime_Attributes_B11.csv", index=False)
n3 = D4[D4.policy == "N3"].groupby("mode").years_above.sum().to_dict(); n3d = D4[D4.policy == "N3"].groupby("mode").above_and_demand_bound.sum().to_dict()
rec("T04", "N3 crisis-above-own-peacetime years and share in demand-bound years (INFO; attribution not identified)", "INFO", None, f"years {n3}; of which demand-bound {n3d}")
allp = D4.groupby(["mode", "policy"]).years_above.sum().unstack().to_dict()
rec("T05", "all-policy years above own peacetime by method", "INFO", None, str(allp))
# --- T6: C/+1% null difference and A vs C explanation: transfer activity by route
rows = []
for mode in ("B113_reallocation",):
    for lab, route in ROUTE.items():
        for rk in ("BACKGROUND", "TAIWAN", "NANKAI", "COMPOUND"):
            ir = inv(mode, route, rk); a = an(mode, route, rk)
            for pol in ("SQ", "F", "N3"):
                x = ir[ir.policy == pol]; y = a[a.policy == pol]
                rows.append(dict(route=lab, risk=rk, policy=pol, transfer_years=int((x.allocation_transfer.fillna(0) > 1e-9).sum()), total_transfer=float(x.allocation_transfer.fillna(0).sum()),
                    donor_years=int((x.allocation_donor.fillna(0) > 1e-9).sum()), mean_delivery_ratio=float(x.delivery_ratio.iloc[1:].mean()),
                    wear_shortfall_years=int(((DELTA := 0.07790225103535901) * x.capital_open - x.available_orders * x.delivery_ratio > 1e-9).sum()),
                    mean_uniform_over_wear=float((x.formation - x.allocation_transfer.fillna(0)).iloc[1:].mean() / (DELTA * x.capital_open.iloc[1:]).mean())))
D6 = pd.DataFrame(rows); D6.to_csv(f"{OUT}/Transfer_Activity_B11.csv", index=False)
g = D6.groupby("route").total_transfer.sum().to_dict()
rec("T06", "reallocation activity by route (INFO): total transfer, C/+1% has near-zero uniform wear shortfall", "INFO", None, str({k: round(v, 3) for k, v in g.items()}))
save(OUT, "Checks_B11_part4")
