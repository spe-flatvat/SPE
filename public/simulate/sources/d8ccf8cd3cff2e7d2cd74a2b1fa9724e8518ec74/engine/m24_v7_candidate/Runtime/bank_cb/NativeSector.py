"""Limited deconsolidation and opening-funded primary placements."""
import os

from fin_sector import (get, net_worth, new_book, post, reclassify, set_, shared_budget,
                        swap_with_central_bank, total)
from credit_choice import hh_securities_purchase

TOL=1e-8
BOJ_PAIR=394.859
INS_PAIR=233.585033
NFC_FLOW=1.91


def mode():
    return os.getenv("SPE_FIN_SECTOR","")


def opening_book(ledger):
    book=new_book()
    for key, side in (("BOND","A"),("LOAN","A"),("DEP","L"),("FUND","L")):
        set_(book,"BANK",key,side,(ledger.A if side=="A" else ledger.L)["FIN"][key])
    set_(book,"GOV","BOND","L",ledger.L["GOV"]["BOND"])
    set_(book,"HH","DEP","A",ledger.A["HH"]["DEP"])
    split=swap_with_central_bank(book,"BANK",BOJ_PAIR)
    split=reclassify(split,"BANK","INS_PENSION","BOND",INS_PAIR,"FUND",INS_PAIR)
    for sec in ("BANK","BOJ","INS_PENSION","OTHER_FIN","GOV","HH"):
        assert abs(net_worth(book,sec)-net_worth(split,sec))<=TOL
    for key,side in (("BOND","A"),("BOND","L"),("DEP","A"),("DEP","L"),("FUND","L"),("LOAN","A")):
        assert abs(total(book,key,side)-total(split,key,side))<=TOL
    assert abs(total(split,"RESERVES","A")-total(split,"RESERVES","L"))<=TOL
    return split


def opening_budgets(opening, hh_floor, nfc_floor, nominal):
    hh=hh_securities_purchase(max(0.,opening["dep"]["HH"]-hh_floor),.05,.00698,0.)
    nfc=min(NFC_FLOW*nominal/600., .05*max(0.,opening["dep"]["NFC"]),
            max(0.,opening["dep"]["NFC"]-nfc_floor))
    if os.getenv("SPE_RESEARCH_GOV_DEMAND", "") == "ON":
        # The accepted opening unpaid position reduces the willingness to hold
        # government paper. These are scenario parameters in annual units.
        arrears = sum(claim["out"] for claim in opening["arrears"]
                      if claim["payer"] == "GOV")
        risk = arrears / max(nominal, 1.)
        coupon = float(os.getenv("SPE_RESEARCH_GOV_QUOTE", ".00698"))
        if not 0. <= coupon <= .2:
            raise ValueError("invalid government demand quote")
        preference = min(1., coupon / (.00698 * (1. + risk)))
        hh = min(max(0., opening["dep"]["HH"] - hh_floor) * .05, hh * preference)
        nfc *= preference
    return hh,nfc


def coupon_allocation(book, bond_denominator, ledger):
    """Allocate only the accrued and actually cleared FIN coupon."""
    total_accrual=total_cash=0.
    for _,payer,payee,item,accrued,paid in ledger:
        if (payer,payee,item)==("GOV","FIN","gg_interest_paid"):
            total_accrual+=accrued
            total_cash+=paid
    result={}
    for sector in ("BOJ","INS_PENSION"):
        share=get(book,sector,"BOND","A")/max(bond_denominator,1.)
        result[sector]=(total_accrual*share,total_cash*share)
    if sum(p for _,p in result.values()) > total_cash+TOL:
        raise ValueError("Restricted coupon exceeds actual settled amount")
    return result


def close_book(book, ledger, allocation):
    """Record restricted coupon proceeds as inter-sector custody, not reserve supply."""
    entries=[]
    for sector,(_,paid) in allocation.items():
        entries.extend(((sector,"COUPON_CUSTODY","A",paid),("BANK","COUPON_CUSTODY","L",paid)))
    closed=post(book,entries,allow_negative=True)
    prior=closed["BANK"]["BOND"]["A"]
    bank_bond=ledger.A["FIN"]["BOND"]-get(closed,"BOJ","BOND","A")-get(closed,"INS_PENSION","BOND","A")
    if bank_bond < -TOL:
        raise ValueError(("identified holdings exceed consolidated bond stock",prior,bank_bond))
    for key,side,amount in (
        ("BOND","A",bank_bond),("LOAN","A",ledger.A["FIN"]["LOAN"]),("DEP","L",ledger.L["FIN"]["DEP"]),
        ("FUND","L",ledger.L["FIN"]["FUND"]-INS_PAIR)):
        set_(closed,"BANK",key,side,amount)
    set_(closed,"GOV","BOND","L",ledger.L["GOV"]["BOND"])
    set_(closed,"HH","DEP","A",ledger.A["HH"]["DEP"])
    assert abs(total(closed,"COUPON_CUSTODY","A")-total(closed,"COUPON_CUSTODY","L"))<=TOL
    return closed
