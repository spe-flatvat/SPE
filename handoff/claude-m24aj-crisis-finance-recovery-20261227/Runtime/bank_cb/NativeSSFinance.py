"""M24r social insurance finance connections.  All default OFF, none adopted.

SPE_SS_STATE_LINK=ON        public (national + local) transfer to the funds keeps its anchor ratio to fund benefits/provision
                            instead of following prices only.  National / local parts by the FY2024 MHLW public-funding mix.
                            The payer is the general government: the existing frame and cash constraint apply to it.
SPE_SS_PREMIUM_BALANCE=MED_LTC  medical and care premiums are revised each year for last year's accrual gap of that scheme
                            (revision rule; pensions have a statutory fixed rate and are not revised).  Never below the base premium.
SPE_SS_BENEFIT_LINK=FUNCTION    the ledger keeps total fund benefits but splits cash / market in-kind / provision, and the
                            PEN:OTH and MED:LTC parts, by the growth of the fiscal rows' own function components
                            (anchor shares otherwise stay fixed for 30 years).
SPE_SS_NONMARKET_ALLOC=ADMIN    sensitivity: non-market in-kind provision split by FY2024 administration cost, not 100% to OTH.
"""
import os
from math import fsum
import pandas as pd

SCHEMES = ("PEN", "MED", "LTC", "OTH")
BENEFIT_FIELDS = ("pension", "medical", "care", "other_benefits", "payroll", "supplies")
CONTRIBUTIONS = ("household_contribution", "employer_contribution", "imputed_contribution_unclassified_payer")


def _switch(name, value):
    v = os.getenv(name, "")
    if v not in ("", value):
        raise ValueError(f"{name} must be {value} or unset")
    return v == value


def state_link(): return _switch("SPE_SS_STATE_LINK", "ON")
def premium_balance(): return _switch("SPE_SS_PREMIUM_BALANCE", "MED_LTC")
def nonmarket_admin(): return _switch("SPE_SS_NONMARKET_ALLOC", "ADMIN")
def benefit_link_on(): return _switch("SPE_SS_BENEFIT_LINK", "FUNCTION")
def enabled(): return state_link() or premium_balance() or nonmarket_admin() or benefit_link_on()


class Basis:
    """Official FY2024 by-scheme cells already used for the fund allocation shares."""
    def __init__(self, root, shares):
        t = pd.read_csv(root / "Data/SS_Scheme_Function_FY2024_trn.csv", index_col=0)
        public = {s: float(shares.loc[s, "public_share"]) for s in SCHEMES}
        national = {s: float(t.loc[s, "state"] / (t.loc[s, "state"] + t.loc[s, "oth_pub"])) for s in SCHEMES}
        self.national_share = fsum(public[s] * national[s] for s in SCHEMES)
        total = fsum(float(t.loc[s, "admin"]) for s in SCHEMES)
        self.admin_share = {s: float(t.loc[s, "admin"]) / total for s in SCHEMES}


def apply_state_link(rules, anchor, price_index, national_share):
    """Add the benefit-linked part of the public transfer, symmetric between payer and the funds."""
    now = fsum(rules["SOCIAL_SECURITY"][f] for f in BENEFIT_FIELDS)
    base = fsum(float(anchor.loc["SOCIAL_SECURITY"][f]) for f in BENEFIT_FIELDS)
    extra = float(anchor.loc["SOCIAL_SECURITY", "transfer_in"]) * (now / base - price_index)
    rules["SOCIAL_SECURITY"]["transfer_in"] += extra
    rules["CENTRAL"]["transfer_out"] += extra * national_share
    rules["LOCAL"]["transfer_out"] += extra * (1. - national_share)
    return dict(benefit_index=now / base, price_index=price_index, transfer_extra=extra,
                transfer_extra_national=extra * national_share, transfer_extra_local=extra * (1. - national_share))


def premium_quote(year, previous_ledger, previous_addon):
    """addon_t = max(0, addon_{t-1} + (accrued outlays - accrued receipts)_{t-1}) for MED and LTC."""
    out = {}
    for s in ("MED", "LTC"):
        name = "SS_" + s
        paid_out = fsum(a for _, p, q, _, a, _ in previous_ledger if p == name)
        received = fsum(a for _, p, q, _, a, _ in previous_ledger if q == name)
        out[s] = max(0., previous_addon.get(s, 0.) + paid_out - received)
    return out


def benefit_link(rules, anchor, shares, cash_share, mk_share):
    """Anchor shares re-weighted by function growth; total ledger benefits are unchanged."""
    now = lambda *f: fsum(rules["SOCIAL_SECURITY"][x] for x in f)
    base = lambda *f: fsum(float(anchor.loc["SOCIAL_SECURITY"][x]) for x in f)
    g = lambda *f: now(*f) / base(*f)
    cash = {"PEN": float(shares.loc["PEN", "cash_benefit_share"]) * g("pension"),
            "OTH": float(shares.loc["OTH", "cash_benefit_share"]) * g("other_benefits")}
    market = {"MED": float(shares.loc["MED", "inkind_market_share"]) * g("medical"),
              "LTC": float(shares.loc["LTC", "inkind_market_share"]) * g("care")}
    w_cash = cash_share * fsum(cash.values())
    w_market = (1. - cash_share) * mk_share * fsum(market.values())
    w_provision = (1. - cash_share) * (1. - mk_share) * g("payroll", "supplies")
    new_cash = w_cash / (w_cash + w_market + w_provision)
    new_market = w_market / (w_market + w_provision)
    items = dict(cash={k: v / fsum(cash.values()) for k, v in cash.items()},
                 market={k: v / fsum(market.values()) for k, v in market.items()})
    return new_cash, new_market, items


def split_claims(claims, shares, fun, addon=None, nonmarket=None, items=None, state_addon=None, cash_addon=None):
    """Pre-split only the claims whose fund shares differ from the fixed table; totals are unchanged."""
    out = []
    # M24t: a change in the public share that belongs to named schemes is not spread over all schemes
    state_total = fsum(a for _, q, item, a in claims if q == "SS" and item == "gov_to_ss_transfer") if state_addon else 0.
    state_extra = fsum(state_addon.values()) if state_addon else 0.
    total = fsum(a for _, q, item, a in claims if q == "SS" and item in CONTRIBUTIONS)
    extra = fsum(addon.values()) if addon else 0.
    # M24u: named changes in household / employer premiums go to named schemes; the rest keeps the fixed shares
    paid_by = {i: fsum(a for _, q, item, a in claims if q == "SS" and item == i) for i in (cash_addon or {})}
    for p, q, item, amount in claims:
        if extra and q == "SS" and item in CONTRIBUTIONS:
            for key, name in fun.items():
                weight = ((total - extra) * shares.loc[key, "contrib_share"] + addon.get(key, 0.)) / total
                if weight:
                    out.append((p, name, item, amount * weight))
        elif cash_addon and q == "SS" and item in cash_addon:
            change = cash_addon[item]
            moved = fsum(change.values())
            for key, name in fun.items():
                weight = ((paid_by[item] - moved) * shares.loc[key, "contrib_share"] + change.get(key, 0.)) / paid_by[item]
                if weight < 0.:
                    raise ValueError("targeted premium share is negative")
                if weight:
                    out.append((p, name, item, amount * weight))
        elif state_addon and q == "SS" and item == "gov_to_ss_transfer":
            for key, name in fun.items():
                weight = ((state_total - state_extra) * shares.loc[key, "public_share"] + state_addon.get(key, 0.)) / state_total
                if weight < 0.:
                    raise ValueError("targeted public share is negative")
                if weight:
                    out.append((p, name, item, amount * weight))
        elif items and p == "SS" and (item == "ss_cash_benefits" or item.startswith("ss_inkind_market")):
            weights = items["cash" if item == "ss_cash_benefits" else "market"]
            for key, weight in weights.items():
                out.append((fun[key], q, item, amount * weight))
        elif nonmarket and p == "SS" and item.startswith("ss_inkind_nonmarket"):
            for key, name in fun.items():
                if nonmarket[key]:
                    out.append((name, q, item, amount * nonmarket[key]))
        else:
            out.append((p, q, item, amount))
    return out
