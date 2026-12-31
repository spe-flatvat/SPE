"""Feed identified household income and N3 diagnosis into the native tax claim."""
import os
from math import fsum

import pandas as pd

from n3_tax import INCOME_LINES, personal_base, n3_income_tax, phase

SOURCES = {
    "wages": {"wage", "government_cash_wage"},
    "interest_received": {"direct_deposit_interest", "gg_interest_direct_holder"},
    "dividends": {"dividends_received", "direct_dividend"},
    "mixed_income": {"mixed_income"},
    "realised_gains": {"realised_capital_gain"},
    "rent_received": {"cash_rental_income"},
}
MODES = {"COMMON", "LABOR", "FIN", "BOTH", "HALF", "COEXIST"}


def income_sources(result, row):
    """Only current accruals with a named household counterparty qualify."""
    items = {name: None for name in SOURCES}
    for name, labels in SOURCES.items():
        amounts = [a for _, _, receiver, label, a, _ in result["ledger"]
                   if receiver == "HH" and label in labels]
        if amounts:
            items[name] = fsum(amounts)
    items["owner_occupied_surplus"] = row.get("owner_os")
    return items


# M24ah (default OFF): identify mixed income and dividends for the N3 lines only.  The common (existing-tax) base and the
# displaced amount are unchanged, so SQ / F and the replaced existing tax are not touched.
def extra_lines():
    v = os.getenv("SPE_N3_INCOME_LINES", "")
    if not v:
        return ()
    if v not in ("MIXED", "DIVIDEND", "MIXED,DIVIDEND"):
        raise ValueError("SPE_N3_INCOME_LINES must be MIXED, DIVIDEND, MIXED,DIVIDEND or unset")
    return tuple(v.split(","))


def dividend_share(statistics):
    """SNA household property income received: dividends / total (FY2024, held constant: a declared assumption)."""
    t = pd.read_csv(statistics / "2024i5_jp.csv")
    def read(cell):
        r = t[t.cell.eq(cell) & t.sheet.eq("年度（１）") & t.period_basis.eq("FY")]
        if len(r) != 1:
            raise ValueError(cell)
        return float(r.iloc[0].value)
    return read("AF36") / read("AF34")


def extra_income(result, row, lines, share):
    out = {}
    if "MIXED" in lines:   # net mixed income = household operating surplus and mixed income less own-account housing
        out["mixed_income"] = max(0., row["os_hh"] - row["owner_os"])
    if "DIVIDEND" in lines:
        total = fsum(a for _, _, receiver, label, a, _ in result["ledger"] if receiver == "HH" and label in
                     {"property_income_received", "direct_deposit_interest", "gg_interest_direct_holder"})
        out["dividends"] = max(0., total) * share
    return out


def total_base(items):
    return fsum(max(0., v) for v in personal_base(items)["base"].values())


def profile(year, items, effective, mode, *, addback=0., extra=None):
    if mode not in MODES:
        raise ValueError(mode)
    if extra and mode not in ("BOTH", "HALF"):
        raise ValueError("SPE_N3_INCOME_LINES applies to the N3 replacement modes only")
    basis = personal_base(items)
    common = {line: max(0., value) * effective for line, value in basis["base"].items()}
    selected = {"COMMON": (), "LABOR": ("WAGE","BUSINESS"), "FIN": ("FIN",)}.get(mode, INCOME_LINES)
    coverage = .5 if mode == "HALF" else 1.
    transition = phase(year, 2027, 2032)
    applied = n3_income_tax({**items, **(extra or {})}, transition, coverage, selected)["tax"]
    displaced = fsum(common[line] for line in selected) * transition * coverage if mode != "COEXIST" else 0.
    if not 0. <= addback <= 1. or (addback and mode != "BOTH"):
        raise ValueError("addback requires BOTH and a unit fraction")
    displaced *= 1. - addback
    added = {f"ext_{name}": value for name, value in (extra or {}).items()}
    return dict(**added, **{f"base_{line}":value for line,value in basis["base"].items()},
                **{f"n3_{line}":applied.get(line,0.) for line in INCOME_LINES},
                common=fsum(common.values()), displaced=displaced,
                target=fsum(common.values())-displaced+fsum(applied.values()),
                transition=transition, coverage=coverage, effective=effective)


def settlement(result):
    current = [r for r in result["ledger"] if r[1:4] == ("HH","GOV","income_tax")]
    old = [r[-1] for r in result["repayments"] if r[1:4] == ("HH","GOV","income_tax")]
    accrued = fsum(r[-2] for r in current)
    cash = fsum(r[-1] for r in current)
    return dict(accrued=accrued,cash=cash,unpaid=accrued-cash,old_cash=fsum(old))
