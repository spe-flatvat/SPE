"""M24g: common register of tax receivables (government) / payables (payer), observation only, SQ / F / N3 alike.
Default OFF (SPE_TAX_SETTLEMENT unset).  Recovery of old tax claims is done by the EXISTING engine step (current claims first, then old arrears from the
payer's own free cash, ordered by origin year, payer, payee, item).  Nothing here changes an order, creates cash, forgives or forces a payment.
    opening + new_unpaid - prior_recovery - extinguished = closing        extinguished is derived and must be 0.
"""
import os
from collections import defaultdict

TAXES = ("consumption_tax", "import_consumption_tax", "corporate_tax", "other_production_tax", "income_tax")
CONTRIB = ("employer_contribution", "household_contribution")
COLUMNS = ("year", "policy", "kind", "payer", "receiver", "item", "origin_year", "opening", "accrued", "current_cash", "new_unpaid",
           "prior_recovery", "total_cash", "extinguished", "closing")


def enabled():
    v = os.getenv("SPE_TAX_SETTLEMENT", "")
    if v not in ("", "ON"): raise ValueError("SPE_TAX_SETTLEMENT must be ON or unset")
    return v == "ON"


def kind(item, payee):
    if item in TAXES and payee == "GOV": return "TAX"
    if item in CONTRIB and (payee == "SS" or payee.startswith("SS_")): return "SOCIAL_CONTRIBUTION"
    return None


def stock(arrears):
    out = defaultdict(float)
    for line in arrears:
        if kind(line["item"], line["payee"]): out[line["payer"], line["payee"], line["item"], line["year"]] += line["out"]
    return out


class Register:
    def __init__(self, policy, opening_arrears):
        self.policy, self.prev, self.rows = policy, stock(opening_arrears), []

    def accept(self, year, cash_result, closing_arrears):
        close = stock(closing_arrears)
        accrued, paid, old = defaultdict(float), defaultdict(float), defaultdict(float)
        for _, payer, payee, item, a, p in cash_result["ledger"]:
            if kind(item, payee): accrued[payer, payee, item, year] += a; paid[payer, payee, item, year] += p
        for _, payer, payee, item, origin, x in cash_result["repayments"]:
            if kind(item, payee): old[payer, payee, item, origin] += x
        for key in sorted(set(self.prev) | set(close) | set(accrued) | set(old)):
            payer, payee, item, origin = key
            o, a, c, r, z = self.prev.get(key, 0.0), accrued.get(key, 0.0), paid.get(key, 0.0), old.get(key, 0.0), close.get(key, 0.0)
            new = a - c
            self.rows.append(dict(year=year, policy=self.policy, kind=kind(item, payee), payer=payer, receiver=payee, item=item, origin_year=origin,
                                  opening=o, accrued=a, current_cash=c, new_unpaid=new, prior_recovery=r, total_cash=c + r, extinguished=o + new - r - z, closing=z))
        self.prev = close
