"""Apply the FIN dividend envelope without extinguishing payables."""
from collections import defaultdict

from Enterprise import KEY

PREFIX = "fin_dividend_prior:"
CURRENT = "fin_dividend_cap_current"


def is_dividend(line):
    return line["payer"] == "FIN" and line["item"] == KEY


def apply_limit(opening, claims, year, limit):
    remaining = max(0., limit)
    old = [line for line in opening["arrears"] if is_dividend(line)]
    opening = dict(opening, arrears=[line for line in opening["arrears"] if not is_dividend(line)])
    result = []
    prior = {}
    current = defaultdict(float)
    for index, line in enumerate(sorted(old, key=lambda line: (line["year"], line["payee"]))):
        offered = min(remaining, line["out"])
        remaining -= offered
        name = PREFIX + str(index)
        prior[name] = line
        if offered:
            result.append(("FIN", line["payee"], name, offered))
    for payer, payee, item, amount in claims:
        if payer == "FIN" and item == KEY:
            current[payee] += amount
        else:
            result.append((payer, payee, item, amount))
    # New claims have equal priority when the remaining envelope binds.
    total = sum(current.values())
    scale = min(1., remaining/total) if total else 0.
    for payee, amount in current.items():
        if amount * scale:
            result.append(("FIN", payee, CURRENT, amount*scale))
    return opening, result, (prior, current, total)


def restore(closing, result, controls, year):
    prior, current, total = controls
    annual = result["annual"]
    cash_current = defaultdict(float)
    cash_prior = defaultdict(float)
    offered_prior = offered_current = 0.
    output = []
    for line in result["ledger"]:
        _, payer, payee, item, accrued, paid = line
        if item in prior:
            offered_prior += accrued
            cash_prior[item] += paid
            if paid:
                result["repayments"].append((year, payer, payee, KEY, prior[item]["year"], paid))
        elif item == CURRENT:
            cash_current[payee] += paid
            offered_current += accrued
        else:
            output.append(line)
    def tagged(item):
        return item == CURRENT or item.startswith(PREFIX)
    closing["arrears"] = [line for line in closing["arrears"] if not tagged(line["item"])]
    result["unpaid_lines"] = [line for line in result["unpaid_lines"] if not tagged(line[3])]
    paid_prior = sum(cash_prior.values())
    annual["claims_total"] += total - offered_current - offered_prior
    annual["new_unpaid"] += total - offered_current - offered_prior + paid_prior
    annual["unpaid_FIN"] = annual.get("unpaid_FIN", 0.) + total - offered_current - offered_prior + paid_prior
    annual["repaid"] += paid_prior
    annual["cash_out_FIN"] = annual.get("cash_out_FIN", 0.) - paid_prior
    for key, line in prior.items():
        leftover = line["out"] - cash_prior[key]
        if leftover > 1e-12:
            closing["arrears"].append(dict(line, out=leftover))
        payee = line["payee"]
        annual[f"cash_in_{payee}"] = annual.get(f"cash_in_{payee}",0.) - cash_prior[key]
    for payee, amount in current.items():
        paid = cash_current[payee]
        output.append((year, "FIN", payee, KEY, amount, paid))
        if amount-paid > 1e-12:
            closing["arrears"].append(dict(year=year, payer="FIN", payee=payee, item=KEY,
                                           amount=amount, out=amount-paid))
            result["unpaid_lines"].append((year,"FIN",payee,KEY,amount,amount-paid))
    result["ledger"] = output
    annual["payables_close"] = sum(line["out"] for line in closing["arrears"])
    for key in annual:
        if key.startswith(("pay_", "recv_")):
            annual[key] = 0.
    for line in closing["arrears"]:
        pay = f"pay_{line['payer']}"
        recv = f"recv_{line['payee']}"
        annual[pay] = annual.get(pay,0.) + line["out"]
        annual[recv] = annual.get(recv,0.) + line["out"]
