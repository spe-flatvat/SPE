"""Bounded insurer allocation with a separate unidentified-payment diagnostic."""
import os

import ins_pension as P
from fin_sector import finite_purchase, get, post, set_

INS="INS_PENSION"
BASE_BOND=233.585033
SCALE=.3353
PREMIUM=9.99
BENEFIT=10.85
TOL=1e-8


def mode():
    return os.getenv("SPE_INS_PENSION","")


def start(book):
    # Scoped mirror of the existing instrument. No additional opening wealth.
    set_(book,"HH","POLICY_FUND_SCOPE","A",get(book,INS,"FUND","L"))


def opening_budget(book, bank_reserve_proxy, nominal, old_due):
    scenario=mode()
    cash=get(book,INS,"COUPON_CUSTODY","A")
    bank=get(book,"BANK","COUPON_CUSTODY","L")
    realized_cash=max(0., min(cash,bank,max(0.,bank_reserve_proxy)))
    premium=PREMIUM*SCALE*nominal/600.
    benefit=BENEFIT*SCALE*nominal/600.*(2. if scenario=="P3" else 1.)
    floor=benefit*(1. if scenario=="P3" else .5)
    # Set aside gross diagnostic claims without presuming unverified premiums.
    budget=P.year_liquidity(realized_cash,0.,benefit+old_due,0.,0.,floor)
    willing=.05*get(book,INS,"BOND","A") if scenario in ("P2","P3") else 0.
    return dict(custody_open=cash,confirmed=realized_cash,policy_premium_diag=premium,
                policy_benefit_diag=benefit,old_due_diag=old_due,floor=floor,
                investable=budget["investable"],willing=willing)


def quote(plan, ordinary_targets, budget):
    remaining=max(0.,plan["offer"]-sum(ordinary_targets))
    amount=finite_purchase(budget["investable"],budget["willing"],remaining)
    return P.allocate(budget["investable"],[("new_issue",amount),("secondary",0.)])[0][0]


def finalize(book, plan, budget, coupon, year):
    q=plan["ins_actual"]
    accrual,paid=coupon[INS]
    if q>min(budget["investable"],budget["willing"],budget["custody_open"])+TOL:
        raise ValueError("Insurer purchase exceeds confirmed opening budget")
    reg=P.FlowRegister()
    reg.register((year,"coupon_cash"),"already_cleared",paid)
    reg.register((year,"policy_credit"),"noncash",paid)
    # Use Claude's entry builders with native sub-ledger instrument names.
    credits=[(s,"POLICY_FUND_SCOPE" if s=="HH" else i,k,v)
             for s,i,k,v in P.attributed_income_entries(paid,ins=INS)]
    # The two government legs and bank deposit leg are already in the native
    # issue posting. Post only the internal side here and verify the full entry separately.
    purchase=P.purchase_from_custody_entries(q,ins=INS)
    after=post(book,credits,allow_negative=True)
    set_(after,INS,"COUPON_CUSTODY","A",get(after,INS,"COUPON_CUSTODY","A")-q)
    set_(after,"BANK","COUPON_CUSTODY","L",get(after,"BANK","COUPON_CUSTODY","L")-q)
    # Debt already exists in the consolidated FIN holder; reclassify to INS.
    set_(after,INS,"BOND","A",get(after,INS,"BOND","A")+q)
    set_(after,"BANK","BOND","A",get(after,"BANK","BOND","A")-q)
    assert abs(get(after,INS,"FUND","L")-get(after,"HH","POLICY_FUND_SCOPE","A"))<=TOL
    assert get(after,INS,"COUPON_CUSTODY","A")>=-TOL
    old=budget["old_due_diag"]
    hypothetical=P.year_liquidity(max(0.,budget["confirmed"]-q),budget["policy_premium_diag"],
                               old+budget["policy_benefit_diag"],0.,paid,budget["floor"])
    trace=dict(budget,year=year,coupon_accrued=accrual,coupon_paid=paid,
               policy_income_noncash=paid,ins_actual=q,market_unabsorbed=plan["unabsorbed"],
               insurer_bond_close=get(after,INS,"BOND","A"),custody_close=get(after,INS,"COUPON_CUSTODY","A"),
               fund_liab=get(after,INS,"FUND","L"),hh_entitlement=get(after,"HH","POLICY_FUND_SCOPE","A"),
               premium_live=0.,benefit_live=0.,benefit_payable_live="UNIDENTIFIED",
               benefit_paid_diag=hypothetical["benefit_paid"],benefit_unpaid_diag=hypothetical["unpaid_benefit"],
               entitlement_adjustment_diag=P.pension_entitlement_adjustment(budget["policy_premium_diag"],budget["policy_benefit_diag"]))
    return after,trace,credits+purchase
