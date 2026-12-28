"""Keep the native non-market accrual at its identified settlement boundary."""
from math import fsum, isclose

from ssalloc import TrialLedger, allocate_excess, split_outlay

ITEM = "ss_nonmarket_outlay_exceeding_identified_G_unidentified"
IDENTIFIED = "ss_inkind_nonmarket_provision_via_producer_aggregate"
TOL = 1e-8


def trace(year, claims, result, financing):
    payment = [(p, q, a) for p, q, item, a in claims if item == ITEM]
    if any((p, q) != ("SS", "UNID") or a < 0. for p, q, a in payment):
        raise ValueError("unexpected counterpart or sign for SS non-market residual")
    identified = fsum(a for p, _, item, a in claims if p == "SS" and item.startswith(IDENTIFIED))
    excess = fsum(a for _, _, a in payment)
    split = split_outlay(identified + excess, identified)
    memo = allocate_excess(split["excess"], "UNALLOCATED")
    saved = fsum(a for _, p, q, item, a in result["noncash"] if (p, q, item) == ("SS", "UNID", ITEM))
    if not isclose(saved, memo["unallocated"], rel_tol=0., abs_tol=TOL):
        raise ValueError((year, "SS unallocated accrual lost", saved, excess))
    for name in ("ledger", "repayments", "unpaid_lines"):
        if any(item == ITEM for _, _, _, item, *_ in result[name]):
            raise ValueError((year, "unallocated SS reached cash or payable", name))
    if abs(result["annual"]["bop_ca_financed"]) > TOL:
        raise ValueError("unexpected BOP financing")
    return dict(year=year, originating_sector="SS", originating_item=ITEM, rule="UNALLOCATED",
                identified=identified, original_outlay=identified+excess, unallocated=saved,
                cash=memo["cash_created"], institution_debt=0., added_gdp_demand=0.,
                ss_financing=fsum(financing.get("SS_"+s,0.) for s in ("PEN","MED","LTC","OTH")))


def accept(ledger, year, record):
    ledger.stage(year,[record])
    ledger.commit()
