"""Observation of the native accepted trial. Values are in model JPY trillion."""
from collections import defaultdict
from math import fsum, isclose

from expect import InfoSet

TOL = 1e-6


def export_claims(state):
    """Allocate the original receivable to current holders exactly once."""
    amount = defaultdict(float)
    for line in state["arrears"]:
        if (line["payer"], line["payee"], line["item"]) == ("ROW", "NFC", "exports"):
            amount[line["year"], "NFC"] += line["out"]
    for line in state.get("external_assignments", ()):
        if line["item"] == "exports":
            vintage, owner, assigned = line["origin"], line["owner"], line["balance"]
            amount[vintage, "NFC"] -= assigned
            amount[vintage, owner] += assigned
    if any(v < -TOL for v in amount.values()):
        raise ValueError("assignment exceeds native export receivable")
    return amount


def accepted(year, credit, row, result, opening, closing):
    """Read the accepted posting set. Earlier stages cannot read its cash receipts."""
    info = InfoSet()
    for sector in ("ROW", "HH", "NFC"):
        info.put(sector + "_deposit_open", opening["dep"][sector], "OPENING")
    info.put("credit_requested", credit["demand_nfc"], "SCREEN")
    info.put("credit_approved", credit["approved_nfc"], "SCREEN")
    exports = [v for v in result["ledger"] if tuple(v[1:4]) == ("ROW", "NFC", "exports")]
    info.put("export_cash", fsum(v[-1] for v in exports), "SETTLE")

    start, end = export_claims(opening), export_claims(closing)
    recovered = defaultdict(float)
    for _, debtor, holder, item, vintage, cash in result["row_recovery_cash"]:
        if debtor == "ROW" and item == "exports":
            recovered[vintage, holder] += cash
    transferred = defaultdict(float)
    for v in result.get("external_acquisitions", ()):
        if v["claim"] == f"{year}:ROW:NFC:exports":
            transferred[year, v["owner"]] += v["acquired"]
            transferred[year, "NFC"] -= v["acquired"]
    extinguished = dict()
    fx = [(v, a) for p, i, v, a in result.get("fx_converted", ()) if (p, i) == ("NFC", "exports")]
    for vintage, amount in [*result.get("row_funding_extinguished", ()), *fx]:
        key = vintage, "NFC"
        extinguished[key] = extinguished.get(key,0.) + amount
    new_claim = fsum(v[-2] - v[-1] for v in exports)
    keys = start.keys() | end.keys() | recovered.keys() | transferred.keys() | extinguished.keys() | {(year, "NFC")}
    lines = []
    for vintage, holder in sorted(keys):
        key = vintage, holder
        accrual = new_claim if key == (year, "NFC") else 0.
        conversion = extinguished.get(key,0.)
        delta = accrual - recovered[key] + transferred[key] - conversion
        residual = end[key] - start[key] - delta
        if not isclose(residual, 0., abs_tol=TOL):
            raise ValueError((year, key, "export receivable roll", residual))
        if any((start[key], end[key], accrual, recovered[key], transferred[key])):
            lines.append(dict(year=year, vintage=vintage, debtor="ROW", holder=holder,
                              currency_unit="JPY_MODEL", opening=start[key], new_unpaid=accrual,
                              old_cash=recovered[key], holder_transfer=transferred[key],
                              net_transaction=delta, fx_valuation=None, other_change=None,
                              closing=end[key], residual=residual,
                              **({"converted_to_bond_or_settled": conversion} if "row_funding" in result else {})))
    if not isclose(fsum(transferred.values()), 0., abs_tol=TOL):
        raise ValueError("holder changes cannot create ROW liabilities")
    annual = dict(
        opening_hh_deposit=info.read("HH_deposit_open", "OPENING"),
        closing_hh_deposit=closing["dep"]["HH"],
        opening_export_claim=fsum(start.values()),
        closing_export_claim=fsum(end.values()),
        current_export_cash=info.read("export_cash", "SETTLE"),
        export_new_unpaid=new_claim,
        export_old_recovery=fsum(recovered.values()),
        export_assigned_face=fsum(v for v in transferred.values() if v > 0.),
        realised_investment=row["I_firm"],
    )
    return annual, lines
