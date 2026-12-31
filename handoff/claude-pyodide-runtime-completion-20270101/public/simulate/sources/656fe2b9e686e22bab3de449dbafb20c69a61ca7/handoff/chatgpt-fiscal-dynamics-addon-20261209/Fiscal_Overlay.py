"""Surplus-disposition overlay for the SPE common fiscal conditional account (Claude audit, 2026-12-09).

Pure-Python, no dependency on the C4.2 runner. Inputs are the fixed annual fiscal rows (CENTRAL / GENERAL_GOVERNMENT scope).
Nothing here changes GDP, tax revenue or primary expenditure: it is an ACCOUNTING OVERLAY on the fixed primary balance.
The dynamic variants recompute next-year interest / interest income from the overlay's own OPENING stocks
(no same-year circularity); there is NO feedback to the macro model (not a GDP recomputation).

Account (all trn yen, nominal, per year t, opening stocks D=debt, A=financial assets):
  B_t       = fixed conditional balance  +  interest overlay (dynamic only):  -(r'*D_open - r*Dfix_open) + (y'*A_open - y*Afix_open)
  B<0 (deficit, need=-B):  draw=min(need, A_open-A0) if ASSETS_FIRST; issue=min(need-draw, cap); uncovered=rest
  B>0 (surplus):           redeem=min(s*B, D_open); asset_add=B-redeem (excess_to_assets) or left unallocated (strict)
  D_close = D_open + issue - redeem ;  A_close = A_open + asset_add - draw
  unallocated_cash = B + issue - redeem + draw - asset_add   (>0 undisposed surplus, <0 uncovered need)
Principal only: net redemption / net issue. Gross issuance/refunding is NOT modelled (no maturity ladder in the inputs).
"""
import csv
from pathlib import Path

VARIANTS = {
    # name: (split_to_redemption s or None, excess_to_assets, dynamic_interest, rate_shift, deficit_order, scopes)
    "A_DEFICIT_ONLY":       dict(s=None, excess=True, dyn=True,  shift=0.0, order="BORROW_FIRST", scopes=("CENTRAL", "GG")),
    "B_REDEEM_ALL":         dict(s=1.0,  excess=True, dyn=True,  shift=0.0, order="ASSETS_FIRST", scopes=("CENTRAL", "GG")),
    "B_STRICT_NO_EXCESS":   dict(s=1.0,  excess=False, dyn=True, shift=0.0, order="ASSETS_FIRST", scopes=("CENTRAL",)),
    "C_ASSETS_ALL":         dict(s=0.0,  excess=True, dyn=True,  shift=0.0, order="ASSETS_FIRST", scopes=("CENTRAL", "GG")),
    "D_SPLIT_25":           dict(s=0.25, excess=True, dyn=True,  shift=0.0, order="ASSETS_FIRST", scopes=("CENTRAL",)),
    "D_SPLIT_50":           dict(s=0.50, excess=True, dyn=True,  shift=0.0, order="ASSETS_FIRST", scopes=("CENTRAL", "GG")),
    "D_SPLIT_75":           dict(s=0.75, excess=True, dyn=True,  shift=0.0, order="ASSETS_FIRST", scopes=("CENTRAL",)),
    "B_REDEEM_ALL_BORROW_FIRST": dict(s=1.0, excess=True, dyn=True, shift=0.0, order="BORROW_FIRST", scopes=("CENTRAL",)),
    "A_FIXED_INTEREST":     dict(s=None, excess=True, dyn=False, shift=0.0, order="BORROW_FIRST", scopes=("CENTRAL",)),
    "B_FIXED_INTEREST":     dict(s=1.0,  excess=True, dyn=False, shift=0.0, order="ASSETS_FIRST", scopes=("CENTRAL",)),
    "C_FIXED_INTEREST":     dict(s=0.0,  excess=True, dyn=False, shift=0.0, order="ASSETS_FIRST", scopes=("CENTRAL",)),
    "A_RATE_P1":            dict(s=None, excess=True, dyn=True,  shift=0.01, order="BORROW_FIRST", scopes=("CENTRAL",)),
    "B_RATE_P1":            dict(s=1.0,  excess=True, dyn=True,  shift=0.01, order="ASSETS_FIRST", scopes=("CENTRAL",)),
    "C_RATE_P1":            dict(s=0.0,  excess=True, dyn=True,  shift=0.01, order="ASSETS_FIRST", scopes=("CENTRAL",)),
    "A_RATE_P2":            dict(s=None, excess=True, dyn=True,  shift=0.02, order="BORROW_FIRST", scopes=("CENTRAL",)),
    "B_RATE_P2":            dict(s=1.0,  excess=True, dyn=True,  shift=0.02, order="ASSETS_FIRST", scopes=("CENTRAL",)),
    "C_RATE_P2":            dict(s=0.0,  excess=True, dyn=True,  shift=0.02, order="ASSETS_FIRST", scopes=("CENTRAL",)),
}
EXPERIMENTAL = {"D_SPLIT_25", "D_SPLIT_50", "D_SPLIT_75", "A_RATE_P1", "B_RATE_P1", "C_RATE_P1", "A_RATE_P2", "B_RATE_P2", "C_RATE_P2",
                "B_REDEEM_ALL_BORROW_FIRST", "B_STRICT_NO_EXCESS"}


def simulate(years, bfix, dfix_open, afix_open, dfix_close, d0, a0, r, y, cap, variant, a_floor=None):
    """years: list of ints; bfix etc. lists aligned with years. Returns list of per-year dicts."""
    v = VARIANTS[variant] if isinstance(variant, str) else variant
    a_floor = a0 if a_floor is None else a_floor
    D, A, out = d0, a0, []
    for i, yr in enumerate(years):
        rr, yy = r + v["shift"], y + v["shift"] * 0.0   # the experimental shift applies to the borrowing rate only
        if v["dyn"]:
            ip_delta = rr * D - r * dfix_open[i]
            ir_delta = yy * A - y * afix_open[i]
            B = bfix[i] - ip_delta + ir_delta
        else:
            ip_delta = ir_delta = 0.0
            B = bfix[i]
        issue = redeem = add = draw = 0.0
        if B < 0:
            need = -B
            if v["s"] is None:                      # baseline: borrow only, no asset draw
                issue = min(need, cap)
            elif v["order"] == "ASSETS_FIRST":
                draw = min(need, max(A - a_floor, 0.0))
                issue = min(need - draw, cap)
            else:
                issue = min(need, cap)
                draw = min(need - issue, max(A - a_floor, 0.0))
        elif B > 0 and v["s"] is not None:
            redeem = min(v["s"] * B, D)
            if v["excess"]:
                add = B - redeem
        Dc, Ac = D + issue - redeem, A + add - draw
        un = B + issue - redeem + draw - add
        out.append(dict(year=yr, balance=B, interest_overlay_delta=-ip_delta + ir_delta, debt_open=D, assets_open=A,
                        net_issuance=issue, net_redemption=redeem, asset_acquisition=add, asset_drawdown=draw,
                        unallocated_cash=un, debt_close=Dc, assets_close=Ac, net_debt=Dc - Ac,
                        net_financing=issue - redeem, debt_fixed_close=dfix_close[i]))
        D, A = Dc, Ac
    return out


def fnum(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def load_unit_rows(rows):
    """rows: dict scope -> list of csv rows sorted by year. Returns arrays per scope."""
    res = {}
    for scope, rs in rows.items():
        rs = sorted(rs, key=lambda r: int(r["year"]))
        res[scope] = dict(
            years=[int(r["year"]) for r in rs],
            b=[fnum(r["conditional_balance"]) for r in rs],
            dopen=[fnum(r["conditional_opening_debt"]) for r in rs],
            aopen=[fnum(r["conditional_opening_assets"]) for r in rs],
            dclose=[fnum(r["conditional_debt"]) for r in rs],
            iss=[fnum(r["conditional_net_issuance"]) for r in rs],
            cap=fnum(rs[0]["conditional_new_issuance_cap"]),
            r=(fnum(rs[0]["conditional_interest_paid"]) / fnum(rs[0]["conditional_opening_debt"])) if scope == "CENTRAL" else None,
            y=(fnum(rs[0]["conditional_interest_received"]) / fnum(rs[0]["conditional_opening_assets"])) if scope == "CENTRAL" else None,
            gdp=[fnum(r["nominal_gdp"]) for r in rs],
            pb=[fnum(r["pb"]) for r in rs])
    return res
