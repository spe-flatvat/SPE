"""Controlled Enterprise bridge tests for sign, cash and recipient lineage."""
import csv
import os
import sys
from math import fsum, isclose
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, sys.argv[1])
import Enterprise as enterprise

results = []
basis = {"NFC": (175., 0., 0.), "FIN": (0., 0., 0.)}
claims = [("NFC", "CLR", "property_income_paid", 125.),
          ("CLR", "HH", "property_income_received", 45.),
          ("CLR", "FIN", "property_income_received", 15.),
          ("CLR", "ROW", "property_income_received", 22.),
          ("CLR", "HH", "other_current_transfers", 12.)]


def check(case, measure, got, expected):
    results.append((case, measure, got, expected, isclose(got, expected, abs_tol=1e-9)))


def accrued(plan, active):
    with patch.dict(os.environ, SPE_DIV_SYMMETRIC=active):
        return enterprise.accrue(2040, claims, basis, "DIV", (), nfc_plan=plan, passed={})


def nfc(prepared):
    return next(profile for sector, _, profile in prepared if sector == "NFC")


with patch.object(enterprise, "shares", return_value={"NFC": .4, "FIN": .4}):
    _, disabled, _ = accrued(None, "")
    _, enabled, _ = accrued(None, "ON")
    for metric in ("dividends_declared", "entrepreneurial_profit", "retention_accrual"):
        check("endogenous_unchanged", metric, nfc(enabled)[metric], nfc(disabled)[metric])
    for declared in (25., 50., 85.):
        out, p, _ = accrued(declared, "ON")
        delta = declared - 50.
        for sector, original, share in (("HH", 45., .75), ("FIN", 15., .25), ("ROW", 22., 0.)):
            received = fsum(amount for payer, payee, item, amount in out
                            if payer == "CLR" and payee == sector and item == "property_income_received")
            check(declared, sector, received, original + share * delta)
        dividend = fsum(amount for payer, _, item, amount in out
                        if payer == "NFC" and item == enterprise.KEY)
        check(declared, "booked", dividend, declared)
        for fraction in (0., .4, 1.):
            paid = declared * fraction
            result = {"ledger": [(2040, "NFC", "CLR", enterprise.KEY, declared, paid)], "repayments": []}
            close = {"dep": {}, "arrears": [{"payer": "NFC", "item": enterprise.KEY, "out": declared - paid}]}
            row = next(row for row in enterprise.close(2040, p, result, {"dep": {}}, close) if row[1] == "NFC")
            data = dict(zip(enterprise.SCHEMA.split(), row))
            check(declared, f"paid_fraction_{fraction}", data["explicit_dividend_paid"], paid)
            check(declared, f"arrears_fraction_{fraction}", data["explicit_dividend_close"], declared - paid)

with Path(sys.argv[2]).open("w", newline="") as handle:
    writer = csv.writer(handle)
    writer.writerow(("case", "measure", "observed", "expected", "pass"))
    writer.writerows(results)
if not all(row[-1] for row in results):
    raise SystemExit(1)
