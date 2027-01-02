"""SPE M-26e research module (not part of the formal engine).  Every switch unset = the M-26d stage behaviour.

  SPE_M26E_FINLIQ=ON   the financial sector's unpaid current-year payments are funded, inside the year, by the existing
                       conditional central-bank facility (SPE_CB_FACILITY=COND: secured by the bank's own government
                       bonds at the same haircut, ceiling as a share of deposits, existing rate, repaid the next year).
                       Only the shortage is drawn.  What the collateral or the ceiling does not cover stays unpaid.
    SPE_M26E_FINCAP=<share of bank deposits>   sensitivity: ceiling of this settlement draw (default = facility ceiling)
  SPE_M26E_INYEAR=ON   a business funding shortfall that the year-opening loan application did not foresee is also put to
                       the existing bank screen (same approval rule, same limits; nothing is lent without approval).
  SPE_M26E_ATTRIB=ON   undelivered investment billed to the financial sector is not carried into the business order
                       backlog that the non-financial business funds (M-26d SPE_M26D_BACKLOG).

Government and household payments are not connected to any new funding route.
"""
import os
from math import fsum, isfinite


def _on(name):
    v = os.getenv("SPE_M26E_" + name, "")
    if v not in ("", "ON"):
        raise ValueError(("SPE_M26E_" + name, v))
    return v == "ON"


def finliq():
    return _on("FINLIQ")


def inyear():
    return _on("INYEAR")


def attrib():
    return _on("ATTRIB")


def active():
    return finliq() or inyear() or attrib()


def capacity(book, disposals):
    """Room of the existing secured facility at settlement time (conservative: all maturities leave collateral)."""
    import fin_sector as F
    import NativeCBOps
    if os.getenv("SPE_CB_FACILITY", "") != "COND" or os.getenv("SPE_CB_COLLATERAL", "") != "RETAINED":
        raise ValueError("SPE_M26E_FINLIQ needs the existing conditional facility with retained collateral")
    ceiling = float(os.getenv("SPE_M26E_FINCAP", "") or os.getenv("SPE_CB_CEILING", "") or .10)
    if not (isfinite(ceiling) and 0. <= ceiling <= 1.):
        raise ValueError(("SPE_M26E_FINCAP", ceiling))
    collateral = NativeCBOps.HAIRCUT_RATIO * max(0., F.get(book, "BANK", "BOND", "A") - disposals)
    limit = ceiling * max(0., F.get(book, "BANK", "DEP", "L"))
    return collateral, limit


def _flows(result):
    out = fsum(a for _, p, q, _, a, _ in result["ledger"] if p == "FIN" and q != "FIN")
    inc = fsum(paid for _, p, q, _, _, paid in result["ledger"] if q == "FIN" and p != "FIN")
    short = fsum(line[5] for line in result["unpaid_lines"] if line[1] == "FIN")
    return out, inc, short


def fund(settle, closing, result, open_dep, book, disposals):
    """settle(draw) re-runs the year's clearing with `draw` added to the financial sector's cash."""
    collateral, limit = capacity(book, disposals)
    cap = min(collateral, limit)
    _, _, first = _flows(result)
    draw = 0.
    if first > 1e-9 and cap > 0.:
        draw = min(first, cap)
        closing, result = settle(draw)
        out, inc, short = _flows(result)
        if short <= 1e-9:   # borrow only what is needed once the counterparties have paid back into the sector
            low = max(0., out - open_dep - inc)
            if low < draw - 1e-9:
                c2, r2 = settle(low)
                if _flows(r2)[2] <= 1e-9:
                    draw, closing, result = low, c2, r2
        elif draw < cap:
            draw = min(draw + short, cap)
            closing, result = settle(draw)
    result["m26e_finliq"] = dict(shortfall_unfunded=first, draw=draw, shortfall_after=_flows(result)[2],
                                 collateral_room=collateral, ceiling_room=limit)
    return closing, result
