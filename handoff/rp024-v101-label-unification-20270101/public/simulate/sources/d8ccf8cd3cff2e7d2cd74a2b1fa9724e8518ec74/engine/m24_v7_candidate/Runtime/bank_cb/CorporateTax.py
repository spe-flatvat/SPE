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


# M24ag (default OFF): N3 formal text 4.1 "corporate income 20 %".  The mapping from that statutory rate to this effective
# rate on SNA entrepreneurial income is NOT established; these two values bracket it and are declared sensitivities.
# M24aq (ruling 04): 20 % read as the national statutory rate with local taxes on top, converted with the same standard rates
# that give 29.74 % at the current 23.2 % (local corporate 10.3 %, inhabitant 7.0 %, enterprise incl. special 3.6 %).
STAT_NATIONAL_EFFECTIVE = (20. * (1 + .103 + .07) + 3.6) / 1.036
N3_RATES = {"DIRECT20": .20, "STAT_RATIO": .218 * 20. / 29.74, "STAT_NATIONAL": .218 * STAT_NATIONAL_EFFECTIVE / 29.74}


def effective_rate():
    v = os.getenv("SPE_N3_CORP_RATE", "")
    if not v:
        return COMMON_RATE
    if v not in N3_RATES or os.getenv("SPE_NATIVE_TAX_POLICY") != "N3" or MODE != "COMMON":
        raise ValueError("SPE_N3_CORP_RATE applies to the N3 route with the common corporate mechanism only")
    return N3_RATES[v]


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
        common = effective_rate()
        local = max(0., profit) * common * (1. - central_share)
        rate = common * central_share if MODE == "COMMON" else F_RATE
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
