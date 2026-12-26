"""Artificial JPY ROW contracts on trial-local cash and the existing FCE waterfall."""
from dataclasses import dataclass, replace
from math import fsum, isfinite
import os

from expect import InfoSet
from extacct import Books
from rowfund import coupon_due, exchange_in_kind, form_bid, form_request, issue_bond, match, settle_claim

START = int(os.getenv("SPE_ROW_FUNDING_START", "2039"))   # M24l: start year switch; default unchanged
# M24ac (default OFF): residents' net acquisition of ROW securities (external financial account).
# SPE_ROW_FA = GDP:<share of prior-year nominal GDP> | INCOME:<share of prior-year net cash property income from ROW>
FA = os.getenv("SPE_ROW_FA", "")
if FA and FA.split(":")[0] not in ("GDP", "INCOME"):
    raise ValueError("SPE_ROW_FA must be GDP:<share> or INCOME:<share>")
FA_FIRST = {"GDP": 642.4147, "INCOME": 30.36}   # FY2024 SNA nominal GDP / BOP primary income 41.71 less SNA net reinvested earnings 11.35 (2027 base only)
RATE = float(os.getenv("SPE_ROW_FA_RATE", ".03")) if FA else .03
MATURITY = 99 if FA else 5   # FA mode: net acquisition, no redemption inside the horizon
TOL = 1e-8
CURRENCY = "JPY"


@dataclass(frozen=True)
class Bond:
    origin: int
    holder: str
    face: float
    arrears: float = 0.
    rate: float = RATE
    currency: str = CURRENCY

    @property
    def maturity(self):
        return self.origin + MATURITY


@dataclass(frozen=True)
class Order:
    mode: str
    request: float
    bid: float
    agreement: float
    reserve: float
    reason: str


def available_claims(state, before):
    assigned = {}
    for leg in state.get("external_assignments", ()):
        if leg["item"] == "exports":
            y = leg["origin"]
            assigned[y] = assigned.get(y, 0.) + leg["balance"]
    result = []
    for claim in sorted(state["arrears"], key=lambda c: c["year"]):
        y = claim["year"]
        if y >= before or (claim["payer"], claim["payee"], claim["item"]) != ("ROW", "NFC", "exports"):
            continue
        blocked = min(claim["out"], assigned.get(y, 0.))
        assigned[y] = assigned.get(y, 0.) - blocked
        result.append((claim, claim["out"] - blocked))
    if any(x > TOL for y, x in assigned.items() if y < before):
        raise ValueError("assigned export claims exceed bilateral arrears")
    return result


def prepare(year, opening, settlement_open, financing, floor):
    mode = os.getenv("SPE_ROW_FUNDING", "")
    if mode not in ("", "CASH", "IN_KIND", "NO_AGREEMENT", "BANK_UNIDENTIFIED"):
        raise ValueError("unknown ROW funding mode")
    if FA and mode != "CASH":
        raise ValueError("SPE_ROW_FA needs the CASH funding route")
    if not mode or year < START:
        return settlement_open, None
    if FA:
        kind, share = FA.split(":")
        share = float(share)
        if not isfinite(share) or not 0. <= share <= 1.:
            raise ValueError("SPE_ROW_FA share out of range")
        base = opening.get("row_fa_base_" + kind, FA_FIRST[kind])
        limit = share * max(0., base)
    else:
        limit = float(os.getenv("SPE_ROW_FUNDING_WISH", "15"))
        if not isfinite(limit) or limit not in (5., 15., 30.):
            raise ValueError("ROW artificial bid must be 5, 15 or 30")
    info = InfoSet()
    info.put("identified_opening_need", fsum(v for _, v in available_claims(opening, year)), "OPENING")
    info.put("buyer_opening_deposit", opening["dep"]["HH"], "OPENING")
    cash = info.read("buyer_opening_deposit", "OPENING")
    # Give existing fixed debits and the model floor first claim on opening deposits.
    # Positive current financing is never an eligible source for the reservation.
    free = max(0., cash + min(0., financing["HH"]) - max(0., floor))
    need = info.read("identified_opening_need", "OPENING")
    request = form_request({}, need, limit if FA else 30., RATE, CURRENCY, MATURITY)
    holder_resource = need if mode == "IN_KIND" else free
    bid = None if mode == "BANK_UNIDENTIFIED" else form_bid(
        holder_resource, limit, .04 if mode == "NO_AGREEMENT" else (min(.02, RATE) if FA else .02), CURRENCY, MATURITY)
    agreement, reason = match(request, bid)
    if os.getenv("SPE_ROW_CAPACITY") == "ON":
        from rowcap import issue
        agreement = issue(agreement,request["qty"],holder_resource)
    reserve = agreement if mode == "CASH" else 0.
    if reserve:
        deposits = dict(settlement_open["dep"])
        deposits["HH"] -= reserve
        settlement_open = dict(settlement_open, dep=deposits)
    return settlement_open, Order(mode, request["qty"], 0. if bid is None else bid["qty"],
                                  agreement, reserve, reason)


def service_legs(year, bonds):
    """Coupon incl. arrears, then maturity principal, then FCE's old invoices."""
    result = {}
    for kind in ("coupon", "principal"):
        for i, bond in enumerate(bonds):
            due = (bond.arrears + coupon_due(bond.face, bond.rate) if kind == "coupon"
                   else bond.face if year >= bond.maturity else 0.)
            if due > 0.:
                result[f"__ROW_OLD:BOND:{kind}:{i}"] = (i, bond.holder, kind, due)
    return result


def finish(year, order, opening, closing, result, financing):
    bonds = opening.get("row_funding_bonds", ())
    paid = result.get("row_bond_service", {})
    legs = service_legs(year, bonds)
    if set(paid) - legs.keys():
        raise ValueError("unrecognized ROW service entry")
    before = fsum(closing["dep"].values())
    cohort_rows, successor = [], []
    for i, bond in enumerate(bonds):
        accrued = coupon_due(bond.face, bond.rate)
        interest = paid.get(f"__ROW_OLD:BOND:coupon:{i}", 0.)
        principal = paid.get(f"__ROW_OLD:BOND:principal:{i}", 0.)
        due = bond.face if year >= bond.maturity else 0.
        residual_interest = bond.arrears + accrued - interest
        face = bond.face - principal
        if min(residual_interest, face, interest, principal) < -TOL or principal > due + TOL:
            raise ValueError("ROW service outside contract")
        newer = replace(bond, face=max(0., face), arrears=max(0., residual_interest))
        if newer.face or newer.arrears:
            successor.append(newer)
        financing["ROW"] -= interest + principal
        financing[bond.holder] += interest + principal
        cohort_rows.append(dict(year=year,origin=bond.origin,holder=bond.holder,currency=bond.currency,
                                maturity=bond.maturity,opening=bond.face,issue=0.,coupon_accrued=accrued,
                                coupon_arrears_open=bond.arrears,coupon_paid=interest,
                                coupon_arrears_close=newer.arrears,principal_due=due,principal_paid=principal,
                                principal_overdue=newer.face if due else 0.,closing=newer.face,valuation=0.))

    # Current-year cash is never used to fund the purchase. The unused opening
    # reservation is returned after existing clearing/asset choices have run.
    deps = closing["dep"]
    deps["HH"] += order.reserve
    before += order.reserve
    held = "HH" if order.mode == "CASH" else "NFC"
    transformed = []
    books = Books()
    books.open("HH", "A", "deposit_JPY", order.reserve)
    remaining = order.agreement
    for claim, eligible in available_claims(closing, year):
        quantity = min(remaining, eligible)
        if not quantity:
            continue
        vintage = claim["year"]
        key = f"export:{vintage}:{len(transformed)}"
        books.open("NFC", "A", key, eligible)
        books.open("ROW", "L", key, eligible)
        if order.mode == "CASH":
            issue_bond(books, key+":issue", "ROW", held, quantity)
            settle_claim(books, key+":settle", "ROW", "NFC", key, quantity)
        else:
            exchange_in_kind(books, key+":exchange", "NFC", "ROW", key, quantity)
        claim["out"] -= quantity
        transformed.append((vintage, quantity))
        remaining -= quantity
    executed = fsum(v for _, v in transformed)
    cash = executed if order.mode == "CASH" else 0.
    if cash > order.reserve + TOL or books.bal("ROW","L","bond_JPY") != books.bal(held,"A","bond_JPY"):
        raise ValueError("unfunded purchase or unmatched bond")
    deps["HH"] -= cash
    deps["NFC"] += cash
    financing["HH"] -= cash
    financing["NFC"] += cash
    if deps["HH"] < -TOL or abs(fsum(deps.values()) - before) > TOL:
        raise ValueError("ROW transaction violated deposit conservation")
    if executed:
        new = Bond(year, held, executed)
        successor.append(new)
        cohort_rows.append(dict(year=year,origin=year,holder=held,currency=CURRENCY,
                                maturity=new.maturity,opening=0.,issue=executed,coupon_accrued=0.,
                                coupon_arrears_open=0.,coupon_paid=0.,coupon_arrears_close=0.,
                                principal_due=0.,principal_paid=0.,principal_overdue=0.,
                                closing=executed,valuation=0.))
    closing["row_funding_bonds"] = tuple(successor)
    closing["arrears"] = [x for x in closing["arrears"] if x["out"] > 1e-12]
    for sector in ("HH", "NFC", "ROW"):
        result["annual"]["dep_" + sector] = deps[sector]
    result["row_funding_extinguished"] = transformed
    result["row_funding_cohorts"] = cohort_rows
    result["row_funding"] = dict(year=year,mode=order.mode,request=order.request,bid=order.bid,
        agreement=order.agreement,opening_reservation=order.reserve,refund=order.reserve-cash,
        issue=executed,hh_cash_debit=cash,row_cash_receipt=cash,nfc_cash_credit=cash,
        in_kind=executed-cash,match_status=order.reason,holder=held if executed else "",
        coupon_paid=fsum(c["coupon_paid"] for c in cohort_rows),
        principal_paid=fsum(c["principal_paid"] for c in cohort_rows),
        principal_overdue=fsum(c["principal_overdue"] for c in cohort_rows),
        coupon_overdue=fsum(c["coupon_arrears_close"] for c in cohort_rows),
        hh_coupon=fsum(c["coupon_paid"] for c in cohort_rows if c["holder"]=="HH"),
        nfc_coupon=fsum(c["coupon_paid"] for c in cohort_rows if c["holder"]=="NFC"),
        hh_bond_face=fsum(c.face for c in successor if c.holder=="HH"),
        nfc_bond_face=fsum(c.face for c in successor if c.holder=="NFC"),
        row_bond_face=fsum(c.face for c in successor),valuation=0.)


def fa_bases(closing, result, nominal):
    """M24ac: predetermined bases for next year's acquisition limit (only called when SPE_ROW_FA is set)."""
    net = 0.
    for line in result["ledger"]:
        _, payer, payee, item, _, cash = line
        if item.startswith("property") and "ROW" in (payer, payee):
            net += cash if payer == "ROW" else -cash
    for _, payer, payee, item, _, cash in result["repayments"]:
        if item.startswith("property") and "ROW" in (payer, payee):
            net += cash if payer == "ROW" else -cash
    closing["row_fa_base_GDP"] = nominal
    closing["row_fa_base_INCOME"] = max(0., net)
