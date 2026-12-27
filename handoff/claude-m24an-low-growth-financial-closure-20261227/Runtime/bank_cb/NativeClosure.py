"""M24y: closing the bank account used by the credit screen, refinancing of overdue NFC principal and partial approval
for a borrower above its limit.  Every switch is default OFF and acts on the common bank route; none reads the policy.

SPE_BANK_CFC=NET            accounting correction: consumption of fixed capital is not retained as bank equity.  The fixed
                            engine books gross retention (incl. CFC) into the equity used by the capital screen.
SPE_BANK_BOOK=BANK_ONLY     accounting correction: the capital screen's assets are the bank book.  Government bonds held by
                            the central bank and by insurers are removed (the former are already on the bank side as
                            reserves), bonds bought from the pension reserve (FIN OTHER) are added.
SPE_BANK_RECV=EXCLUDE       valuation bound (not a correction): income accrued to FIN with no cash from the payer is not
                            counted as bank capital.  Current receivables are deducted, later cash receipts added back.
SPE_BANK_RECV=NOPAYER       M24z valuation sensitivity: only the part of FIN's unpaid clearing receipts for which no
                            payer accrued anything (clearing outflows promised above inflows accrued, pro rata) is not
                            counted as bank capital.  Claims with an identified debtor stay as accrual income.
SPE_BANK_REFI=VIABLE        contract sensitivity: at the opening of a year, overdue NFC principal is repaid by a new loan
                            (no cash moves; old claim down, new claim up by the same amount) only if last year's debt was
                            within the borrower limit and only up to maturity x last year's operating cash less the loans
                            not yet due.  The amount stays a non-performing (rescheduled) stock for provisioning.
SPE_BANK_PARTIAL=MAINTENANCE contract sensitivity: a borrower may always draw up to the smaller of the principal it repaid
                            this year and this year's maintenance investment demand, even when its room under the income
                            multiple is smaller or negative (debt does not rise above opening less repayment plus redraw).
                            The repayment-capacity and bank capacity tests still apply.
"""
import math
import os

FLAGS = dict(SPE_BANK_CFC="NET", SPE_BANK_BOOK="BANK_ONLY", SPE_BANK_RECV="EXCLUDE", SPE_BANK_REFI="VIABLE",
             SPE_BANK_PARTIAL="MAINTENANCE")


def on(name):
    v = os.getenv(name, "")
    if v not in ("", FLAGS[name]):
        raise ValueError(f"{name} must be {FLAGS[name]} or unset")
    return bool(v)


def recv_mode():
    v = os.getenv("SPE_BANK_RECV", "")
    if v not in ("", "EXCLUDE", "NOPAYER"):
        raise ValueError("SPE_BANK_RECV must be EXCLUDE, NOPAYER or unset")
    return v


def no_payer_share(rows):
    """FIN's clearing receipts that no payer owes: per item group, the clearing outflow accrued above the inflow accrued
    is spread pro rata over all payees; capped at FIN's own unpaid amount.  rows: (year, payer, payee, item, accrued, paid)."""
    result = 0.
    for transfers in (False, True):
        group = [r for r in rows if ("transfer" in r[3]) == transfers]
        promised = math.fsum(r[4] for r in group if r[1] == "CLR")
        owed = math.fsum(r[4] for r in group if r[2] == "CLR")
        if promised <= 0 or promised <= owed:
            continue
        fin = [r for r in group if r[1] == "CLR" and r[2] == "FIN"]
        result += min((promised - owed) / promised * math.fsum(r[4] for r in fin), math.fsum(r[4] - r[5] for r in fin))
    return result


def rescheduled_not_due(state):
    """Rescheduled principal not yet past due (the past-due part is already in arrears)."""
    total = []
    for c in state.get("cohorts_nfc", {}).get("cohorts", []):
        balance = c["principal"] - c["paid"]
        past = max(0., c.get("due_cum", 0.) - c["paid"])
        if c.get("rs", 0.) and c["principal"] > 0:
            total.append(max(0., balance - past) * min(1., c["rs"] / c["principal"]))
    return math.fsum(total)


def refinance(s, lev, maturity, year):
    """Modify the opening state s in place and return the refinanced amount.  Uses only the previous year's information."""
    prior = s.get("refi_prior")
    if not prior or s.get("arrears_nfc", 0.) <= 1e-8:
        return 0.
    if s["loans_nfc"] > lev * max(0., prior["base"]) or prior["cash"] <= 0:
        return 0.
    not_due = s["inc_nfc"] - s["arrears_nfc"]
    room = min(s["arrears_nfc"], maturity * prior["cash"] - not_due)
    if room <= 1e-8:
        return 0.
    cohorts = s["cohorts_nfc"]["cohorts"]
    left = room
    for c in sorted(cohorts, key=lambda c: c["year"]):
        past = max(0., c.get("due_cum", 0.) - c["paid"])
        a = min(past, left)
        if a > 0:
            c["paid"] += a      # old claim settled by the new loan; no deposit is created or destroyed
            left -= a
    amount = room - left
    last = [c for c in cohorts if c["year"] == year - 1]
    if last:
        last[0]["principal"] += amount
        last[0]["rs"] = last[0].get("rs", 0.) + amount
    else:
        cohorts.append(dict(year=year - 1, principal=amount, paid=0., due_cum=0., rs=amount))
    s["arrears_nfc"] -= amount
    s["cohorts_nfc"]["arrears_prev"] = max(0., s["cohorts_nfc"].get("arrears_prev", 0.) - amount)
    return amount
