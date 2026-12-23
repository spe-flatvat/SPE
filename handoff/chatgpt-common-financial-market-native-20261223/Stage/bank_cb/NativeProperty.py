"""Native settlement adapter for the fixed Claude property-income contract."""
from collections import defaultdict
import os
from functools import lru_cache

from AssetIncome import external_table
from ext_income import Params, new_state
from ext_income_api import external_property_income

HOLDER_SHARE = 0.78023532  # BOJ 2026Q1 outward direct investment proxy
LOW_ASSET = 0.92548936
LOW_LIABILITY = 0.93507117
MODES = {
    "CAP": (True, False, False),
    "HOLDER": (False, True, False),
    "JOINT": (True, True, False),
    "LOW": (True, True, True),
}


@lru_cache(maxsize=1)
def settings(mode):
    cap, holder, low = MODES[mode]
    return holder, Params(
        cap_mode="none" if cap else "work",
        equity_yield_scale_asset=LOW_ASSET if low else 1.0,
        equity_yield_scale_liab=LOW_LIABILITY if low else 1.0,
    )


def form_claims(claims, opened, year, os_total, profit, mode):
    holder, params = settings(mode)
    table = external_table(os.environ["SPE_ASSET_TABLE"])
    state = opened.get("claude_income") or new_state(table)
    # The API accepts unique keys. Preserve all other pre-existing claim totals.
    totals = defaultdict(float)
    for p, q, label, amount in claims:
        if label != "property_income_external_direct_reinvested":
            totals[p, q, label] += amount
    claims = [(*key, value) for key, value in totals.items()]
    shares = {"NFC": HOLDER_SHARE} if holder and year > 2026 else None
    next_state, cash, noncash, records, attribution = external_property_income(
        state, year, claims, params if year > 2026 else Params(),
        os_total, profit, table, shares,
    )
    # 2026 opening allocation changes ownership classification only.
    stock_open = opened.get("claude_holder", state["equity_asset"] * HOLDER_SHARE if holder else 0.)
    addition = attribution["equity_assets"].get("NFC", 0.)
    stock_close = stock_open + addition
    equity = [
        (year, "NFC", "ROW", stock_open, addition, stock_close),
        (year, "CLR_UNIDENTIFIED", "ROW", state["equity_asset"] - stock_open,
         next_state["equity_asset"] - state["equity_asset"] - addition,
         next_state["equity_asset"] - stock_close),
        (year, "ROW", "CLR_UNIDENTIFIED", state["equity_liab"],
         next_state["equity_liab"] - state["equity_liab"], next_state["equity_liab"]),
    ]
    basis = [
        (year, r["payer"], r["payee"], r["item"], r["instrument"],
         r["principal_open"], r["uncapped_total"] / r["principal_open"] if r["principal_open"] else 0.,
         r["accrual"]) for r in records
    ]
    return cash, noncash, basis, equity, next_state, stock_close
