"""Build scope bridge, stock-flow bridge, N3-internal comparison, key-year summary and mode-difference tables.
Usage: python3 -I Build_Bridges.py RESULTS_DIR"""
import csv
import sys
from collections import defaultdict
from pathlib import Path

RES = Path(sys.argv[1])
KEY_YEARS = (2026, 2030, 2031, 2035, 2045, 2055)
f = lambda x: float(x) if x not in ("", "N/A", None) else None
G = {}
for r in csv.DictReader(open(RES / "Fiscal_Inputs_GFS.csv", encoding="utf-8")):
    G[r["mode"], r["condition"], r["path"], r["policy"], r["scope"], int(r["year"])] = r
units = sorted({k[:4] for k in G})


def w(name, rows):
    with open(RES / name, "w", newline="", encoding="utf-8") as fh:
        wr = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
        wr.writeheader()
        for r in rows:
            wr.writerow({k: (f"{v:.9f}" if isinstance(v, float) else v) for k, v in r.items()})


# 1. scope bridge: central + local + social security -> general government, all years
scope = []
for u in units:
    for y in range(2026, 2056):
        s = {sc: G[(*u, sc, y)] for sc in ("CENTRAL", "LOCAL", "SOCIAL_SECURITY", "GENERAL_GOVERNMENT")}
        row = dict(mode=u[0], condition=u[1], path=u[2], policy=u[3], year=y)
        for k in ("pb", "conditional_balance", "conditional_debt", "conditional_assets", "conditional_opening_debt", "conditional_opening_assets",
                  "transfer_in", "transfer_out"):
            parts = [f(s[sc][k]) for sc in ("CENTRAL", "LOCAL", "SOCIAL_SECURITY")]
            gg = f(s["GENERAL_GOVERNMENT"][k])
            row.update({f"{k}_central": parts[0], f"{k}_local": parts[1], f"{k}_ss": parts[2], f"{k}_sum_of_sectors": sum(parts),
                        f"{k}_gg": gg, f"{k}_consolidation_elimination": (sum(parts) - gg) if gg is not None else ""})
        scope.append(row)
w("Fiscal_Scope_Bridge.csv", scope)

# 2. stock-flow bridge on the FIXED accounts (what the conditional account actually does)
sf = []
for u in units:
    for sc in ("CENTRAL", "GENERAL_GOVERNMENT"):
        for y in range(2026, 2056):
            r = G[(*u, sc, y)]
            b, need, iss, unc = f(r["conditional_balance"]), f(r["conditional_accrual_need"]), f(r["conditional_net_issuance"]), f(r["conditional_uncovered_accrual_need"])
            do, dc, ao, ac = f(r["conditional_opening_debt"]), f(r["conditional_debt"]), f(r["conditional_opening_assets"]), f(r["conditional_assets"])
            surplus_undisposed = max(b, 0.0) if sc == "CENTRAL" else None
            sf.append(dict(mode=u[0], condition=u[1], path=u[2], policy=u[3], scope=sc, year=y, pb=f(r["pb"]), conditional_balance=b,
                           opening_debt=do, net_issuance=iss, sfa_debt=f(r["conditional_debt_sfa"]), closing_debt=dc,
                           debt_residual=do + iss + f(r["conditional_debt_sfa"]) - dc, opening_assets=ao, asset_acquisition=f(r["conditional_asset_acquisition"]),
                           asset_disposal=f(r["conditional_asset_disposal"]), sfa_assets=f(r["conditional_asset_sfa"]), closing_assets=ac,
                           asset_residual=ao + f(r["conditional_asset_acquisition"]) - f(r["conditional_asset_disposal"]) + f(r["conditional_asset_sfa"]) - ac,
                           accrual_need=need, uncovered_accrual_need=unc, surplus_not_connected_to_stocks=surplus_undisposed if surplus_undisposed is not None else (max(b, 0.0)),
                           net_debt=f(r["conditional_net_debt"]), net_debt_residual=dc - ac - f(r["conditional_net_debt"]),
                           actual_debt_connected=r["actual_debt"], actual_assets_connected=r["actual_assets"]))
w("Stock_Flow_Bridge.csv", sf)

# 3. N3 internal (partial-redemption) account vs the common GFS conditional account, COMMON_CELL/COMMON_FLAT/NONE
P = {}
for r in csv.DictReader(open(RES / "Fiscal_Inputs_N3_Partial.csv", encoding="utf-8")):
    P[r["mode"], r["condition"], r["path"], int(r["year"])] = r
cmp_rows = []
for (mode, cond, path), in sorted({(k[0], k[1], k[2]) for k in P}.__iter__() if False else [(k[0:3],) for k in P]) if False else []:
    pass
seen = sorted({(k[0], k[1], k[2]) for k in P})
for mode, cond, path in seen:
    cum_red = cum_add = 0.0
    for y in range(2026, 2056):
        p = P[mode, cond, path, y]
        g = G[mode, cond, path, "N3", "GENERAL_GOVERNMENT", y]
        c = G[mode, cond, path, "N3", "CENTRAL", y]
        red, add = f(p["cash_debt_redemption_trn"]), f(p["asset_addition_trn"])
        cum_red += red
        cum_add += add
        cmp_rows.append(dict(mode=mode, condition=cond, path=path, year=y, n3_internal_pb=f(p["PB_trn"]), gfs_gg_pb=f(g["pb"]),
                             pb_gap_internal_minus_gfs=f(p["PB_trn"]) - f(g["pb"]), n3_internal_interest=f(p["interest_trn"]),
                             gfs_central_net_interest=f(c["net_interest"]), n3_internal_sfa=f(p["SFA_trn"]),
                             n3_internal_debt_open=f(p["debt_begin_trn"]), n3_internal_debt_close=f(p["debt_end_trn"]),
                             n3_internal_net_cash_borrowing=f(p["new_cash_borrowing_trn"]), n3_internal_cash_redemption=red,
                             n3_internal_assets_close=f(p["assets_end_trn"]), n3_internal_asset_addition=add,
                             n3_internal_assumed_gross_redemption=f(p["assumed_gross_redemption_trn"]), n3_internal_rollover_share=f(p["rollover_share"]),
                             n3_internal_cum_redemption=cum_red, n3_internal_cum_asset_addition=cum_add,
                             gfs_conditional_debt_gg=f(g["conditional_debt"]), gfs_conditional_debt_central=f(c["conditional_debt"]),
                             gfs_central_conditional_balance=f(c["conditional_balance"]),
                             internal_debt_identity_residual=f(p["debt_begin_trn"]) + f(p["new_cash_borrowing_trn"]) - red + f(p["SFA_trn"]) - f(p["debt_end_trn"])))
w("N3_Internal_vs_Common_Account.csv", cmp_rows)

# 4. key-year summary and C4.2 mode differences (overlay x modes)
A = list(csv.DictReader(open(RES / "Annual_Fiscal_Sensitivity.csv", encoding="utf-8")))
idx = {(r["series"], r["mode"], r["condition"], r["path"], r["policy"], r["scope"], r["variant"], int(r["year"])): r for r in A}
summ = []
for k, r in idx.items():
    if k[7] in KEY_YEARS:
        summ.append({kk: r[kk] for kk in ("series", "mode", "condition", "path", "policy", "scope", "variant", "experimental", "year", "balance", "net_issuance",
                                           "net_redemption", "asset_acquisition", "asset_drawdown", "unallocated_cash", "debt_close", "assets_close", "net_debt",
                                           "debt_pct_nominal_gdp", "net_debt_pct_nominal_gdp", "cum_balance", "cum_net_financing", "cum_net_redemption",
                                           "cum_asset_acquisition", "cum_unallocated_cash", "interest_overlay_delta")})
summ.sort(key=lambda r: (r["series"], r["mode"], r["condition"], r["path"], r["policy"], r["scope"], r["variant"], int(r["year"])))
w("Key_Year_Summary.csv", summ)
mdiff = []
for (series, mode, cond, path, pol, scope, var, y), r in idx.items():
    if series != "MAIN" or mode != "COMMON_CELL" or y not in KEY_YEARS:
        continue
    for ctrl in ("NONE", "COMMON_FLAT"):
        o = idx.get((series, ctrl, cond, path, pol, scope, var, y))
        if not o:
            continue
        g1, g0 = G["COMMON_CELL", cond, path, pol, "GENERAL_GOVERNMENT", y], G[ctrl, cond, path, pol, "GENERAL_GOVERNMENT", y]
        mdiff.append(dict(condition=cond, path=path, policy=pol, scope=scope, variant=var, year=y, control=ctrl,
                          d_gg_pb=f(g1["pb"]) - f(g0["pb"]), d_balance_overlay=float(r["balance"]) - float(o["balance"]),
                          d_cum_balance=float(r["cum_balance"]) - float(o["cum_balance"]),
                          d_debt_close=float(r["debt_close"]) - float(o["debt_close"]), d_assets_close=float(r["assets_close"]) - float(o["assets_close"]),
                          d_net_debt=float(r["net_debt"]) - float(o["net_debt"]),
                          d_cum_net_redemption=float(r["cum_net_redemption"]) - float(o["cum_net_redemption"]),
                          d_cum_asset_acquisition=float(r["cum_asset_acquisition"]) - float(o["cum_asset_acquisition"]),
                          d_cum_unallocated_cash=float(r["cum_unallocated_cash"]) - float(o["cum_unallocated_cash"])))
mdiff.sort(key=lambda r: (r["condition"], r["path"], r["policy"], r["scope"], r["variant"], r["control"], r["year"]))
w("Mode_Difference_C42.csv", mdiff)
print(len(scope), len(sf), len(cmp_rows), len(summ), len(mdiff))
