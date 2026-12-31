"""Post-M24 C2 (default OFF).  Which assets the bank liquidity screen counts, and two optional limits on government purchases.

SPE_BANK_LIQ_BASIS=HQLA      liquid assets = reserve proxy + government bonds held by the BANK sector at the opening
                             (Basel LCR Level 1, no haircut), less encumbrance.  The required ratio itself is unchanged.
SPE_BANK_GOV_SCREEN=RESERVE  control: government purchases stay limited to what the reserve-only screen would allow
SPE_BANK_IRR_LIMIT=<years>   sensitivity: bank-held government bonds x duration x 1% <= 20% of capital (domestic standard
                             of the banking-book interest rate risk test); limits new voluntary government purchases
"""
import math
import os


def hqla_on():
    v = os.getenv("SPE_BANK_LIQ_BASIS", "")
    if v not in ("", "HQLA"):
        raise ValueError("SPE_BANK_LIQ_BASIS must be HQLA or unset")
    return bool(v)


def gov_screen_reserve():
    v = os.getenv("SPE_BANK_GOV_SCREEN", "")
    if v not in ("", "RESERVE") or (v and not hqla_on()):
        raise ValueError("SPE_BANK_GOV_SCREEN=RESERVE needs SPE_BANK_LIQ_BASIS=HQLA")
    return bool(v)


def irr_duration():
    v = os.getenv("SPE_BANK_IRR_LIMIT", "")
    if not v:
        return None
    d = float(v)
    if not (math.isfinite(d) and 0 < d <= 30):
        raise ValueError("SPE_BANK_IRR_LIMIT is a duration in years")
    return d
