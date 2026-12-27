"""Limited trade-credit recognition inside the annual cash trial."""
from collections import defaultdict
from math import fsum, isfinite

from CashDelivery import PURCHASES
from fulfilment import allocate_supply, journal
from trade_credit import RecognitionLedger, Terms, roll_credit, settle_order

PRIVATE_BUYERS = frozenset(("HH", "NFC", "NPISH", "FIN"))


def is_purchase(item):
    return (item.removesuffix("_import_content") in PURCHASES
            or item in ("exports", "import_content_of_exports"))


def settle(lines, repayments, opening, previous_orders, days, domestic_supply=None):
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
    # Reserve executed cash for all buyers before allocating finite supplier credit.
    # A trial with too little supply for executed cash is rejected at acceptance.
    cash_domestic = fsum(paid for _, _, payee, item, _, paid in lines
                         if payee == "NFC" and is_purchase(item))
    room = float("inf") if domestic_supply is None else max(0., domestic_supply - cash_domestic)
    for ordinal,(year,payer,payee,item,order,paid) in enumerate(lines):
        if not is_purchase(item):
            continue
        if not all(isfinite(v) for v in (order, paid)):
            raise ValueError("nonfinite invoice")
        if paid > order + 1e-8:
            raise ValueError(f"cash above invoice: {year} {payer} {payee} {item}: {paid} > {order}")
        # Proportional settlement can return paid one ULP above the order.
        # Preserve the cash ledger and bound only the invoice classification.
        paid = min(paid, order)
        key = payer,payee,item
        orders[key] += order
        eligible = payer in PRIVATE_BUYERS and payee == "NFC" and payer != payee
        terms = Terms(status="DIAGNOSTIC" if eligible else "UNIDENTIFIED",
                      seller_consents=eligible and days>0, risk_ok=eligible,
                      credit_limit=previous_orders.get(key,0.) * days / 365 if eligible else 0.,
                      open_credit=outstanding[key]+issued[key],
                      sector_class="PRIVATE" if eligible else "PUBLIC")
        proposed = settle_order(order, paid, order, terms)
        credit_room = room if payee == "NFC" else proposed["credit"]
        allocation = allocate_supply([dict(id=ordinal, amount=order-paid,
            backed=proposed["credit"], status="IDENTIFIED" if eligible else "UNIDENTIFIED")],
            credit_room)["orders"][0]
        credit = allocation["delivered"]
        if payee == "NFC":
            room -= credit
        result = dict(proposed, cash=paid, credit=credit, delivered=paid+credit,
                      undelivered=order-paid-credit, supply_short=allocation["supply_short"],
                      identified_unfulfilled=allocation["unbacked"],
                      unidentified_deferral=allocation["unidentified"])
        if allocation["supply_short"] > 0:
            result["reason"] = "SUPPLY_SHORT"
        entries = journal(order, paid, credit, result["undelivered"], payer, payee)
        assert abs(fsum(v for _, side, v in entries if side == "DR") -
                   fsum(v for _, side, v in entries if side == "CR")) <= 1e-8
        invoice_id=f"{year}:{payer}:{payee}:{item}:{ordinal}"
        credit=result["credit"]
        if credit:
            accepted=recognition.recognize(invoice_id,credit)
            assert accepted["accepted"]
            issued[key] += credit
            remaining[year,*key] = remaining.get((year,*key),0.) + credit
        assert abs(order-result["cash"]-credit-result["undelivered"]) <= 1e-8
        cut = result["identified_unfulfilled"] + result["supply_short"]
        withheld["unidentified"] += result["unidentified_deferral"]
        if payee=="NFC":
            withheld["domestic_orders"] += cut
        if item.startswith("capex_purchase"):
            withheld["capital_orders"] += cut
        if payer=="HH" and item.removesuffix("_import_content") in (
              "consumption_incl_vat","patient_charge_within_consumption"):
            withheld["household_orders"] += cut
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
    withheld["domestic_cash_over_capacity"] = (0. if domestic_supply is None else
                                               max(0., cash_domestic-domestic_supply))
    return dict(remaining),dict(orders),dict(withheld),evidence,roll


def commit_contingent_orders(year, closing, result, invoices):
    """Admit only delivered balances for explicitly contingent domestic orders."""
    exclusions=defaultdict(float)
    for line in invoices:
        if line["terms"]=="DIAGNOSTIC":
            exclusions[line["payer"],line["payee"],line["item"]] += line["identified_unfulfilled"] + line["supply_short"]
    total=defaultdict(float)
    for field in ("arrears","unpaid_lines"):
        removed=defaultdict(float)
        rows=closing[field] if field=="arrears" else result[field]
        revised=[]
        for row in rows:
            if field=="arrears":
                origin,payer,payee,item,amount=(row[k] for k in ("year","payer","payee","item","out"))
            else:
                origin,payer,payee,item,accrued,amount=row
            key=payer,payee,item
            cut=min(amount,max(0.,exclusions[key]-removed[key])) if origin==year else 0.
            removed[key]+=cut
            if field=="unpaid_lines":
                total[payer]+=cut
            if not cut or amount-cut>0.:
                revised.append(dict(row,out=amount-cut) if field=="arrears"
                               else (origin,payer,payee,item,accrued-cut,amount-cut))
        assert all(abs(removed[key]-value)<=1e-8 for key,value in exclusions.items())
        source=closing if field=="arrears" else result
        source[field]=revised
    posted = [(payer,payee,item,cut) for (payer,payee,item),cut in exclusions.items() if cut]
    revised_ledger = []
    for current,payer,payee,item,amount,paid in result["ledger"]:
        key = payer,payee,item
        cut = min(max(0.,amount-paid),exclusions[key]) if current == year else 0.
        exclusions[key] -= cut
        if amount > cut:
            revised_ledger.append((current,payer,payee,item,amount-cut,paid))
    result["ledger"] = revised_ledger
    assert fsum(exclusions.values()) <= 1e-8
    annual=result["annual"]
    annual["new_unpaid"]-=fsum(total.values())
    annual["payables_close"]=fsum(row["out"] for row in closing["arrears"])
    for payer,amount in total.items():
        annual["unpaid_"+payer]=annual.get("unpaid_"+payer,0.)-amount
    balances=defaultdict(float)
    for row in closing["arrears"]:
        balances["pay_"+row["payer"]]+=row["out"]
        balances["recv_"+row["payee"]]+=row["out"]
    for key in set(balances)|{k for k in annual if k.startswith(("pay_","recv_"))}:
        annual[key]=balances[key]
    signed_cuts = defaultdict(float)
    capital_cuts = defaultdict(float)
    for payer, payee, item, cut in posted:
        signed_cuts[payer] += cut
        signed_cuts[payee] -= cut
        if item.startswith("capex_purchase"):
            capital_cuts[payer] += cut
    if "accounting_journal" in result:
        result["accounting_journal"] = [(y, sector, gross+signed_cuts[sector],
            transformed+signed_cuts[sector], *rest) for y, sector, gross, transformed, *rest
            in result["accounting_journal"]]
    if "enterprise_profit" in result:
        result["enterprise_profit"] = [(*row[:-1], row[-1]-capital_cuts[row[1]])
                                       for row in result["enterprise_profit"]]
    return posted


TAX_SOURCES = {
    "consumption_tax": "MARKET_CONSUMPTION",
    "import_consumption_tax": "MARKET_CONSUMPTION",
    "other_production_tax": "SQ_OTHER_TAX_PRICE_INDEX",
    "corporate_tax": "CORPORATE",
    "income_tax": "HOUSEHOLD_INCOME",
    "household_contribution": "HOUSEHOLD",
    "employer_contribution": "PAYROLL",
    "imputed_contribution_unclassified_payer": "IMPUTED",
    "production_subsidies": "SUBSIDY",
}


def tax_sources(year, result):
    """Keep current tax postings, noncash and collection of prior tax separate."""
    rows = []
    for _, payer, payee, item, accrued, cash in result["ledger"]:
        if item in TAX_SOURCES:
            rows.append(dict(year=year, payer=payer, payee=payee, source=item,
                             basis=TAX_SOURCES[item], accrued=accrued, cash=cash,
                             noncash=0., unpaid=accrued-cash, old_cash=0.))
    for _, payer, payee, item, amount in result["noncash"]:
        if item in TAX_SOURCES:
            rows.append(dict(year=year, payer=payer, payee=payee, source=item,
                             basis=TAX_SOURCES[item], accrued=amount, cash=0.,
                             noncash=amount, unpaid=0., old_cash=0.))
    for _, payer, payee, item, _, amount in result["repayments"]:
        if item in TAX_SOURCES:
            rows.append(dict(year=year, payer=payer, payee=payee, source=item,
                             basis=TAX_SOURCES[item], accrued=0., cash=0.,
                             noncash=0., unpaid=0., old_cash=amount))
    return rows


def post_accrual(ledger, row, cuts):
    """Undo current contingent purchase postings on both accrual counterparties."""
    by_key = defaultdict(float)
    for payer, payee, item, amount in cuts:
        source = "consumption_incl_vat" if item == "patient_charge_within_consumption" else item
        by_key[payer,payee,source] += amount
    flow = []
    for year, payer, payee, item, amount in ledger.flows:
        key = payer,payee,item
        cut = min(amount,by_key[key]) if year == ledger.year else 0.
        if cut:
            by_key[key] -= cut
            ledger.sector_acct[year,payer]["outlay:"+item] -= cut
            ledger.sector_acct[year,payee]["receipt:"+item] -= cut
            for field in ("NL_", "NW_", "dNW_"):
                row[field+payer] += cut
                row[field+payee] -= cut
        if amount > cut:
            flow.append((year,payer,payee,item,amount-cut))
    assert fsum(by_key.values()) <= 1e-8
    ledger.flows = flow
