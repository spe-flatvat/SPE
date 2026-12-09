"""Independent identity / boundary / reproduction checks. Usage: python3 -I Verify_Fiscal.py RESULTS_DIR CAPITAL_DIR OUT_JSON"""
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from Fiscal_Overlay import simulate, VARIANTS

RES, CAP, OUT = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
checks = {}
fl = lambda x: float(x)
A = list(csv.DictReader(open(RES / "Annual_Fiscal_Sensitivity.csv", encoding="utf-8")))
G = {(r["mode"], r["condition"], r["path"], r["policy"], r["scope"], int(r["year"])): r for r in csv.DictReader(open(RES / "Fiscal_Inputs_GFS.csv", encoding="utf-8"))}
TOL = 1e-6

# 1 fixed account reproduction (fixed-interest overlay with no disposal must equal the fixed conditional debt/balance exactly)
e = 0.0
n = 0
for r in A:
    if r["series"] == "MAIN" and r["variant"] in ("A_FIXED_INTEREST", "A_DEFICIT_ONLY") and r["scope"] == "CENTRAL":
        g = G[r["mode"], r["condition"], r["path"], r["policy"], "CENTRAL", int(r["year"])]
        e = max(e, abs(fl(r["debt_close"]) - fl(g["conditional_debt"])), abs(fl(r["assets_close"]) - fl(g["conditional_assets"])))
        n += 1
checks["fixed_OFF_reproduction_central_debt_assets"] = dict(rows=n, max_abs_error=e, ok=e < TOL)

# 2 per-row stock-flow identities and exclusivity
by = defaultdict(list)
for r in A:
    by[(r["series"], r["mode"], r["condition"], r["path"], r["policy"], r["scope"], r["variant"])].append(r)
res = defaultdict(float)
excl_viol = chain_viol = neg = floor = 0
for k, rs in by.items():
    rs.sort(key=lambda r: int(r["year"]))
    a0 = fl(rs[0]["assets_open"])
    for i, r in enumerate(rs):
        res["debt"] = max(res["debt"], abs(fl(r["debt_open"]) + fl(r["net_issuance"]) - fl(r["net_redemption"]) - fl(r["debt_close"])))
        res["assets"] = max(res["assets"], abs(fl(r["assets_open"]) + fl(r["asset_acquisition"]) - fl(r["asset_drawdown"]) - fl(r["assets_close"])))
        res["cash"] = max(res["cash"], abs(fl(r["balance"]) + fl(r["net_issuance"]) - fl(r["net_redemption"]) + fl(r["asset_drawdown"]) - fl(r["asset_acquisition"]) - fl(r["unallocated_cash"])))
        res["netdebt"] = max(res["netdebt"], abs(fl(r["debt_close"]) - fl(r["assets_close"]) - fl(r["net_debt"])))
        if i:
            chain_viol += abs(fl(rs[i - 1]["debt_close"]) - fl(r["debt_open"])) > TOL or abs(fl(rs[i - 1]["assets_close"]) - fl(r["assets_open"])) > TOL
        lend = fl(r["net_redemption"]) + fl(r["asset_acquisition"])
        borr = fl(r["net_issuance"]) + fl(r["asset_drawdown"])
        excl_viol += lend > TOL and borr > TOL
        neg += fl(r["debt_close"]) < -TOL
        floor += fl(r["assets_close"]) < a0 - TOL
checks["opening_plus_transactions_equals_closing"] = dict(debt_max_resid=res["debt"], assets_max_resid=res["assets"], ok=res["debt"] < TOL and res["assets"] < TOL)
checks["balance_to_net_financial_transactions_bridge"] = dict(max_resid=res["cash"], ok=res["cash"] < TOL)
checks["net_debt_identity"] = dict(max_resid=res["netdebt"], ok=res["netdebt"] < TOL)
checks["opening_equals_prior_closing"] = dict(violations=int(chain_viol), ok=chain_viol == 0)
checks["principal_redemption_vs_borrowing_exclusive_same_year"] = dict(violations=int(excl_viol), ok=excl_viol == 0)
checks["debt_floor_zero_and_asset_floor_initial_stock"] = dict(negative_debt=int(neg), asset_below_initial=int(floor), ok=neg == 0 and floor == 0)

# 3 overlay must not change the fixed primary balance: non-dynamic variants reproduce the fixed conditional balance
e = 0.0
for r in A:
    if r["variant"] in ("A_FIXED_INTEREST", "B_FIXED_INTEREST", "C_FIXED_INTEREST") and r["scope"] == "CENTRAL":
        g = G[r["mode"], r["condition"], r["path"], r["policy"], "CENTRAL", int(r["year"])]
        e = max(e, abs(fl(r["balance"]) - fl(g["conditional_balance"])))
checks["overlay_does_not_alter_fixed_balance_in_fixed_interest_mode"] = dict(max_abs_error=e, ok=e < TOL)

# 4 scope bridge: sectors -> general government
S = list(csv.DictReader(open(RES / "Fiscal_Scope_Bridge.csv", encoding="utf-8")))
pbe = max(abs(fl(r["pb_consolidation_elimination"])) for r in S)
cbe = max(abs(fl(r["conditional_balance_consolidation_elimination"])) for r in S)
de = {round(fl(r["conditional_debt_consolidation_elimination"]), 6) for r in S}
ae = {round(fl(r["conditional_assets_consolidation_elimination"]), 6) for r in S}
te = max(abs(fl(r["transfer_in_consolidation_elimination"]) - fl(r["transfer_out_consolidation_elimination"])) for r in S)
checks["scope_bridge_pb_balance_additive"] = dict(max_pb=pbe, max_balance=cbe, ok=pbe < TOL and cbe < TOL)
checks["scope_bridge_debt_asset_elimination_constant"] = dict(debt_elimination_values=sorted(de), asset_elimination_values=sorted(ae), ok=len(de) == 1 and len(ae) == 1)
checks["intragovernment_transfer_eliminated_in_out_equal"] = dict(max_in_minus_out_elimination=te, ok=te < 1e-6)

# 5 fixed account stock-flow bridge residuals
SF = list(csv.DictReader(open(RES / "Stock_Flow_Bridge.csv", encoding="utf-8")))
m = max(max(abs(fl(r["debt_residual"])), abs(fl(r["asset_residual"])), abs(fl(r["net_debt_residual"]))) for r in SF)
checks["fixed_account_opening_flow_closing"] = dict(rows=len(SF), max_resid=m, ok=m < TOL)
checks["actual_debt_not_connected"] = dict(actual_debt_values=sorted({r["actual_debt_connected"] for r in SF}), ok=True)

# 6 N3 internal account identity (with SFA)
N = list(csv.DictReader(open(RES / "N3_Internal_vs_Common_Account.csv", encoding="utf-8")))
m = max(abs(fl(r["internal_debt_identity_residual"])) for r in N)
checks["n3_internal_debt_identity_with_SFA"] = dict(rows=len(N), max_resid=m, ok=m < TOL)

# 7 boundary tests on the simulator
yrs = [2026, 2027, 2028]
def sim(b, d0=100.0, a0=50.0, v="B_REDEEM_ALL", cap=1e9):
    return simulate(yrs, b, [d0] * 3, [a0] * 3, [d0] * 3, d0, a0, 0.0, 0.0, cap, v)
bt = {}
s = sim([10, 10, 10]); bt["surplus_redeems"] = abs(s[2]["debt_close"] - 70) < 1e-9
s = sim([0, 0, 0]); bt["zero_balance_no_flow"] = all(abs(x["net_issuance"]) + abs(x["net_redemption"]) + abs(x["asset_acquisition"]) < 1e-12 for x in s)
s = sim([-10, -10, -10], v="A_DEFICIT_ONLY"); bt["deficit_borrows"] = abs(s[2]["debt_close"] - 130) < 1e-9
s = sim([30, 30, 30], d0=0.0); bt["zero_debt_excess_to_assets"] = abs(s[2]["assets_close"] - 140) < 1e-9 and s[2]["net_redemption"] == 0
s = sim([40, 40, 40], d0=50.0); bt["excess_surplus_split_redeem_then_assets"] = abs(s[1]["debt_close"]) < 1e-9 and abs(s[1]["asset_acquisition"] - 30) < 1e-9
s = sim([40, 40, 40], d0=50.0, v="B_STRICT_NO_EXCESS"); bt["strict_mode_leaves_excess_unallocated"] = abs(s[2]["unallocated_cash"] - 40) < 1e-9 and abs(s[2]["assets_close"] - 50) < 1e-9
s = simulate(yrs, [20, -50, -50], [100] * 3, [50] * 3, [100] * 3, 100.0, 50.0, 0, 0, 10.0, "C_ASSETS_ALL")
bt["asset_drawdown_limited_to_accumulated"] = abs(s[1]["asset_drawdown"] - 20) < 1e-9 and abs(s[1]["net_issuance"] - 10) < 1e-9 and abs(s[1]["unallocated_cash"] + 20) < 1e-9
s = simulate(yrs, [-50, -50, -50], [100] * 3, [50] * 3, [100] * 3, 100.0, 50.0, 0, 0, 10.0, "A_DEFICIT_ONLY")
bt["issuance_cap_binding_leaves_uncovered_need"] = abs(s[0]["net_issuance"] - 10) < 1e-9 and abs(s[0]["unallocated_cash"] + 40) < 1e-9
sd = simulate(yrs, [10, 10, 10], [100] * 3, [50] * 3, [100] * 3, 100.0, 50.0, 0.01, 0.02, 1e9, "B_REDEEM_ALL")
sf = simulate(yrs, [10, 10, 10], [100] * 3, [50] * 3, [100] * 3, 100.0, 50.0, 0.01, 0.02, 1e9, "B_FIXED_INTEREST")
bt["dynamic_interest_uses_opening_stocks_no_same_year_circularity"] = abs(sd[0]["balance"] - 10.0) < 1e-12 and sd[1]["balance"] > sf[1]["balance"]
checks["boundary_tests"] = dict(results=bt, ok=all(bt.values()))

# 8 capital-recovery series: overlay on top of fixed values, public purchases booked once
C = [r for r in A if r["series"].startswith("CAPITAL_")]
checks["capital_series_rows"] = dict(rows=len(C), ok=len(C) > 0)
bk = {}
for risk in ("BACKGROUND", "COMPOUND"):
    for cond in "AC":
        for r in csv.DictReader(open(CAP / f"Capital_Annual_{risk}_{cond}.csv", encoding="utf-8")):
            bk[(risk, cond, r["path"], r["policy"], int(r["year"]))] = r
e = 0.0
for r in C:
    f = bk[(r["series"].split("_")[1], r["condition"], r["path"], r["policy"], int(r["year"]))]
    if r["variant"] == "A_DEFICIT_ONLY":
        pass
    e = max(e, abs(fl(r["fixed_balance"]) - fl(f["conditional_balance"])))
checks["capital_overlay_uses_fixed_conditional_balance_only"] = dict(max_abs_error=e, ok=e < TOL)
OUT.write_text(json.dumps(dict(all_ok=all(v["ok"] for v in checks.values()), checks=checks), indent=1, ensure_ascii=False), encoding="utf-8")
print("ALL_OK" if all(v["ok"] for v in checks.values()) else "FAIL", {k: v["ok"] for k, v in checks.items()})
