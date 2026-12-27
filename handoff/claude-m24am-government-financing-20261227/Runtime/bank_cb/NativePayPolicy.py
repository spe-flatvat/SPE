"""M24x: corporate payment order, dividend condition and bank / borrower limit switches.  Every switch is default OFF.
All of them act on the common corporate and bank routes; none reads the policy name (SQ / F / N3).

SPE_BANK_LEAK=OFF            connection-correction candidate: no reserve outflow per new loan.  The fixed engine removes
                             leak (0.05) x new credit from the bank reserve proxy while the matching deposit stays at the
                             bank and no other account receives it.
SPE_BANK_LIQ_MIN=<ratio>     sensitivity: required reserves / deposits used by the bank screen (fixed engine: half of the
                             opening ratio, about 0.13)
SPE_LEV_NFC=<multiple>       sensitivity: NFC borrower limit = multiple x income base (fixed engine: 6)
SPE_NFC_DIV=OCF              behaviour sensitivity: NFC dividends declared <= operating cash flow of the previous accepted year
                             (receipts - payments, before dividends, capital-goods imports and loan principal)
SPE_BANK_ARREARS=STOP        behaviour sensitivity: no new NFC credit while NFC principal is in arrears at the opening
SPE_NFC_ORDER                priority sensitivities, comma list of
    DIV_JUNIOR               NFC pays current dividends only after every other current claim
    PRINCIPAL_JUNIOR         NFC loan principal only from cash left after the current claims (unpaid stays a bank claim)
"""
import math
import os

ORDERS = ("DIV_JUNIOR", "PRINCIPAL_JUNIOR")
DIVIDEND = "profit_linked_dividend"
PURCHASES = ("capex_purchase", "consumption_incl_vat", "patient_charge_within_consumption")


def _number(name, low, high):
    v = os.getenv(name, "")
    if not v:
        return None
    x = float(v)
    if not (math.isfinite(x) and low <= x <= high):
        raise ValueError(f"{name} out of range: {v}")
    return x


def orders():
    s = {x for x in os.getenv("SPE_NFC_ORDER", "").split(",") if x}
    if s - set(ORDERS):
        raise ValueError("SPE_NFC_ORDER takes DIV_JUNIOR, PRINCIPAL_JUNIOR")
    return s


def bank_params(params):
    """Override bank screen parameters in place."""
    leak = os.getenv("SPE_BANK_LEAK", "")
    if leak not in ("", "OFF"):
        raise ValueError("SPE_BANK_LEAK must be OFF or unset")
    if leak:
        params["leak"] = 0.0
    liq = _number("SPE_BANK_LIQ_MIN", 1e-6, 1.0)
    if liq is not None:
        params["liq_min"] = liq
    lev = _number("SPE_LEV_NFC", 0.0, 100.0)
    if lev is not None:
        params["lev_nfc"] = lev
    return params


def arrears_stop(opening_arrears):
    v = os.getenv("SPE_BANK_ARREARS", "")
    if v not in ("", "STOP"):
        raise ValueError("SPE_BANK_ARREARS must be STOP or unset")
    return v == "STOP" and opening_arrears > 1e-8


def unpaid_before_principal(ledger_lines):
    """Current-year NFC bills left unpaid that rank above principal; lines are (year, payer, payee, item, accrued, paid)."""
    skip_div = "DIV_JUNIOR" in orders()
    return math.fsum(a - p for _, payer, _, item, a, p in ledger_lines
                     if payer == "NFC" and not item.startswith(PURCHASES) and not (skip_div and item == DIVIDEND))


def dividend_rule():
    v = os.getenv("SPE_NFC_DIV", "")
    if v not in ("", "OCF"):
        raise ValueError("SPE_NFC_DIV must be OCF or unset")
    return v


def operating_cash(result):
    """NFC cash receipts less cash payments of the settled year, without dividends, capital goods and loan principal."""
    total = []
    for rows in (result["ledger"], result["repayments"]):
        for _, payer, payee, item, *rest in rows:
            paid = rest[-1]
            if payer == payee:
                continue
            if payee == "NFC":
                total.append(paid)
            elif payer == "NFC" and item != DIVIDEND and not item.startswith("capex_purchase"):
                total.append(-paid)
    return math.fsum(total)
