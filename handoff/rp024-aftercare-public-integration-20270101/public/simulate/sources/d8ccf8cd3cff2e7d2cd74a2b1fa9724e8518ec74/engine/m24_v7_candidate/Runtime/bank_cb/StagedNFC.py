"""Opening-only credit application and separate accepted settlement evidence."""
from math import isclose, isfinite
from collections import defaultdict

from opcash import claim_gap
from workingcap import expected_cash, fund_chain

EXCLUDED = ("capex_purchase", "consumption_incl_vat", "patient_charge_within_consumption")


def opening_application(*, prior, opening, floor, scheduled, rule="LAST"):
    """No current trial data. No application override before the first observed cash close."""
    history, maintenance, expansion, legacy = prior
    if not all(isfinite(x) for x in (*history, maintenance, expansion, legacy)):
        return None
    expected = expected_cash(history, None, rule)
    import os
    restricted_ = max(0., opening - floor) if os.getenv("SPE_DIAG_LIQUIDITY") else 0.
    return fund_chain(opening=opening, restricted=restricted_, floor=floor, commitments=scheduled,
                      operating_cash=expected, maintenance=maintenance, expansion=expansion,
                      legacy_room=legacy, approval=0.)


def execute(inputs, current, opening_plan):
    """The bank can supply at most the ex-ante application and current uncovered uses."""
    if opening_plan is None:
        return current, current["credit_request"]
    request = opening_plan["credit_request"]
    approval = inputs["approval"]
    effective = min(approval, request, current["credit_request"])
    return {**current, "investment_budget": current["investment_self_funds"] +
            inputs["legacy_room"] + effective, "usable_new_approval": effective}, request


def bridge(original, result, target):
    accrued = defaultdict(float)
    current_cash = defaultdict(float)
    adjusted = defaultdict(float)
    old = defaultdict(float)

    def add(book, payer, payee, item, value):
        if "NFC" in (payer, payee) and payer != payee:
            book[payer, payee, item] += value

    for p, q, item, amount in original:
        add(accrued, p, q, item, amount)
    for _, p, q, item, amount, paid in result["ledger"]:
        add(current_cash, p, q, item, paid)
        add(adjusted, p, q, item, amount)
    for _, p, q, item, _, paid in result["repayments"]:
        add(old, p, q, item, paid)
    rows = []
    for key in sorted(accrued.keys() | current_cash.keys() | old.keys()):
        p, q, item = key
        sign = 1 if p == "NFC" else -1
        excluded = item.startswith(EXCLUDED)
        gap = 0. if excluded else sign * (accrued[key] - current_cash[key])
        rows.append(dict(payer=p, payee=q, item=item, excluded_current=excluded,
                         original_accrual=accrued[key], settlement_accrual=adjusted[key],
                         cash_current=current_cash[key], old_cash=old[key],
                         current_gap=gap, old_gap=-sign * old[key]))
    matched = claim_gap("NFC", [(p,q,i,adjusted[p,q,i],paid) for (p,q,i),paid in current_cash.items()],
                        [(p,q,x) for (p,q,i),x in old.items()],
                        [(p,q,x) for (p,q,i),x in old.items()], EXCLUDED)
    reconstructed = sum(r["current_gap"] + r["old_gap"] for r in rows)
    return dict(gap_by_original_accrual=reconstructed, gap_by_settlement_accrual=matched,
                reclassification_gap=reconstructed-matched,
                residual_outside_raw_bridge=target-reconstructed), rows
