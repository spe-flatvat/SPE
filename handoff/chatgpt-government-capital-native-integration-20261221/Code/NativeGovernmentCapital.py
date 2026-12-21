"""Additional 2026 government accrual formation on the fixed S3a route."""
import os
from math import fsum, isclose

from gov_social import FormationLedger, capex_split, demand_remainder_after, gov_cash_effect, remove_noncash
from NativeAnchorTransfer import DEM, GOV_OUT, YEAR, equal

MODE = os.getenv("SPE_GOV_CAPITAL", "")
if MODE not in ("", "C12", "C123"):
    raise ValueError("unknown SPE_GOV_CAPITAL mode")

IMPUTED = ("GOV", "HH", "government_imputed_compensation")
IMPORTS = ("GOV", "ROW", "gov_supplies_via_producer_aggregate_import_content")
CAPITAL = {"NFC": ("GOV", "NFC", "capex_purchase"),
           "ROW": ("GOV", "ROW", "capex_purchase_import_content")}
# Fixed Claude Evidence_Regular_Rule_Tie E2, E6. A diagnostic proxy only.
CAPITAL_2027 = 25.288188308507337
PAYROLL_RATIO = 0.9908933896274533


def prepare(claims, trace):
    original = {key: [a for p, q, item, a in claims if (p, q, item) == key]
                for key in (GOV_OUT, DEM, IMPUTED, IMPORTS, *CAPITAL.values())}
    if (len(original[GOV_OUT]) != 1 or len(original[DEM]) != 1
            or any(original[k] for k in (IMPUTED, IMPORTS, *CAPITAL.values()))):
        raise ValueError("missing parent or duplicate government formation")
    parent, demand = original[GOV_OUT][0], original[DEM][0]
    imputed = trace["public_imputed_held"]
    imports = trace["foreign_or_unmapped_supplies_held"]
    import_share = imports / (imports + trace["public_domestic_supplies"])
    gross_capital = CAPITAL_2027 * PAYROLL_RATIO if MODE == "C123" else 0.
    cap = capex_split(gross_capital, import_share)
    domestic = cap["NFC"][0]
    new_demand = demand_remainder_after(demand, domestic)
    adjusted, removed = remove_noncash(dict(cash=imputed, nature="NONCASH_IMPUTED"))
    parts = [
        dict(party="HH", nature=adjusted["nature"], accrued=imputed, cash=adjusted["cash"], key=IMPUTED[2]),
        dict(party="ROW", nature="CASH_PAYMENT", accrued=imports, cash=imports, key=IMPORTS[2]),
    ]
    if gross_capital:
        parts.extend(dict(party=party, nature="CASH_PAYMENT", accrued=a, cash=c, key=CAPITAL[party][2])
                     for party, (a, c) in cap.items())
    book = FormationLedger(enabled=True).trial(YEAR)
    try:
        pieces = book.add_split(dict(payer="GOV", payee="UNID", nature="UNIDENTIFIED",
                                     accrued=parent, cash=parent, key=GOV_OUT[2]), parts, removed_cash=removed)
        replacement = [r for r in claims if r[:3] not in (GOV_OUT, DEM)]
        replacement.extend((p["payer"], p["payee"], p["key"], p["accrued"]) for p in pieces[:-1])
        replacement.extend([(*GOV_OUT, pieces[-1]["accrued"]), (*DEM, new_demand)])
        equal(fsum(r[3] for r in replacement if r[0] == "GOV"),
              fsum(r[3] for r in claims if r[0] == "GOV"), "government capital gross accrual")
        equal(parent - fsum(p["cash"] for p in pieces), removed, "net cash financing requirement")
    except Exception:
        book.discard()
        raise
    return replacement, book, dict(capital_branch=MODE, imputed_noncash=imputed,
        supplies_imports=imports, capital_proxy=gross_capital, capital_domestic=domestic,
        capital_imports=cap["ROW"][0], capital_import_share=import_share,
        demand_before_capital=demand, demand_after_capital=new_demand,
        parent_before_capital=parent, parent_after_capital=pieces[-1]["accrued"], **gov_cash_effect(removed))


def accept(book, trace, opening, closing, result, financing):
    noncash = [a for y, p, q, item, a in result["noncash"] if (p, q, item) == IMPUTED]
    if len(noncash) != 1 or not isclose(noncash[0], trace["imputed_noncash"], rel_tol=0., abs_tol=1e-8):
        raise ValueError("imputed compensation did not clear as a single noncash posting")
    net = lambda rows: fsum(a * ((q == "GOV") - (p == "GOV")) for _, p, q, _, _, a in rows)
    current, old = net(result["ledger"]), net(result["repayments"])
    delta = closing["dep"]["GOV"] - opening["dep"]["GOV"]
    equal(delta, current + old + financing["GOV"], "government cash roll-forward")
    trace.update(gov_cash_net_current=current, gov_cash_net_old=old, gov_fixed_financing=financing["GOV"],
                 gov_financing_to_hold_opening_cash=-current-old, gov_cash_open=opening["dep"]["GOV"],
                 gov_cash_close=closing["dep"]["GOV"], gov_cash_change=delta)
    book.commit()
