"""M24aa: the common clearing account (CLR) distributes only what named payers owe it.  Both switches are default OFF,
act from 2027 on the common route and read no policy setting.

SPE_CLR_BASIS=MATCHED       Correct the clearing envelope at its sources, using the FY2024 SNA items it was built from
                            (scaled by the same nominal factor k as the envelope):
   REINVEST  reinvested earnings on direct investment are booked as non-cash external income, so the cash legs of the same
             SNA item are removed from the envelope (FIN and NFC, received and paid).
   GG        general government is outside the envelope.  Government interest paid directly to FIN and government interest
             received directly from FIN are removed from FIN's clearing legs; government property income that an
             unidentified payer supplied comes through the clearing account; government's net current transfers go to the
             clearing account out of the outlay that had an unidentified payee (same government outlay).
   RESIDUAL  what is still promised without a payer is removed from the domestic receipts at source (pro rata); what is
             still received without a named recipient stays in CLR, unassigned.
SPE_CLR_BASIS=MATCHED_PASS  sensitivity: the unassigned receipts are passed pro rata to the domestic recipients.
SPE_CLR_PARTS               subset of REINVEST,GG,RESIDUAL (default all), for single-contribution runs.
SPE_CLR_CLAIMS=ORIGINAL     an unpaid clearing outflow stays a claim of the named recipient (by origin year); money CLR
                            later collects on old claims of that origin year goes to those recipients, pro rata, and is not
                            used for the current year's outflows.
"""
import math
import os

DOMESTIC = ("HH", "NFC", "FIN", "NPISH")
# FY2024 SNA, trillion yen (2024i2_jp AF13/AF29, 2024i3_jp AF13/AF33, GG and FIN parameters of the fixed envelope)
FIN_TRANSFER_PAID = 13.6161
REINVEST_RECEIVED = {"NFC": 10.3449, "FIN": 2.7517}
REINVEST_PAID = {"NFC": 1.1036, "FIN": 0.6505}
GG_PROPERTY_PAID, GG_PROPERTY_RECEIVED = 8.5532, 11.9035
GG_TRANSFER_NET = 88.425 - 79.8637
GG_REROUTE = ("government_dividends_unidentified_payer", "government_quasicorporate_income_unidentified_payer",
              "government_land_rent_unidentified_payer", "government_investment_income_unidentified_payer")
GG_OUTLAY = ("GOV", "UNID", "gov_other_outlay_not_purchase_unidentified_payee")
PARTS = ("REINVEST", "GG", "RESIDUAL")
PENDING = {}


def basis():
    v = os.getenv("SPE_CLR_BASIS", "")
    if v not in ("", "MATCHED", "MATCHED_PASS"):
        raise ValueError("SPE_CLR_BASIS must be MATCHED, MATCHED_PASS or unset")
    return v


def original_claims():
    v = os.getenv("SPE_CLR_CLAIMS", "")
    if v not in ("", "ORIGINAL"):
        raise ValueError("SPE_CLR_CLAIMS must be ORIGINAL or unset")
    return bool(v)


def group(item):
    return "transfers" if "transfer" in item else "property"


def balance(year, claims):
    """Return (claims, records).  claims: (payer, payee, item, amount); records: (year, part, payer, payee, item, amount)."""
    parts = tuple(p for p in os.getenv("SPE_CLR_PARTS", ",".join(PARTS)).split(",") if p)
    if any(p not in PARTS for p in parts):
        raise ValueError("SPE_CLR_PARTS")
    legs = {}
    for p, q, i, a in claims:
        legs[p, q, i] = legs.get((p, q, i), 0.) + a
    records = []
    k = legs[("FIN", "CLR", "other_current_transfers_paid")] / FIN_TRANSFER_PAID

    def cut(part, key, wanted):
        amount = max(0., min(wanted, legs.get(key, 0.)))
        if amount > 0:
            legs[key] -= amount
        records.append((year, part, *key, -amount))
        return amount

    if "REINVEST" in parts:
        for s, v in REINVEST_RECEIVED.items():
            cut("REINVEST", ("CLR", s, "property_income_received"), v * k)
        for s, v in REINVEST_PAID.items():
            cut("REINVEST", (s, "CLR", "property_income_paid"), v * k)
    if "GG" in parts:
        interest = [(p, q, i) for p, q, i in legs]
        to_fin = math.fsum(legs[x] for x in interest if x[1] == "FIN" and x[2] == "gg_interest_paid")
        direct = math.fsum(legs[x] for x in interest if x[2] == "gg_interest_direct_holder")
        from_fin = math.fsum(legs[x] for x in interest if x[0] == "FIN" and x[2] == "gg_interest_received")
        cut("GG_interest_to_FIN", ("CLR", "FIN", "property_income_received"),
            min(to_fin, max(0., GG_PROPERTY_PAID * k - direct)))
        cut("GG_interest_from_FIN", ("FIN", "CLR", "property_income_paid"), min(from_fin, GG_PROPERTY_RECEIVED * k))
        for label in GG_REROUTE:
            amount = legs.pop(("UNID", "GOV", label), 0.)
            if amount:
                legs["CLR", "GOV", label] = legs.get(("CLR", "GOV", label), 0.) + amount
                records.append((year, "GG_property_via_clearing", "CLR", "GOV", label, amount))
        amount = cut("GG_transfer_outlay_identified", GG_OUTLAY, GG_TRANSFER_NET * k)
        key = ("GOV", "CLR", "other_current_transfers_paid")
        legs[key] = legs.get(key, 0.) + amount
        records.append((year, "GG_transfer_to_clearing", *key, amount))
    if "RESIDUAL" in parts:
        for g in ("property", "transfers"):
            promised = math.fsum(a for (p, q, i), a in legs.items() if p == "CLR" and group(i) == g)
            owed = math.fsum(a for (p, q, i), a in legs.items() if q == "CLR" and group(i) == g)
            targets = [(p, q, i) for p, q, i in legs if p == "CLR" and q in DOMESTIC and group(i) == g]
            base = math.fsum(legs[x] for x in targets)
            gap = promised - owed
            if base <= 0:
                continue
            if gap > 1e-12:
                share = min(1., gap / base)
                for x in targets:
                    cut("RESIDUAL_no_payer", x, legs[x] * share)
            elif gap < -1e-12:
                if basis() == "MATCHED_PASS":
                    for x in targets:
                        add = -gap * legs[x] / base
                        legs[x] += add
                        records.append((year, "RESIDUAL_passed_to_recipients", *x, add))
                else:
                    records.append((year, "RESIDUAL_unassigned_in_CLR", "CLR", "CLR", g, -gap))
    return [(p, q, i, a) for (p, q, i), a in legs.items() if a > 0.], records


def final(year, claims, noncash=()):
    """M24ab (SPE_CLR_FINAL=ON, default OFF): the enterprise step can lower what a firm pays into the clearing account
    (profit-linked dividends) after the correction above.  Cash claims promised without a payer are removed again from the
    domestic receipts, pro rata.  Only removals; nothing is added."""
    if os.getenv("SPE_CLR_FINAL") != "ON":
        return claims, []
    out = [list(c) for c in claims]
    records = []
    for g in ("property", "transfers"):
        cash = [c for c in out if c[2] not in noncash and group(c[2]) == g]
        promised = math.fsum(c[3] for c in cash if c[0] == "CLR")
        owed = math.fsum(c[3] for c in cash if c[1] == "CLR")
        targets = [c for c in cash if c[0] == "CLR" and c[1] in DOMESTIC]
        base = math.fsum(c[3] for c in targets)
        if promised - owed > 1e-12 and base > 0:
            share = min(1., (promised - owed) / base)
            for c in targets:
                records.append((year, "FINAL_no_payer", c[0], c[1], c[2], -c[3] * share))
                c[3] *= 1. - share
    return [tuple(c) for c in out if c[3] > 0.], records


# ---- original-creditor attribution (patched into the fixed clearing step) ----
def reserve(engine, year):
    """Open claims on CLR by origin year, read before clearing."""
    PENDING.clear()
    if not (original_claims() and year > 2026):
        return
    for line in engine.arrears:
        if line["payer"] == "CLR" and line["year"] < year and line["out"] > 1e-12:
            PENDING[line["year"]] = PENDING.get(line["year"], 0.) + line["out"]


def reserved(claims, paid, old_map):
    """Cash CLR is collecting on old claims that belongs to the original recipients."""
    if not PENDING or not old_map:
        return 0.
    got = {}
    for (p, q, i, a), x in zip(claims, paid):
        if q == "CLR" and i in old_map:
            y = old_map[i]["year"]
            got[y] = got.get(y, 0.) + x
    return math.fsum(min(v, PENDING.get(y, 0.)) for y, v in got.items())


def pass_through(engine, year):
    """After clearing and recoveries: what CLR collected this year on claims of origin year y goes to its creditors of y."""
    if not (original_claims() and year > 2026):
        return 0.
    collected = {}
    for y_now, payer, payee, item, origin, amount in engine.repay_lines:
        if y_now == year and payee == "CLR":
            collected[origin] = collected.get(origin, 0.) + amount
    total = 0.
    for origin in sorted(collected):
        lines = [x for x in engine.arrears if x["payer"] == "CLR" and x["year"] == origin and x["out"] > 1e-12]
        owed = math.fsum(x["out"] for x in lines)
        if owed <= 0:
            continue
        x = min(collected[origin], owed, max(0., engine.dep["CLR"]))
        for line in sorted(lines, key=lambda l: (l["payee"], l["item"])):
            amount = x * line["out"] / owed
            if amount > 1e-12:
                line["out"] -= amount
                engine._dep_move("CLR", line["payee"], amount)
                engine.repay_lines.append((year, "CLR", line["payee"], line["item"], origin, amount))
                total += amount
    return total
