"""M24i: separate the foreign payment for imports from the domestic consumption tax on them.  Default OFF.

SPE_IMPORT_TAX     "" (current engine: the foreign payment is the import share m of TAX-INCLUSIVE household purchases)
                   "SEPARATE": the foreign payment is the ex-tax value m*C/f, where f is the consumer-price factor relative to 2026
                   (the 2026 calibration is unchanged).  Import consumption tax r*(m*C/f), r = basket tax rate at this year's rates,
                   is posted NFC->GOV and credited in full against the domestic return, so total consumption tax is unchanged.
SPE_REAL_FEEDBACK  "" or a comma list of N3_INCOME (N3 review deflates household cash resources by the consumer price) and
                   FIRM_DEMAND (firms' lagged demand level and growth use constant-base-price real GDP).
SPE_IMPORT_AUDIT   "ON": write Import_Tax_Annual.csv and Import_Transactions_Annual.csv (observation only).
Not identified (not modelled): goods/services split, exempt imports, customs duty and freight in the tax base, import content of
government / investment / NPISH / export orders as separately taxed imports, payment timing inside the year.
"""
import csv
import math
import os

# M24j route registry: every import-content payment in the engine other than household market consumption (M24i).
# class SUPPLIER_CREDITABLE: the importer is a domestic taxable supplier whose sale of the good is taxable (or zero-rated export),
#   so import tax is creditable at the importer; it says nothing about the final buyer's own burden on the domestic purchase.
# class UNIDENTIFIED: importer and use not identified (medical / long-term care in kind); never posted.
ROUTES = {"HH_CAPEX": "SUPPLIER_CREDITABLE", "NFC_CAPEX": "SUPPLIER_CREDITABLE", "FIN_CAPEX": "SUPPLIER_CREDITABLE",
          "GOV_CAPEX": "SUPPLIER_CREDITABLE", "NPISH_CAPEX": "SUPPLIER_CREDITABLE", "GOV_SUPPLIES": "SUPPLIER_CREDITABLE",
          "EXPORT_CONTENT": "SUPPLIER_CREDITABLE", "SS_INKIND_MARKET": "UNIDENTIFIED", "SS_INKIND_NONMARKET": "UNIDENTIFIED"}


def npish():
    """SPE_IMPORT_NPISH=ON: NPISH consumption (a fixed multiple of household consumption, so it carries the same tax wedge) is separated too."""
    v = os.getenv("SPE_IMPORT_NPISH", "")
    if v not in ("", "ON"): raise ValueError("SPE_IMPORT_NPISH must be ON or unset")
    if v and mode() != "SEPARATE": raise ValueError("SPE_IMPORT_NPISH needs SPE_IMPORT_TAX=SEPARATE")
    return v == "ON"


def m_consistent():
    """SPE_IMPORT_M_CONSISTENT=ON: when consumption orders are shifted to replacement investment, preserve domestic orders with the
    ex-tax household import and restate GDP imports at the post-shift quantities.  OFF keeps the M24i definition."""
    v = os.getenv("SPE_IMPORT_M_CONSISTENT", "")
    if v not in ("", "ON"): raise ValueError("SPE_IMPORT_M_CONSISTENT must be ON or unset")
    if v and mode() != "SEPARATE": raise ValueError("SPE_IMPORT_M_CONSISTENT needs SPE_IMPORT_TAX=SEPARATE")
    return v == "ON"


def route_shares():
    """Taxable-goods share of each route's import content from SPE_IMPORT_ROUTE_CSV (route,taxable_goods_share,status).
    No share -> the route is a limited STOP and nothing is posted.  No share is built in."""
    path = os.getenv("SPE_IMPORT_ROUTE_CSV", "")
    if not path: return {}
    if mode() != "SEPARATE": raise ValueError("SPE_IMPORT_ROUTE_CSV needs SPE_IMPORT_TAX=SEPARATE")
    out = {}; seen = set()
    for r in csv.DictReader(open(path, encoding="utf-8")):
        k, v, st = r["route"], r["taxable_goods_share"].strip(), r["status"].strip()
        if k not in ROUTES or k in seen: raise ValueError("unknown or repeated route " + k)
        seen.add(k)
        if not v: continue
        x = float(v)
        if ROUTES[k] != "SUPPLIER_CREDITABLE": raise ValueError("no credit rule for route " + k)
        if not 0.0 <= x <= 1.0: raise ValueError("share out of range " + k)
        if st == "TEST_UPPER_BOUND" and os.getenv("SPE_IMPORT_ROUTE_ALLOW_TEST") != "ON": raise ValueError("test shares need SPE_IMPORT_ROUTE_ALLOW_TEST=ON")
        if st not in ("TEST_UPPER_BOUND", "IDENTIFIED"): raise ValueError("share without status " + k)
        out[k] = x
    return out


def route_tax(rate, shares, values):
    """Import tax on the non-price-linked routes: standard rate x taxable share x the route's import value."""
    return math.fsum(rate * shares[k] * values[k] for k in sorted(shares))


COLUMNS = ("year", "policy", "separated", "price_factor", "basket_rate", "household_purchases", "import_share", "foreign_payment_household",
           "ex_tax_import_value", "tax_wedge_in_foreign_payment", "import_tax_assessed", "import_tax_paid", "input_credit", "refund",
           "domestic_tax_assessed", "domestic_tax_paid", "consumption_tax_total", "foreign_payment_all_imports")


def mode():
    v = os.getenv("SPE_IMPORT_TAX", "")
    if v not in ("", "SEPARATE"): raise ValueError("SPE_IMPORT_TAX must be SEPARATE or unset")
    return v


def feedback():
    v = tuple(x for x in os.getenv("SPE_REAL_FEEDBACK", "").split(",") if x)
    if set(v) - {"N3_INCOME", "FIRM_DEMAND"}: raise ValueError("SPE_REAL_FEEDBACK: N3_INCOME and/or FIRM_DEMAND")
    return v


def enabled():
    v = os.getenv("SPE_IMPORT_AUDIT", "")
    if v not in ("", "ON"): raise ValueError("SPE_IMPORT_AUDIT must be ON or unset")
    return v == "ON"


def basket_rate(factor, food_share):
    """Effective tax rate on the ex-tax basket at this year's rates (2026: 10% / 8% with the food share)."""
    return (1.0 + (1.0 - food_share) * 0.10 + food_share * 0.08) * factor - 1.0


def split(total_tax, import_value, rate, extra=0.0):
    """(import tax, input credit, domestic net tax, refund).  Credit offsets liability; it never creates cash."""
    it = rate * import_value
    if extra: it += extra
    if it < 0: raise ValueError("negative import tax")
    credit = min(it, max(total_tax, 0.0))
    return it, credit, total_tax - credit, it - credit


def records(year, policy, factor, food_share, purchases, share, ledger):
    lines = [x for x in ledger if x[0] == year]
    s = lambda f, k: math.fsum(x[k] for x in lines if f(x))
    hh_row = lambda x: x[1] == "HH" and x[2] == "ROW" and x[3] == "consumption_incl_vat_import_content"
    imp = lambda x: x[3] == "import_consumption_tax"
    dom = lambda x: x[3] == "consumption_tax"
    ref = lambda x: x[3] == "consumption_tax_refund"
    sep = mode() == "SEPARATE"
    paid_hh = s(hh_row, 4); ex = share * purchases / factor; itax = s(imp, 4)
    total = itax + s(dom, 4) - s(ref, 4)
    row = dict(year=year, policy=policy, separated=int(sep), price_factor=factor, basket_rate=basket_rate(factor, food_share), household_purchases=purchases,
               import_share=share, foreign_payment_household=paid_hh, ex_tax_import_value=ex, tax_wedge_in_foreign_payment=paid_hh - ex,
               import_tax_assessed=itax, import_tax_paid=s(imp, 5), input_credit=itax - s(ref, 4), refund=s(ref, 4), domestic_tax_assessed=s(dom, 4),
               domestic_tax_paid=s(dom, 5), consumption_tax_total=total, foreign_payment_all_imports=s(lambda x: x[2] == "ROW" and "import_content" in x[3], 4))
    keep = [dict(year=year, payer=x[1], payee=x[2], item=x[3], accrued=x[4], paid=x[5], unpaid=x[4] - x[5]) for x in lines
            if "import_content" in x[3] or x[3] in ("import_consumption_tax", "consumption_tax", "consumption_tax_refund") or (x[2] == "NFC" and x[1] == "HH" and x[3].startswith(("consumption", "patient_charge")))]
    return row, keep
