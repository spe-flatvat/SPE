"""Finite FIN-to-HH bond sales; government issuer liabilities do not change."""
import os
from math import isfinite

from fin_liq import capacity, hh_position, sell_securities

SALE_SHARE = .02
CASH_SHARE = .05
TOL = 1e-8


def sale(ledger, opening, closing, result, cfg, year):
    """Same FIN deposit system, no reserve movement and no holding gain."""
    hh_available = max(0., min(opening["dep"]["HH"],
                              closing["dep"]["HH"] - cfg["hh_draw"]))
    wish = hh_position(hh_available,cfg["floor"],0.,0.,CASH_SHARE)["headroom"]
    bonds = max(0.,ledger.A["FIN"]["BOND"])
    opening_bonds = max(0.,ledger._open[("FIN","BOND")][0])
    deposits = max(0.,sum(closing["dep"].values()))
    mode = os.getenv("SPE_CREDIT_CHOICE", "")
    if mode and mode != "C1":
        from credit_choice import hh_securities_purchase
        wish = hh_securities_purchase(max(0.,hh_available-cfg["floor"]),CASH_SHARE,.00698,0.)
    if "shared_hh_remaining" in cfg:
        wish=min(cfg["shared_hh_remaining"],max(0.,closing["dep"]["HH"]-cfg["floor"]))
    cap = bonds if mode == "C4" else opening_bonds*SALE_SHARE
    limit = min(bonds,cap,deposits,wish,max(0.,cfg["sale_room"]))
    fin={"bonds":bonds,"deposits":deposits}
    after=sell_securities(fin,limit,wish)
    sold=fin["bonds"]-after["bonds"]
    government=ledger.L["GOV"]["BOND"]
    ledger.A["HH"]["BOND"]+=sold
    ledger._flow[("HH","BOND")]+=sold
    ledger.fin_sync()
    assert abs(ledger.A["FIN"]["BOND"]-after["bonds"])<=TOL
    assert ledger.L["GOV"]["BOND"]==government
    closing["dep"]["HH"]-=sold
    if sold>0.:
        assert closing["dep"]["HH"]>=cfg["floor"]-TOL
    result["annual"]["dep_HH"]=closing["dep"]["HH"]
    prior=opening.get("native_bond_sale_cum",0.)
    closing["native_bond_sale_cum"]=prior+sold
    result["bond_sale"]=dict(year=year,sold=sold,opening_sold_stock=prior,
        closing_sold_stock=prior+sold,hh_purchase_willing=wish,
        hh_available=hh_available,hh_floor=cfg["floor"],government_bonds_close=government,
        fin_bonds_before=bonds,fin_bonds_after=after["bonds"],
        buyer="HH",seller="FIN",issuer="GOV",hh_deposit_change=-sold,
        hh_bond_change=sold,fin_bond_change=-sold,fin_deposit_liability_change=-sold,
        reserve_change=0.,purchase_at_carrying_value=True)
    return sold


def sale_need(nominal, credit, params, external, sales):
    """Request only the amount needed to support the year's joint credit demand."""
    from NativeExternal import envelope
    enc=external["bank_leak_encumbrance"] if "bank_leak_encumbrance" in external else params["leak"]*external["bank_close"]
    before=dict(equity=credit["equity_open"]-credit["provision"],reserves=credit["reserves_close"],
                deposits=credit["deposits_close"]+sales["sold"],loans_dom=credit["assets_close"]+sales["sold"]-credit["reserves_close"],
                bonds=0.,ext_claims=0.,encumbrance=enc)
    cap=capacity(before,params)
    # Cash capacity already consumed by domestic lending / purchases is present
    # in deposits and encumbrance. Seek room for only the year's residual needs.
    request=max(0.,min(envelope(nominal),external["due_eligible"])-external["bank_acquired"])
    request+=max(0.,credit["demand_hh"]+credit["demand_nfc"]-credit["executed_total"])
    need=(request*(params["liq_min"]+params["leak"])-cap["free_liquidity"])/params["liq_min"]
    return min(max(0.,need),sales["hh_purchase_willing"],sales["fin_bonds_before"])


def coupon(claims, transferred, debt, holder="HH"):
    """Reassign the identified government-to-FIN coupon on previously sold stock."""
    if transferred<=0. or debt<=0.:
        return claims,0.
    result=[]
    moved=0.
    for payer,payee,item,x in claims:
        if (payer,payee,item)==("GOV","FIN","gg_interest_paid"):
            q=min(x,x*transferred/debt)
            result.extend([(payer,payee,item,x-q),(payer,holder,"gg_interest_direct_holder",q)])
            moved+=q
        else:
            result.append((payer,payee,item,x))
    return result,moved
