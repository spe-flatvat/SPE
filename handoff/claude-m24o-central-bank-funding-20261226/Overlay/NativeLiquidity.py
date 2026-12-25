"""Native credit-trial settlement bridge. Its reserve balance is a model proxy."""
from collections import defaultdict
from math import fsum, isfinite

from claude_cb_liquidity import (boj_lend, boj_loan_entries, boj_repay_entries,
                                 liquidity, market_sale_entries)

TOL = 1e-8


def facility(request, terms=None):
    """Require a confirmed award and unique securities with available collateral."""
    if not terms or not terms.get("confirmed"):
        return dict(approved=0., capacity=0., reason="UNCONFIRMED", entries=[])
    days, rate, award = (terms[k] for k in ("days", "rate", "award"))
    if not (0 < days <= 3660 and all(isfinite(x) and x >= 0 for x in (rate, award, request))):
        raise ValueError("Invalid operation terms")
    collateral = terms["collateral"]
    ids = [x["id"] for x in collateral]
    if len(set(ids)) != len(ids):
        raise ValueError("Duplicate collateral")
    available = []
    for lot in collateral:
        face, haircut, pledged = (lot[key] for key in ("face", "haircut", "pledged"))
        if not (isfinite(face) and face >= 0 and 0 <= haircut < 1 and
                0 <= pledged <= face * (1-haircut)):
            raise ValueError("Invalid collateral valuation or pledge")
        if lot["eligible"]:
            available.append((lot["id"], face * (1-haircut) - pledged))
    award_result = boj_lend(min(request, award), fsum(v for _,v in available), 1., 0., 0.)
    draw = award_result["approved"]
    left = draw
    encumbrance = {}
    for key, room in available:
        encumbrance[key] = min(left, room)
        left -= encumbrance[key]
    return dict(award_result, locked=encumbrance, days=days, rate=rate,
                entries=boj_loan_entries(draw, "BANK", "BOJ"))


def repay(draw, due_interest, reserves):
    if not all(isfinite(x) and x >= 0 for x in (draw, due_interest, reserves)):
        raise ValueError("Invalid amounts")
    if draw + due_interest > reserves:
        raise ValueError("Insufficient reserves")
    entries = boj_repay_entries(draw, "BANK", "BOJ")
    entries += [("BANK","RES","A",-due_interest), ("BOJ","RES","L",-due_interest),
                ("BANK","EQUITY","L",-due_interest), ("BOJ","EQUITY","L",due_interest)]
    return entries


def cash_components(result, foreign_recovery, coupon_alloc, cb_release):
    flows = defaultdict(float)
    for name, rows in (("CURRENT", result["ledger"]), ("PRIOR", result["repayments"])):
        for _, payer, payee, item, _, paid in rows:
            if payer == payee or "FIN" not in (payer, payee):
                continue
            peer = payer if payee == "FIN" else payee
            flows[(name, peer, item)] += paid * (1 if payee == "FIN" else -1)
    for sector, (_, paid) in sorted(coupon_alloc.items()):
        flows["RECLASSIFICATION",sector,"restricted_coupon_custody"] -= paid
    flows["RECLASSIFICATION","BOJ","interest_setoff_release"] += cb_release
    flows["RECLASSIFICATION","ROW","assigned_recovery_retires_deposit"] -= foreign_recovery
    return dict(flows)


def on_us_scope(flows, custody_is_liability=False):
    """Keep only flows that leave the deposit system (central-bank custody and set-off).

    Every ledger counterparty holds its deposit at the consolidated FIN, so its
    payments to or from FIN change the deposit liability, not reserves.
    Excluded rows stay listed with a zero proxy amount."""
    # M24o: in the sector book the central-bank coupon stays with the bank as a custody
    # liability, so deducting it from reserves as well (M24n) counted it twice.
    kept = {key: (value if key[0] == "RECLASSIFICATION" and key[1] == "BOJ" and not custody_is_liability else 0.)
            for key, value in flows.items()}
    return kept, fsum(kept.values())


def trial_record(trial, result, flows, on_us=False, operations=()):
    """Attach a fresh snapshot to the isolated trial, consumed only on commit."""
    trial.cash_result["Bank_Reserve_Entries"] = [
        (result["year"],phase,peer,item,value,
         "ON_US_DEPOSIT_SETTLEMENT_EXCLUDED" if on_us and not (phase == "RECLASSIFICATION" and peer == "BOJ")
         else "LEGACY_PROXY_ROUTE_UNOBSERVED" if phase != "RECLASSIFICATION" else "PROXY_SCOPE_ADJUSTMENT")
        for (phase,peer,item),value in sorted(flows.items())]
    trial.cash_result["Bank_Reserve_Entries"] += [
        (result["year"],"RECLASSIFICATION","BOJ",item,value,"DIAGNOSTIC_CENTRAL_BANK_OPERATION")
        for item,value in operations]
    trial.cash_result["Bank_Reserve_Entries"] += [
        (result["year"],"DIAGNOSTIC","OUTSIDE_MODEL","new_credit_assumed_settlement_leak",
         -result["reserve_leak_memo"],"ASSUMED_NO_OBSERVED_COUNTERPART")]
