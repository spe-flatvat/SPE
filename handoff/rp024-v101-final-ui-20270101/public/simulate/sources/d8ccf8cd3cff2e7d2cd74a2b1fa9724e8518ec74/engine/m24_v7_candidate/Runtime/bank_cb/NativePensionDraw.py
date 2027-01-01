"""M24q: draw of the identified public pension reserve into the PEN scheme (SPE_SS_PENSION_DRAW=DOMESTIC_BOND, default OFF).

Only the domestic-bond share of the identified reserve is monetisable here: GPIF end-FY2025 allocation 26.91% applied to the
260.0757 PEN reserve.  Foreign assets, equities and the 121.33 unidentified SS asset stay under limited STOP.
Seller SS, buyer FIN (bank): SS OTHER -q, SS DEP +q, FIN OTHER +q, FIN DEP +q.  Cash goes to PEN only.
q = min(opening PEN arrears, remaining pool, free bank liquidity/capital left after last year's credit allocation).
Investment income on the sold assets (opening cumulative draw x the fiscal SS asset yield) is removed from PEN only.
Legal usability of the draw is a diagnostic assumption (Owner item), not a finding."""
import os
from math import fsum

PENSION_RESERVE = 260.0757
DOMESTIC_BOND_SHARE = 0.2691
POOL = PENSION_RESERVE * DOMESTIC_BOND_SHARE


def enabled():
    v = os.getenv("SPE_SS_PENSION_DRAW", "")
    if v not in ("", "DOMESTIC_BOND"):
        raise ValueError("SPE_SS_PENSION_DRAW must be DOMESTIC_BOND or unset")
    return v == "DOMESTIC_BOND"


def quote(year, cash_state, drawn_before, previous_capacity, liq_cost, cap_cost):
    arrears = fsum(x["out"] for x in cash_state["arrears"] if x["payer"] == "SS_PEN")
    left = max(0., POOL - drawn_before)
    liq_q = cap_q = 0.
    if previous_capacity is not None:
        liq_q = max(0., previous_capacity["liquidity_after"]) / liq_cost
        cap_q = max(0., previous_capacity["capital_after"]) / cap_cost
    q = min(arrears, left, liq_q, cap_q)
    return dict(year=year, pen_arrears_open=arrears, pool_open=left, bank_liquidity_limit=liq_q,
                bank_capital_limit=cap_q, draw=q, pool_close=left - q, drawn_cumulative=drawn_before + q)


def post(ledger, q):
    if q <= 0.:
        return
    for sector, instrument, delta in (("SS", "OTHER", -q), ("SS", "DEP", q), ("FIN", "OTHER", q)):
        ledger.A[sector][instrument] += delta
        ledger._flow[(sector, instrument)] += delta
    ledger.sector_acct[(ledger.year, "SS")]["fin:reserve_drawdown"] += q
