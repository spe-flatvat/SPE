"""Limited trade-credit recognition inside the annual cash trial."""
from collections import defaultdict
from math import fsum, isfinite

from CashDelivery import PURCHASES
from trade_credit import RecognitionLedger, Terms, roll_credit, settle_order

PRIVATE_BUYERS = frozenset(("HH", "NFC", "NPISH", "FIN"))


def is_purchase(item):
    return item.removesuffix("_import_content") in PURCHASES


def settle(lines, repayments, opening, previous_orders, days):
    """Classify eligible current invoices and roll the matching approved subset.

    Legacy FCE claims remain available as gross legal/exposure records. This
    classifier does not infer the legal status of any residual unpaid amount.
    """
    if days not in (0, 1, 2, 5, 30):
        raise ValueError("unsupported diagnostic duration")
    remaining = {(y, p, q, item): float(amount) for (y,p,q,item),amount in opening.items()}
    old_paid = defaultdict(float)
    for _, payer, payee, item, origin, paid in repayments:
        key = origin,payer,payee,item
        if key in remaining:
            applied = min(paid, remaining[key])
            remaining[key] -= applied
            old_paid[key] += applied
    outstanding = defaultdict(float)
    for (_,p,q,item), amount in remaining.items():
        outstanding[p,q,item] += amount

    issued, orders, evidence, withheld = defaultdict(float), defaultdict(float), [], defaultdict(float)
    recognition = RecognitionLedger()
    for ordinal,(year,payer,payee,item,order,paid) in enumerate(lines):
        if not is_purchase(item):
            continue
        if not all(isfinite(v) for v in (order, paid)):
            raise ValueError("nonfinite invoice")
        key = payer,payee,item
        orders[key] += order
        eligible = payer in PRIVATE_BUYERS and payee == "NFC" and payer != payee
        terms = Terms(status="DIAGNOSTIC" if eligible else "UNIDENTIFIED",
                      seller_consents=eligible and days>0, risk_ok=eligible,
                      credit_limit=previous_orders.get(key,0.) * days / 365 if eligible else 0.,
                      open_credit=outstanding[key]+issued[key],
                      sector_class="PRIVATE" if eligible else "PUBLIC")
        result=settle_order(order,paid,order,terms)
        invoice_id=f"{year}:{payer}:{payee}:{item}:{ordinal}"
        credit=result["credit"]
        if credit:
            accepted=recognition.recognize(invoice_id,credit)
            assert accepted["accepted"]
            issued[key] += credit
            remaining[year,*key] = remaining.get((year,*key),0.) + credit
        assert abs(order-result["cash"]-credit-result["undelivered"]) <= 1e-8
        if payee=="NFC":
            withheld["domestic_orders"] += result["undelivered"]
        if item.startswith("capex_purchase"):
            withheld["capital_orders"] += result["undelivered"]
        if payer=="HH" and item.removesuffix("_import_content") in (
              "consumption_incl_vat","patient_charge_within_consumption"):
            withheld["household_orders"] += result["undelivered"]
        evidence.append(dict(year=year,invoice_id=invoice_id,payer=payer,payee=payee,item=item,
            order=order,due_year=year+terms.due_years if credit else None,terms=terms.status,
            cap=terms.credit_limit,opening_and_prior_use=terms.open_credit,
            seller_consents=terms.seller_consents,**result))
    roll=[]
    for key, balance in remaining.items():
        origin,*pair=key
        new = balance if key not in opening else 0.
        paid=old_paid[key]
        assert abs(roll_credit(opening.get(key,0.),new,paid)-balance) <= 1e-8
        roll.append(dict(origin_year=origin,payer=pair[0],payee=pair[1],item=pair[2],
            due_year=origin+1,credit_open=opening.get(key,0.),credit_new=new,
            old_cash=paid,receivable_close=balance,payable_close=balance,gdp_from_old_cash=0.))
    for key in ("domestic_orders","capital_orders","household_orders"):
        withheld[key] += 0.
    assert abs(fsum(issued.values())-recognition.total) <= 1e-8
    return dict(remaining),dict(orders),dict(withheld),evidence,roll
