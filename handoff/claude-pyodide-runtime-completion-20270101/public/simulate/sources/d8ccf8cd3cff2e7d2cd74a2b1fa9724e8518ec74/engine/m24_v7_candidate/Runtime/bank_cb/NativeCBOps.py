"""Two separate central-bank candidates for the bank reserve proxy (diagnostic, default OFF, not adopted).

SPE_CB_FACILITY=ON  secured one-year loan against the bank's own government bonds, repaid the next year and drawn again if needed.
SPE_CB_PURCHASE=ON  secondary-market purchase of government bonds from the bank; never a primary subscription.
Both are sized by the shortage against this year's actual eligible demand: without demand or shortage nothing is supplied."""
import os

import fin_sector as F
from NativeSector import BOJ_PAIR

RATE = float(os.getenv("SPE_CB_RATE", "") or .015)   # default: complementary deposit facility rate from 2026-12-21, held constant
if not 0. <= RATE <= .2:                             # SPE_CB_RATE=.0175: basic loan rate (complementary lending facility) from 2026-12-21
    raise ValueError("SPE_CB_RATE must be in [0,.2]")
HAIRCUT_RATIO = .93     # lowest value ratio for government bonds (over 30 years); the model has no maturities (assumption)
PURCHASE_CAP = 24.0     # 12 x about 2 trillion yen a month, the announced pace from April 2027, held constant (assumption)


def modes():
    facility, purchase = os.getenv("SPE_CB_FACILITY", ""), os.getenv("SPE_CB_PURCHASE", "")
    if facility not in ("", "ON", "COND") or purchase not in ("", "ON") or (facility and purchase):
        raise ValueError("choose at most one central-bank candidate")
    return bool(facility), bool(purchase)


def plan(x, choice, p, base, probe, book, disposals=0.):
    facility, purchase = modes()
    cost = p["liq_min"] + p["leak"]
    demand = (min(x["demand_hh"], probe["cap_borrower_hh"]) + min(x["demand_nfc"], probe["cap_borrower_nfc"])
              + choice["government_voluntary"])
    # the same budget the portfolio sees: screen headroom plus purchases already inside deposits
    available = probe["signed_liquidity_at_screen"] + cost * (choice["government_purchase"] + choice["external_actual"])
    repay = base.get("cb_loan", 0.)
    interest = RATE * repay
    need = max(0., cost * demand - (available - repay - interest))
    conditional = os.getenv("SPE_CB_FACILITY", "") == "COND"   # post-M24 A-1 (default OFF)
    extra, limit, solvent = {}, None, True
    if conditional:
        ceiling = float(os.getenv("SPE_CB_CEILING", "") or .10)
        scope = os.getenv("SPE_CB_DEMAND", "")
        if scope not in ("", "PRIVATE") or not 0. <= ceiling <= 1.:
            raise ValueError("SPE_CB_DEMAND must be PRIVATE or unset, SPE_CB_CEILING in [0,1]")
        private = max(0., cost * (demand - choice["government_voluntary"]) - (available - repay - interest))
        if scope:
            need = private
        solvent = base["equity"] > 0. and probe["signed_capital_at_screen"] >= -1e-9
        limit = ceiling * max(0., base["deposits"])
        extra = dict(cb_solvent=int(solvent), cb_ceiling_rate=ceiling, cb_ceiling=limit,
                     cb_need_private=private, cb_need_for_government=max(0., need - private))
    holdings = max(0., F.get(book, "BANK", "BOND", "A"))
    retained = os.getenv("SPE_CB_COLLATERAL") == "RETAINED"
    eligible = max(0., holdings - disposals)
    collateral = HAIRCUT_RATIO * eligible
    draw = min(need, collateral) if facility else 0.
    if conditional:
        draw = min(draw, limit) if solvent else 0.
    bought = min(need, holdings, PURCHASE_CAP) if purchase else 0.
    operations = []
    if facility:
        operations = [("central_bank_loan_repayment", -repay), ("central_bank_loan_interest", -interest),
                      ("central_bank_loan_draw", draw)]
    if purchase:
        operations = [("central_bank_bond_purchase", bought)]
    supplied = draw if facility else bought
    reason = ("NO_SHORTAGE" if need <= 0 else "FULL" if supplied >= need - 1e-9 else
              "COLLATERAL_LIMIT" if facility else "ANNUAL_CAP" if bought >= PURCHASE_CAP - 1e-9 else "HOLDINGS_LIMIT")
    if conditional:
        reason = ("NO_SHORTAGE" if need <= 0 else "NOT_SOLVENT" if not solvent else "FULL" if draw >= need - 1e-9 else
                  "CEILING" if limit <= collateral else "COLLATERAL_LIMIT")
        extra["cb_collateral_cover"] = collateral - draw
    if retained:
        if not conditional or purchase:
            raise ValueError("Retained collateral requires the conditional facility")
        pledged = draw / HAIRCUT_RATIO
        extra.update(cb_bond_disposals_excluded=disposals, cb_collateral_eligible_face=eligible,
                     cb_collateral_pledged_face=pledged, cb_collateral_unpledged_face=eligible-pledged)
    return operations, dict(**extra, cb_kind="FACILITY" if facility else "PURCHASE", cb_need=need, cb_eligible_demand=demand,
                            cb_loan_open=repay, cb_repaid=repay, cb_interest=interest, cb_draw=draw, cb_loan_close=draw,
                            cb_bought=bought, cb_bank_bonds_open=holdings, cb_collateral_capacity=collateral,
                            cb_reason=reason)


def untracked_reserves(book):
    """Central-bank reserve liability less everything these operations added; must stay the opening amount."""
    return (F.get(book, "BOJ", "RESERVES", "L") - F.get(book, "BOJ", "BOJLOAN", "A")
            - (F.get(book, "BOJ", "BOND", "A") - BOJ_PAIR) + F.get(book, "BOJ", "FACILITY_INTEREST", "L"))


def close(book, result):
    """Symmetric entries for the accepted year."""
    facility, purchase = modes()
    if facility:
        if "cb_collateral_pledged_face" in result:
            pledged = result["cb_collateral_pledged_face"]
            if pledged > F.get(book, "BANK", "BOND", "A") + 1e-8:
                raise ValueError("Pledged face exceeds accepted closing bank holdings")
            if abs(result["cb_repaid"] - F.get(book, "BANK", "BOJLOAN", "L")) > 1e-8:
                raise ValueError("Prior pledge cannot be released without matching loan repayment")
        change = result["cb_draw"] - result["cb_repaid"]
        book = F.post(book, [("BANK", "RESERVES", "A", change), ("BANK", "BOJLOAN", "L", change),
                             ("BOJ", "BOJLOAN", "A", change), ("BOJ", "RESERVES", "L", change)], allow_negative=True)
        paid = result["cb_interest"]
        book = F.post(book, [("BANK", "RESERVES", "A", -paid), ("BOJ", "RESERVES", "L", -paid)], allow_negative=True)
        # memo of interest paid so far (both sides, no effect on net worth); the income itself is in the BOJ profit (NativeCB)
        total = F.get(book, "BOJ", "FACILITY_INTEREST", "L") + paid
        F.set_(book, "BOJ", "FACILITY_INTEREST", "L", total)
        F.set_(book, "BOJ", "FACILITY_INTEREST", "A", total)
    if purchase and result["cb_bought"] > 0:
        book = F.boj_buy_existing(book, "BANK", result["cb_bought"], authority=True)
    return book
