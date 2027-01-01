"""M24ap: social-insurance financing comparison S0-S5.  All switches default OFF; none is adopted.

SPE_SS_BRIDGE_BOND=TEMP     S3: bridge bond for a TEMPORARY shortfall only.
  temporary   the scheme ran an underlying deficit in fewer than 3 consecutive preceding years (underlying = at base
              rates: without the bridge and without any revision add-on).  3 or more = structural: no new bridge.
  amount      min(year-opening unpaid of the scheme net of this year's reserve draw, cap - outstanding)
  cap         SPE_SS_BOND_CAP_MONTHS (default 3) months of the scheme's previous-year accrued outlays
  redemption  five equal instalments in years v+2..v+6, plus interest at the central borrowing rate on the outstanding
              balance, raised as a premium surcharge of the same scheme (half household, half employer)
  booking     disbursement / redemption go through the existing central -> social-fund transfer; the claim of the
              government and the debt of the fund are kept in the tranche register (memo, both sides)
SPE_SS_RESERVE_FUND=IDENTIFIED   S4: draw of the identified health / care reserves, opening values held fixed
  MED  Kyokai Kenpo reserve above the statutory one month (end FY2024: 5.8662 - 0.8856)
  LTC  care benefit reserve funds (end FY2023: 1.0758) + prefectural fiscal stabilisation funds (end FY2025: 0.1139)
  National Health Insurance funds and health insurance societies are not identified here and are not used.
  Seller SS, buyer FIN, limited by free bank liquidity and capital (after the pension draw); sensitivity
  SPE_SS_RESERVE_FORM=DEPOSIT drops that limit (reserve held as deposits).  Lost investment income is
  charged to the scheme, at most 90% of the income the fixed table attributes to it (the rest is reported, not moved).
SPE_SS_REVISION_SCOPE=STRUCTURAL   S5: the premium / treasury revision applies to structural schemes only; temporary
  shortfalls go to the bridge.  Order: reserve draw, then bridge (temporary) or revision (structural).
"""
import os
from math import fsum

SCHEMES = ("PEN", "MED", "LTC", "OTH")
FUNDS = dict(MED=5.8662 - 0.8856, LTC=1.0758 + 0.1139)
BRIDGE_FIRST = 2028
TERM, GRACE, STRUCTURAL_AFTER = 5, 1, 3
TINY = 1e-6


def _get(name, allowed):
    v = os.getenv(name, "")
    if v and v not in allowed:
        raise ValueError(f"{name} must be one of {allowed} or unset")
    return v


def settings():
    s = dict(bond=_get("SPE_SS_BRIDGE_BOND", ("TEMP",)), fund=_get("SPE_SS_RESERVE_FUND", ("IDENTIFIED",)),
             form=_get("SPE_SS_RESERVE_FORM", ("DEPOSIT",)),
             scope=_get("SPE_SS_REVISION_SCOPE", ("STRUCTURAL",)), months=float(os.getenv("SPE_SS_BOND_CAP_MONTHS", "3")))
    if s["scope"] and not (s["bond"] and os.getenv("SPE_SS_PREMIUM_REVISION")):
        raise ValueError("SPE_SS_REVISION_SCOPE needs the bridge bond and a premium revision")
    if s["form"] and not s["fund"]:
        raise ValueError("SPE_SS_RESERVE_FORM needs SPE_SS_RESERVE_FUND")
    if s["months"] < 0:
        raise ValueError("SPE_SS_BOND_CAP_MONTHS must be non-negative")
    if s["bond"] and not (os.getenv("SPE_SS_LEDGER_BASIS") == "SNA_SS" and os.getenv("SPE_SS_TRANSFER_BASIS") == "OWN"):
        raise ValueError("the bridge needs the M24s ledger composition and transfer switches")
    return s


def bond_on():
    return bool(settings()["bond"])


def enabled():
    s = settings()
    return bool(s["bond"] or s["fund"])


def opening_state():
    return dict(deficit_years=dict.fromkeys(SCHEMES, 0), tranches=[], fund_drawn=dict.fromkeys(FUNDS, 0.0),
                prev_bridge=dict.fromkeys(SCHEMES, 0.0))


def quote(year, previous_ledger, arrears, state, previous_capacity, pen_draw, liq_cost, cap_cost, rate,
          asset_yield, ss_assets, capital_share, previous_revision):
    s = settings()
    unpaid = {k: fsum(x["out"] for x in arrears if x["payer"] == "SS_" + k) for k in SCHEMES}
    out = dict(year=year)
    deficit_years, outlays = {}, {}
    for k in SCHEMES:
        name = "SS_" + k
        paid_out = fsum(a for _, p, q, _, a, _ in previous_ledger if p == name)
        received = fsum(a for _, p, q, _, a, _ in previous_ledger if q == name)
        outlays[k] = paid_out
        underlying = paid_out - received + state["prev_bridge"][k] + previous_revision.get(k, 0.0)
        if year >= BRIDGE_FIRST:
            deficit_years[k] = state["deficit_years"][k] + 1 if underlying > TINY else 0
        else:
            deficit_years[k] = 0
        out.update({"unpaid_open_" + k: unpaid[k], "underlying_deficit_prev_" + k: underlying,
                    "outlays_prev_" + k: paid_out, "deficit_years_" + k: deficit_years[k],
                    "structural_" + k: int(deficit_years[k] >= STRUCTURAL_AFTER)})
    draw = dict.fromkeys(SCHEMES, 0.0)
    forgone = dict.fromkeys(FUNDS, 0.0)
    drawn = dict(state["fund_drawn"])
    if s["fund"]:
        liq = cap = 0.0
        if previous_capacity is not None:
            liq = max(0.0, max(0.0, previous_capacity["liquidity_after"]) / liq_cost - pen_draw)
            cap = max(0.0, max(0.0, previous_capacity["capital_after"]) / cap_cost - pen_draw)
        room = min(liq, cap)
        if s["form"] == "DEPOSIT":   # sensitivity: reserve held as deposits, no asset has to be sold
            room = float("inf")
        for k, pool in FUNDS.items():
            lost = asset_yield * drawn[k]
            forgone[k] = min(lost, max(0.0, 0.9 * float(capital_share[k]) * asset_yield * ss_assets))
            q = max(0.0, min(unpaid[k], pool - drawn[k], room))
            room -= q
            draw[k] = q
            drawn[k] += q
            out.update({"fund_draw_" + k: q, "fund_pool_close_" + k: pool - drawn[k],
                        "fund_income_forgone_" + k: forgone[k], "fund_income_uncharged_" + k: lost - forgone[k]})
    bridge = dict.fromkeys(SCHEMES, 0.0)
    surcharge = dict.fromkeys(SCHEMES, 0.0)
    tranches = list(state["tranches"])
    if s["bond"]:
        for k in SCHEMES:
            mine = [(v, a) for v, key, a in tranches if key == k]
            left = lambda a, v: a * max(0, TERM - max(0, year - 1 - (v + GRACE))) / TERM
            opening = fsum(left(a, v) for v, a in mine)
            principal = fsum(a / TERM for v, a in mine if v + GRACE < year <= v + GRACE + TERM)
            interest = rate * opening
            surcharge[k] = principal + interest
            limit = s["months"] / 12.0 * outlays[k]
            if year >= BRIDGE_FIRST and deficit_years[k] < STRUCTURAL_AFTER:
                need = max(0.0, unpaid[k] - draw[k] - (pen_draw if k == "PEN" else 0.0))
                bridge[k] = min(need, max(0.0, limit - (opening - principal)))
                if bridge[k] > TINY:
                    tranches.append((year, k, bridge[k]))
                else:
                    bridge[k] = 0.0
            out.update({"bridge_issue_" + k: bridge[k], "bridge_open_" + k: opening, "bridge_redemption_" + k: principal,
                        "bridge_interest_" + k: interest, "bridge_close_" + k: opening - principal + bridge[k],
                        "bridge_cap_" + k: limit})
    return dict(row=out, bridge=bridge, surcharge=surcharge, fund_draw={k: draw[k] for k in FUNDS},
                fund_forgone=forgone, structural={k: deficit_years[k] >= STRUCTURAL_AFTER for k in SCHEMES},
                next_state=dict(deficit_years=deficit_years, tranches=tranches, fund_drawn=drawn, prev_bridge=bridge))


def revision_total(total, q):
    """No double filling: the revision is net of this year's reserve draw; S5 restricts it to structural schemes."""
    s = settings()
    out = dict(total)
    if s["scope"]:
        for k in ("MED", "LTC"):   # recursion on the underlying shortfall (the bridge is not a lasting receipt)
            if k in out:
                out[k] = max(0.0, q["row"]["underlying_deficit_prev_" + k])
    for k in list(out):
        out[k] = max(0.0, out[k] - q["fund_draw"].get(k, 0.0))
        if s["scope"] and not q["structural"][k]:
            out[k] = 0.0
    return out
