"""M-26b follow-up research switch (default OFF, not adopted): net the two UNID sides of government current transfers.

SPE_M26BF_NETCUR=1

Fiscal 2024 SNA: general government pays 11.4727 and receives 2.9115 trillion yen of other current transfers (excluding
transfers inside government).  NativeClearing already sends the NET 8.5612 from GOV to the clearing account, so the
receipts are already taken into account there.  The runs nevertheless book them again as UNID -> GOV (fines, insurance
claims, the current part of "other transfers"), while the matching gross outlay stays inside GOV -> UNID.  Both legs pass
through UNID.  This switch removes the same amount from both.  No payer or payee is newly assigned, and no net position of
any sector changes by construction.  The capital-transfer part of "other transfers", sales and the unclassified revenue
are NOT touched (payer not identified).
"""
import math
import os

OTHER = ("UNID", "GOV", "government_other_transfer_unidentified_payer")
FULL = (("UNID", "GOV", "government_fines_unidentified_payer"), ("UNID", "GOV", "government_insurance_unidentified_payer"))
OUTLAY = ("GOV", "UNID", "gov_other_outlay_not_purchase_unidentified_payee")
CURRENT_SHARE = 2744.3 / 3986.9     # SNA GFS fiscal 2024, rows 1441 / 144, general government


def on():
    value = os.getenv("SPE_M26BF_NETCUR", "")
    if value not in ("", "1"):
        raise ValueError("SPE_M26BF_NETCUR: " + value)
    return bool(value)


def net(year, claims):
    if not on() or year <= 2026:
        return claims
    share = {OTHER: CURRENT_SHARE, FULL[0]: 1., FULL[1]: 1.}
    removed = math.fsum(a * share[p, q, i] for p, q, i, a in claims if (p, q, i) in share)
    outlay = math.fsum(a for p, q, i, a in claims if (p, q, i) == OUTLAY)
    if removed > outlay:
        raise ValueError(("M26BF receipts exceed the unidentified outlay", year, removed, outlay))
    out = []
    for p, q, i, a in claims:
        if (p, q, i) in share:
            a = a * (1. - share[p, q, i])
        elif (p, q, i) == OUTLAY:
            a = a * (1. - removed / outlay)
        if a > 0.:
            out.append((p, q, i, a))
    return out
