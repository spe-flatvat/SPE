"""SPE M-26h research switches for price formation (not part of the formal engine).  Every switch unset = the base
formulas, bit for bit.  Both need SPE_STRUCT_PRICE (the research price path).

  SPE_M26H_WAGEEXP=1   the wage contract expects last year's domestic inflation instead of a fixed 2 percent
                       (from 2028; 2027 has no simulated previous year).  Only the wage reset factor changes; the
                       funding price factor and the contract price stay on the fixed 2 percent.
  SPE_M26H_SLACK=<k>   price response to unused capacity: -k * min(0.2, 1 - lagged utilisation) instead of -0.03 * ...
                       (k equal to SPE_STRUCT_PRICE makes the response to demand symmetric).
"""
import math
import os


def wage_expectation():
    v = os.getenv("SPE_M26H_WAGEEXP", "")
    if v not in ("", "1"):
        raise ValueError("SPE_M26H_WAGEEXP must be 1 or unset")
    return v == "1"


def slack():
    v = os.getenv("SPE_M26H_SLACK", "")
    if not v:
        return None
    k = float(v)
    if not 0.0 <= k <= 0.5:
        raise ValueError("SPE_M26H_SLACK out of range")
    return k


def active():
    return wage_expectation() or slack() is not None


def idle(base_term, utilisation):
    k = slack()
    return base_term if k is None else -k * min(.20, max(0.0, 1.0 - utilisation))


def wage_contract(year, previous_price, previous_log_inflation, contract_price):
    if wage_expectation() and year >= 2028:
        return previous_price * math.exp(previous_log_inflation)
    return contract_price
