"""Domestic assignment of identified ROW receivables after proportional clearing."""
from collections import defaultdict
import os

from ext_claims import new_claim, recover, transfer
from copy import deepcopy

from ext_settle import book, roll_identity, settle_bank_purchase, settle_investor_funded

MODES = ("E1","E2","E3","E3B")
FA_BASE = 29.684
ANCHOR = 600.
TOL = 1e-8
RECOVERY_LABEL = "assigned_external_principal"


def envelope(nominal):
    return FA_BASE * nominal / ANCHOR


def positions(holding):
    total=defaultdict(float)
    for line in holding:
        total[line["owner"]] += line["balance"]
    return total


def settle(mode, year, opening, closing, result, nominal, config):
    """Trial-only successor with FCE still servicing the underlying invoices."""
    if mode not in MODES:
        raise ValueError(mode)
    import os
    choice_enabled = bool(os.getenv("SPE_CREDIT_CHOICE"))
    existing=deepcopy(opening.get("external_assignments",[]))
    detailed = os.getenv("SPE_NATIVE_ASSET")=="L3"
    opening_by_owner=positions(existing)
    servicing_net=defaultdict(float)
    recovered=defaultdict(float)
    repayments=[]
    assigned_recovery=[]
    for y,payer,payee,item,origin,paid in result["repayments"]:
        if payer=="ROW" and payee=="NFC":
            for line in existing:
                if line["origin"]!=origin or line["item"]!=item or paid<=0.:
                    continue
                q=min(paid,line["balance"])
                if detailed and "face" in line:
                    successor,q,_,_=recover(line,paid)
                    line.update(successor)
                if q>1e-12:
                    line["balance"]-=q
                    paid-=q
                    owner=line["owner"]
                    recovered[owner]+=q
                    if not config.get("already_routed_recovery"):
                        servicing_net["NFC"]-=q
                        if owner!="FIN":
                            servicing_net[owner]+=q
                    repayments.append((y,payer,owner,RECOVERY_LABEL,origin,q))
                    assigned_recovery.append((payer,owner,item,origin,q))
        if paid>1e-12:
            repayments.append((y,payer,payee,item,origin,paid))
    result["repayments"]=repayments
    result["loss_assigned_recovery"]=assigned_recovery
    dep=closing["dep"]
    for sector,v in servicing_net.items():
        dep[sector]+=v
    legacy_after=positions(existing)
    current=defaultdict(float)
    old_remaining=defaultdict(float)
    for line in closing["arrears"]:
        if line["payer"]=="ROW" and line["payee"]=="NFC":
            old_remaining[(line["year"],line["item"])]+=line["out"]
            if line["year"]==year:
                current[line["item"]]+=line["out"]
    retained=defaultdict(float)
    for line in existing:
        retained[(line["origin"],line["item"])]+=line["balance"]
    assert all(amount<=old_remaining[key]+TOL for key,amount in retained.items())
    cap=envelope(nominal)
    remaining=cap
    bank_room=max(0.,config["bank_room"])
    original_bank_room=bank_room
    investor_room=max(0.,min(opening["dep"]["HH"],dep["HH"]-config["hh_draw"])-config["floor"])
    original_investor_room=investor_room
    moved=defaultdict(float)
    entries=[]
    acquisitions=[]
    # Investor first across the whole yearly pool, then bank. Stable item order
    # allocates proportional shares without privileging one invoice label.
    due=sum(current.values())
    routes = (("HH",investor_room),("FIN",bank_room))
    if mode=="E3B":
        routes=tuple(reversed(routes))
    for holder,limit in routes:
        if (holder=="HH" and mode=="E2") or (holder=="FIN" and mode=="E1"):
            continue
        eligible=sum(current.values())
        q=min(eligible,remaining,limit)
        if q<=1e-12:
            continue
        for item,gross in list(current.items()):
            share=min(gross,q*gross/eligible)
            if choice_enabled and detailed:
                from ext_claims import EPS
                if share <= EPS:
                    continue
            claim=f"{year}:ROW:NFC:{item}"
            if holder=="HH":
                route=settle_investor_funded(share,share,cap=share,claim=claim)
                dep["HH"]-=route["paid"]
            else:
                # Binding headroom is calculated jointly in the fixed point.
                route=settle_bank_purchase(share,dict(equity=0.,reserves=0.,deposits=0.,assets=0.),
                                           dict(k_min=0.,liq_min=0.,leak=0.),cap=share,claim=claim)
            amount=route["paid"]
            initial={("NFC","A:CLAIM_ROW"):gross,("ROW","L:CLAIM_ROW"):gross}
            end,residual=book(initial,route["entries"])
            assert abs(residual)<=TOL and roll_identity(initial,route["entries"],end)<=TOL
            entries.extend(dict(e,year=year,currency="JPY_MODEL_UNIT_CONTRACT_CURRENCY_UNKNOWN")
                           for e in route["entries"])
            dep["NFC"]+=amount
            current[item]-=amount
            moved[holder]+=amount
            position = dict(origin=year,item=item,owner=holder,balance=amount)
            if detailed:
                claim_record, _ = transfer(new_claim(year,item,"NFC",amount,due_year=None),holder)
                position.update(claim_record, valuation=0., writeoff=0.)
            existing.append(position)
            acquisitions.append(dict(year=year,claim=claim,owner=holder,gross_before=gross,
                                     acquired=amount,valuation=0.))
        remaining-=moved[holder]
    closing["external_assignments"]=[line for line in existing if line["balance"]>1e-12]
    close=positions(existing)
    for sector in ("HH","NFC","ROW"):
        result["annual"]["dep_"+sector]=dep[sector]
    result["external_positions"]=dict(year=year, common_cap=cap, due_eligible=due,
        nfc_eligible_retained=due-moved["HH"]-moved["FIN"], investor_cap=original_investor_room,
        bank_cap_iterate=original_bank_room, investor_acquired=moved["HH"], bank_acquired=moved["FIN"],
        investor_open=opening_by_owner["HH"], bank_open=opening_by_owner["FIN"],
        investor_close=close["HH"], bank_close=close["FIN"], investor_recovered=recovered["HH"],
        bank_recovered=recovered["FIN"], valuation=0., external_cash_created=0.,
        investor_floor=config["floor"], hh_cash_after=dep["HH"], nfc_cash_after=dep["NFC"],
        pure_foreign_liability_shift=0.)
    result["external_entries"]=entries
    result["external_acquisitions"]=acquisitions


def bank_quote(mode, nominal, credit, params, external):
    if mode=="E1":
        return 0.
    acquired=external["bank_acquired"]
    prior=external["bank_open"]-external["bank_recovered"]
    financed=credit["executed_total"]
    # Existing Credit_Annual assets, reserve proxy and deposits already
    # include domestic execution. Strip this trial's BANK purchase only.
    fin=dict(equity=credit["equity_open"]-credit["provision"],
             assets=credit["assets_close"]-acquired+params["leak"]*financed,
             reserves=credit["reserves_close"]-params["leak"]*prior,
             deposits=credit["deposits_close"]-acquired)
    quoted=settle_bank_purchase(envelope(nominal),fin,params,cap=envelope(nominal))
    return quoted["paid"]
