"""M24m: what counts as firm (NFC) investment funds.  Every switch is default OFF (current engine unchanged).
Diagnostic assumptions, not estimates.  The payment order of the cash settlement is not touched.

SPE_INVEST_EXCLUDE  comma list, any of
  RETAINED     leave out of investment funds the current-year bills NFC did not pay (cash that is only there because it is owed)
  NONCASH      leave out receipts that are not cash (external reinvested earnings and other non-cash rows paid to NFC)
  LEGACY_ROOM  no investment funding from the old borrower-limit room, which has no bank approval, loan or deposit behind it
SPE_INVEST_MAINT  floor for replacement (maintenance) orders that does not depend on current funds
  ""        no floor
  DOMESTIC  the domestically produced part (1 - import share of capital goods): own-account supply inside the firm sector,
            which moves no cash out of the sector
  ALL       the whole replacement order (upper bound)
Expansion orders are never protected: they need funds left after replacement.
"""
import math
import os

ITEMS = ("RETAINED", "NONCASH", "LEGACY_ROOM")
# same items the engine leaves out of the NFC cash gap (purchases are cut, not carried into the gap)
PURCHASES = ("capex_purchase", "consumption_incl_vat", "patient_charge_within_consumption")


def excludes():
    v = os.getenv("SPE_INVEST_EXCLUDE", "")
    s = {x for x in v.split(",") if x}
    if s - set(ITEMS):
        raise ValueError("SPE_INVEST_EXCLUDE takes RETAINED, NONCASH, LEGACY_ROOM")
    return s


def maint():
    v = os.getenv("SPE_INVEST_MAINT", "")
    if v not in ("", "DOMESTIC", "ALL"):
        raise ValueError("SPE_INVEST_MAINT must be DOMESTIC, ALL or unset")
    return v


def active():
    """A switch is set and the native credit route is on.  The fixed reference stage of a run (no native credit) stays unchanged."""
    if not (excludes() or maint()):
        return False
    return bool(os.getenv("SPE_NATIVE_FIN"))


def retained(ledger_lines):
    """NFC bills of the year left unpaid; lines are (year, payer, payee, item, accrued, paid)."""
    return math.fsum(a - p for _, payer, _, item, a, p in ledger_lines if payer == "NFC" and not item.startswith(PURCHASES))


def noncash(rows):
    """Net non-cash receipts of NFC; rows are (year, payer, payee, item, amount)."""
    return math.fsum((a if payee == "NFC" else 0.0) - (a if payer == "NFC" else 0.0) for _, payer, payee, _, a in rows)


def funds_gap(gap, result, row):
    """The cash gap the investment funding rule sees."""
    r, n, ex = retained(result["ledger"]), noncash(result["noncash"]), excludes()
    row["INV_cash_gap_ledger"], row["INV_retained_unpaid"], row["INV_noncash_receipts"] = gap, r, n
    return gap - (r if "RETAINED" in ex else 0.0) - (n if "NONCASH" in ex else 0.0)


def room(x):
    return 0.0 if "LEGACY_ROOM" in excludes() else x


def orders(replacement, expansion, funds, import_share):
    """NFC replacement and expansion orders.  Replacement keeps its existing priority."""
    floor = {"": 0.0, "DOMESTIC": 1.0 - import_share, "ALL": 1.0}[maint()] * replacement
    r = min(replacement, max(funds, floor))
    e = min(expansion, max(0.0, funds - r))
    return r, e
