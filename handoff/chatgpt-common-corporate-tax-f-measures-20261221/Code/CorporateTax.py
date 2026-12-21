"""Scoped corporate income tax diagnostic using native profit and deliveries."""
import os

from corp_f import balance, corporate_year

SECTORS = ("NFC", "FIN")
MODE = os.getenv("SPE_CORPORATE_DIAGNOSTIC", "")
CASES = {"COMMON", "RATE", "TAX", "INCOME", "HYPER", "BOTH"}
if MODE and MODE not in CASES:
    raise ValueError(MODE)

COMMON_RATE = .218  # FY2024 SNA income taxes / entrepreneurial income, rounded
F_RATE = .23
LIFE = 10
ACCELERATION = .5
ELIGIBLE_SHARE = .5


def profile(year, profits, invoices, opening, central_share):
    """Return trial-only cohort state and four sector-by-jurisdiction targets."""
    result = {}
    for sector in SECTORS:
        profit = profits[sector]
        prior = opening.get(sector, {})
        cohorts = dict(prior.get("cohorts", {}))
        hyper = MODE in {"HYPER", "BOTH"}
        delivered = sum(row["delivered"] for row in invoices if row["payer"] == sector
                        and row["item"].startswith("capex_purchase"))
        if hyper:
            cohorts[year] = ELIGIBLE_SHARE * delivered
        carry = prior.get("carry_out", 0.)
        local = max(0., profit) * COMMON_RATE * (1. - central_share)
        rate = COMMON_RATE * central_share if MODE == "COMMON" else F_RATE
        base_tax = max(0., profit) * rate
        kind = "INCOME" if MODE == "INCOME" else "TAX"
        surcharge_rate = (.01 if kind == "INCOME" else .10) * min(1., (year - 2026) / 9)
        terms = corporate_year(
            base_tax, profit, rate, cohorts, year, LIFE, ACCELERATION, kind, surcharge_rate,
            None, carry, MODE in {"TAX", "INCOME", "BOTH"}, hyper)
        result[sector] = dict(terms, cohorts=cohorts, carry_in=carry, profit_proxy=profit,
                              taxable_proxy=max(0., profit) - terms["used"],
                              capex_delivered=delivered, eligible_proxy=cohorts.get(year, 0.),
                              central=terms["tax_total"], local=local,
                              standard_balance=balance(cohorts, year, LIFE, "SL"),
                              accelerated_balance=balance(cohorts, year, LIFE, "ACC", ACCELERATION))
    return result


def controls(profile):
    return [profile[sector][scope] for sector in SECTORS for scope in ("central", "local")]
