"""M-25f follow-up (m25-i042): the cash costs of owner-occupied dwelling services.

The imputed rent already deducts intermediate inputs and taxes on production before the owner's operating
surplus, but no household cash paid them: the aggregate producer (NFC) bore the taxes and the financial
sector's surplus, and repairs had no buyer.  SPE_M25F_OWNER_COST (default unset = unchanged):
  CONNECT   households pay them to the aggregate producer as current operating payments.
  FLOWONLY  sensitivity: same cash flows, but the consumption rule keeps its income before these costs.
  NOFISIM   sensitivity: CONNECT without the financial service charge on owner mortgages.
Nothing is added to imputed rent, consumption, income, saving or GDP; depreciation stays non-cash.
"""
import os

# FY2024, JPY trillion: 2024ffm1n AF15 (imputed rent), 2024i5 AF26 (owner operating surplus, gross),
# 2024i5 AF46 (owner interest before FISIM) and AF14 (owner interest as property income)
RENT = 58.4627
OWNER_OS_GROSS = 51.0551
INTEREST_BEFORE_FISIM = 5.2220
INTEREST_PROPERTY_INCOME = 1.3649
SHARE_ALL = (RENT - OWNER_OS_GROSS) / RENT
SHARE_FISIM = (INTEREST_BEFORE_FISIM - INTEREST_PROPERTY_INCOME) / RENT
SHARE_OTHER = SHARE_ALL - SHARE_FISIM
MODES = ("", "CONNECT", "FLOWONLY", "NOFISIM")


def mode():
    v = os.getenv("SPE_M25F_OWNER_COST", "")
    if v not in MODES:
        raise ValueError(("SPE_M25F_OWNER_COST must be CONNECT, FLOWONLY, NOFISIM or unset", v))
    return v


def costs(owner_service):
    """(financial service charge, repairs, insurance service, taxes on production less subsidies)."""
    if not mode():
        return 0.0, 0.0
    fisim = 0.0 if mode() == "NOFISIM" else SHARE_FISIM * owner_service
    return fisim, SHARE_OTHER * owner_service


def post(pay, owner_service):
    fisim, other = costs(owner_service)
    pay("HH", "NFC", "owner_dwelling_fisim_via_producer", fisim)
    pay("HH", "NFC", "owner_dwelling_repairs_and_taxes_via_producer", other)


def rule_inputs(current, committed, owner_service):
    """FLOWONLY: the rule sees income before the costs; the same sum is a commitment, so resources are unchanged."""
    if mode() != "FLOWONLY":
        return current, committed
    x = sum(costs(owner_service))
    return current + x, committed + x


def accounts(row):
    fisim, other = costs(row.get("owner_service", 0.0))   # the 2026 anchor year is unchanged
    row.update(M25H_owner_cost_fisim=fisim, M25H_owner_cost_other=other, M25H_owner_cost=fisim + other)
