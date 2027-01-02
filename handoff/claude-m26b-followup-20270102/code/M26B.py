"""M-26b research switch (default OFF, not adopted): connect part of the government outlay that has no identified payee.

SPE_M26B_LINK = comma list of
  SAIDX        social-assistance cash is sized by its share of the fiscal book line it comes from (central+local
               other_benefits less the F rebate) instead of by nominal GDP.  Payee HH, cash benefit.
  CAPXFER      capital transfers (share of central+local other_expense) to NFC/FIN/HH/NPISH.  The paying side and nature
               are observed; the split between receiving sectors is a proxy (FY2024 capital-transfer receipts).
  LAND         net acquisition of non-produced assets (other_nonfinancial, positive part) paid to the net land sellers
               (proxy: FY2024 net land sales of HH, NPISH, FIN).  Asset exchange, not income.
  EMPREL       diagnostic only: employment-related cash benefits of government employees paid to HH.  Risk of double
               counting the imputed part already inside private wages.
  CAPXFER_NFC  sensitivity: as CAPXFER but all to NFC (excludes CAPXFER).
Nothing here adds an order, a price or a GDP item.  Total government claims are unchanged: each leg is carved out of the
UNID payment.  HH / NPISH / FIN capital-account receipts are kept out of the operating-cash gap (not income).
"""
import math
import os

ITEMS = ("SAIDX", "CAPXFER", "LAND", "EMPREL", "CAPXFER_NFC")
# fiscal 2024, central + local, trillion yen (SNA GFS workbook rows 99..137)
SA_CASH, SA_KIND, EMP = 10.1607, 4.1191, 2.1552
SUBSIDY, ABROAD_F, ABROAD_I, RENT, CURRENT, CAPITAL, INSURANCE = 7.0667, .2459, .5, .4275, 10.7458, 4.3438, .0201
OB = SA_CASH + SA_KIND + EMP
OE = SUBSIDY + ABROAD_F + ABROAD_I + RENT + CURRENT + CAPITAL + INSURANCE
# fiscal 2024 capital accounts (receipts of capital transfers; net land sales)
CAP_RECEIVED = dict(NFC=4.531, FIN=.6973, HH=.9766, NPISH=.0195)
LAND_SOLD = dict(HH=7.5754, FIN=.3198, NPISH=.4643)
CAP_NAME = dict(NFC="m26b_capital_transfer_nfc", FIN="m26b_capacct_transfer_fin", HH="m26b_capacct_transfer_hh",
                NPISH="m26b_capacct_transfer_npish")
EXCLUDED_FROM_GAP = "m26b_capacct_"
SOCIAL = "gov_social_assistance_cash_identified"
PENDING = {}


def links():
    raw = os.getenv("SPE_M26B_LINK", "")
    parts = tuple(p for p in raw.split(",") if p)
    if any(p not in ITEMS for p in parts) or ("CAPXFER" in parts and "CAPXFER_NFC" in parts):
        raise ValueError("SPE_M26B_LINK: " + raw)
    return parts


def put(year, rules, rebate):
    external = [v for key, v in rules.items() if key != "SOCIAL_SECURITY"]
    PENDING[year] = dict(
        ob=math.fsum(v["other_benefits"] for v in external) - rebate,
        oe=math.fsum(v["other_expense"] for v in external),
        onf=math.fsum(max(v["other_nonfinancial"], 0.) for v in external))


def wrap(identify):
    """identify(year, amount) is the existing partial identification; returns the same kind of function."""
    chosen = links()
    if not chosen:
        return identify

    def identify_more(year, amount):
        parts = identify(year, amount)
        if year not in PENDING:
            return parts
        base = PENDING[year]
        if "SAIDX" in chosen:
            parts = [p for p in parts if p[1] != SOCIAL]
            parts.append(("HH", SOCIAL, base["ob"] * SA_CASH / OB))
        if "CAPXFER" in chosen or "CAPXFER_NFC" in chosen:
            total = base["oe"] * CAPITAL / OE
            if "CAPXFER_NFC" in chosen:
                parts.append(("NFC", CAP_NAME["NFC"], total))
            else:
                whole = math.fsum(CAP_RECEIVED.values())
                parts.extend((s, CAP_NAME[s], total * v / whole) for s, v in CAP_RECEIVED.items())
        if "LAND" in chosen:
            whole = math.fsum(LAND_SOLD.values())
            parts.extend((s, "m26b_capacct_land_" + s.lower(), base["onf"] * v / whole) for s, v in LAND_SOLD.items())
        if "EMPREL" in chosen:
            parts.append(("HH", "m26b_employment_related_benefit_cash", base["ob"] * EMP / OB))
        parts = [p for p in parts if p[2] > 0]
        if math.fsum(p[2] for p in parts) > amount + 1e-9:
            raise ValueError(("M26B legs exceed the unidentified outlay", year, amount, parts))
        return parts

    return identify_more
