"""Scheme receipts, payables and finite settlement in the native common job."""
from collections import defaultdict

from ss_funds import AssetRegister, SCHEMES, forbid_cross_scheme, scheme_year

TOL = 1e-8
PENSION_RESERVE = 260.0757
NAMES = {scheme: "SS_"+scheme for scheme in SCHEMES}


def receipt_kind(payer, item):
    if item=="household_contribution":
        return "household_contributions"
    if item=="employer_contribution" and payer in ("GOV","CENTRAL","LOCAL"):
        return "government_employer"
    if item=="employer_contribution" and payer in ("NFC","FIN"):
        return "enterprise_employer"
    if item=="gov_to_ss_transfer":
        return "government_transfers"
    if item=="gg_interest_received":
        return "investment_income"
    return "other_receipts"


def payment_kind(item):
    if item=="ss_cash_benefits":
        return "cash_benefits"
    if item.startswith(("ss_inkind_", "ss_nonmarket_outlay_")):
        return "in_kind"
    if item=="identified_ss_administration":
        return "administration"
    return "other_payments"


def arrears_by_key(rows):
    out=defaultdict(float)
    for x in rows:
        if x["payer"] in NAMES.values():
            out[x["payer"],x["payee"],x["item"]]+=x["out"]
    return out


def account(year, opening, closing, result, financing, other, mode, drawn=0., draw=0.):
    """Evaluate current-first proportional clearing and subsequent existing FIFO.

    The pure-function budget is based on actual receipts, including actual
    recoveries. Its aggregate result does not reorder existing payees.
    """
    if mode not in ("S0","S1","S2"):
        raise ValueError(mode)
    keys=set(NAMES.values())
    inflow=defaultdict(float)
    outflow=defaultdict(float)
    detail=defaultdict(float)
    current=defaultdict(float)
    past=defaultdict(float)
    for _,p,q,item,accrued,paid in result["ledger"]:
        if p in keys and q in keys:
            forbid_cross_scheme(p,q)
        if p in keys:
            k=payment_kind(item)
            detail[p,k,"accrued"]+=accrued
            detail[p,k,"paid"]+=paid
            current[p,q,item]+=accrued-paid
            outflow[p]+=paid
        if q in keys:
            k=receipt_kind(p,item)
            detail[q,k,"accrued"]+=accrued
            detail[q,k,"paid"]+=paid
            inflow[q]+=paid
    for _,p,q,item,_,paid in result["repayments"]:
        if p in keys and q in keys:
            forbid_cross_scheme(p,q)
        if p in keys:
            past[p,q,item]+=paid
            outflow[p]+=paid
            detail[p,payment_kind(item),"old_paid"]+=paid
        if q in keys:
            inflow[q]+=paid
            detail[q,receipt_kind(p,item),"old_paid"]+=paid
    op=arrears_by_key(opening["arrears"])
    cl=arrears_by_key(closing["arrears"])
    sides=[]
    sums=defaultdict(float)
    for p,q,item in sorted(op.keys()|cl.keys()|past.keys()|current.keys()):
        key=p,q,item
        error=op[key]+current[key]-past[key]-cl[key]
        if abs(error)>TOL:
            raise ValueError((year,key,error))
        sides.append(dict(year=year,scheme=p,counterparty=q,item=item,
                          unpaid_open=op[key],new_unpaid=current[key],
                          old_repaid=past[key],unpaid_close=cl[key],residual=error))
        for name,value in (("unpaid_open",op[key]),("new_unpaid",current[key]),
                           ("old_repaid",past[key]),("unpaid_close",cl[key])):
            sums[p,name]+=value
    held=PENSION_RESERVE-drawn-draw          # identified reserve left after M24q draws (0/0 when the switch is off)
    reg=AssetRegister()
    reg.register("public_pension_reserve","PEN",manager=None,amount=held)
    reg.register("unidentified_SS_OTHER","UNID",amount=other-held)
    annual=[]
    for scheme,sector in NAMES.items():
        f=financing.get(sector,0.)
        own=opening["dep"].get(sector,0.)
        closing_dep=closing["dep"].get(sector,0.)
        error=own+f+inflow[sector]-outflow[sector]-closing_dep
        if abs(error)>TOL:
            raise ValueError((year,sector,"cash",error))
        due=[sum(detail[sector,k,"accrued"] for k in group) for group in
             (["cash_benefits"],["in_kind"],["administration","other_payments"])]
        maximum=scheme_year(max(0.,own+f),sums[sector,"unpaid_open"],inflow[sector],*due)
        if mode=="S2" and outflow[sector]>maximum["paid"]+TOL:
            raise ValueError((year,sector,"exceeds own finite funds",outflow[sector],maximum))
        row=dict(year=year,scheme=scheme,deposit_open=own,deposit_close=closing_dep,
                 financing_existing=f,cash_received=inflow[sector],cash_paid=outflow[sector],
                 identified_reserve=held if scheme=="PEN" else 0.,
                 conditional_draw_ceiling=held if scheme=="PEN" else 0.,
                 usable_reserve=draw if scheme=="PEN" else 0.,reserve_draw=draw if scheme=="PEN" else 0.,valuation_cash=0.,
                 next_year_available_deposit=max(0.,closing_dep),cash_residual=error,
                 finite_payment_upper=maximum["paid"])
        row.update({name:value for (s,name),value in sums.items() if s==sector})
        row.update({k+"_"+basis:value for (s,k,basis),value in detail.items() if s==sector})
        annual.append(row)
    annual.append(dict(year=year,scheme="UNID",identified_reserve=0.,
                       unassigned_assets=other-held,usable_reserve=0.,reserve_draw=0.))
    return annual,sides
