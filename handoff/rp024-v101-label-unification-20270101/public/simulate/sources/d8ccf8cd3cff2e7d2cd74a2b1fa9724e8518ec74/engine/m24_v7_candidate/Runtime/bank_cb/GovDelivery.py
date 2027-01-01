"""Post-M24 improvement candidate A-2 (default OFF, not adopted): what suppliers actually deliver to a government that does not pay.

SPE_GOV_DELIVERY=SUPPLIER_CREDIT   purchases of goods, services and capital by the government and the social-security funds are
                                   delivered only up to what the supplier expects to be paid in the year plus a finite trade credit.
SPE_GOV_SUPPLIER_CREDIT=<years>    trade-credit limit as a share of one year's orders (assumption, default 0.25).
Only information of the previous accepted year and the opening unpaid stock is used.  Delivered amounts stay on an accrual basis;
undelivered amounts are not ordered, not produced, not accrued and not paid.  Wages, transfers, subsidies and interest are not
deliveries and are left unchanged.  The rule is common to all policies and reads no policy name.
"""
import math
import os

PURCHASES = ("capex_purchase", "gov_supplies_via_producer_aggregate", "ss_inkind_market_purchases",
             "ss_inkind_nonmarket_provision_via_producer_aggregate")
GROUPS = dict(gov=("GOV",), ss=("SS", "SS_PEN", "SS_MED", "SS_LTC", "SS_OTH"))


def on():
    v = os.getenv("SPE_GOV_DELIVERY", "")
    if v not in ("", "SUPPLIER_CREDIT"):
        raise ValueError("SPE_GOV_DELIVERY must be SUPPLIER_CREDIT or unset")
    return bool(v)


def limit():
    k = float(os.getenv("SPE_GOV_SUPPLIER_CREDIT", "") or .25)
    if not (math.isfinite(k) and 0. <= k <= 2.):
        raise ValueError("SPE_GOV_SUPPLIER_CREDIT out of range")
    return k


def purchase(item):
    return item.removesuffix("_import_content") in PURCHASES


def ratios(year, ledger, arrears):
    """ledger: previous year's (year, payer, payee, item, accrued, paid); arrears: opening claims with payer, item, out."""
    out, kappa = dict(year=year), limit()
    out["supplier_credit_years"] = kappa
    for name, payers in GROUPS.items():
        lines = [r for r in ledger if r[1] in payers and purchase(r[3])]
        order = math.fsum(r[4] for r in lines)
        paid = math.fsum(r[5] for r in lines)
        unpaid = math.fsum(x["out"] for x in arrears if x["payer"] in payers and purchase(x["item"]))
        if order <= 1e-9:
            share, phi = 1., 1.
        else:
            share = min(1., max(0., paid / order))
            phi = min(1., share + max(0., kappa - unpaid / order))
        out.update({name + "_prior_orders": order, name + "_prior_paid_share": share,
                    name + "_opening_unpaid_purchases": unpaid, name + "_delivery_ratio": phi})
    return out


def apply(rules, ratio):
    """Scale the purchase items of the fiscal rows in place; return the planned amounts that are not ordered."""
    cut = dict(cut_supplies=0., cut_capital=0., cut_inkind=0.)
    for scope, v in rules.items():
        social = scope == "SOCIAL_SECURITY"
        phi = ratio["ss_delivery_ratio" if social else "gov_delivery_ratio"]
        if phi >= 1.:
            continue
        if v["supplies"] > 0:
            cut["cut_supplies"] += (1. - phi) * v["supplies"]
            v["supplies"] *= phi
        gross = v["depreciation"] + v["net_fixed_capital"]
        if gross > 0:
            cut["cut_capital"] += (1. - phi) * gross
            v["net_fixed_capital"] = phi * gross - v["depreciation"]
        if social:
            for key in ("medical", "care"):
                if v[key] > 0:
                    cut["cut_inkind"] += (1. - phi) * v[key]
                    v[key] *= phi
    return cut
