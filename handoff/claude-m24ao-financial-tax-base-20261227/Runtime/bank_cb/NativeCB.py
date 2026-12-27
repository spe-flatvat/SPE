"""Bounded use of the common ledger's settled BOJ coupon custody."""
import os
import central_bank as C
from fin_sector import get, set_

TOL=1e-8
RATE=.005475
TAX=.0236
LEGAL=.05


def opening():
    return dict(loss=0., due=0., tax_due=0., interest_due=0., coupon_recv=0., legal=0., equity=0.)


def trial(mode, prior, book, coupon):
    # Custody is confirmed before the year's trial; a current coupon cannot
    # be pledged against itself or be spent twice within the fixed point.
    custody=get(book,"BOJ","COUPON_CUSTODY","A")
    other=get(book,"INS_PENSION","COUPON_CUSTODY","A")
    bank=get(book,"BANK","COUPON_CUSTODY","L")
    reserves=get(book,"BOJ","RESERVES","L")
    scope = reserves == 394.859
    if os.getenv("SPE_CB_FACILITY") or os.getenv("SPE_CB_PURCHASE"):
        import NativeCBOps
        scope = abs(NativeCBOps.untracked_reserves(book)-394.859) <= TOL
    if abs(custody+other-bank)>TOL or not scope:
        raise ValueError("Unconfirmed custody counterpart or reserve scope")
    cash=max(0.,custody)
    accrued,paid=coupon["BOJ"]
    if paid>accrued+TOL:
        raise ValueError("Coupon settlement outside identified current accrual")
    ir=C.reserve_interest_accrual(reserves,0. if mode=="J1" else RATE)
    interest_due=prior["interest_due"]+ir
    setoff=0.
    if mode=="J2B":
        if os.getenv("SPE_CB_SETOFF")!="DIAGNOSTIC":
            raise ValueError("Finite set-off path requires diagnostic authorization")
        setoff=min(cash,interest_due)
        cash-=setoff
    facility_income=0.
    if os.getenv("SPE_CB_FACILITY"):
        import NativeCBOps
        facility_income=NativeCBOps.RATE*get(book,"BOJ","BOJLOAN","A")   # interest on last year's loan, paid this year
    income=C.income_statement(accrued,facility_income,ir,0.,0.,prior["loss"],TAX)
    app=C.appropriation(income["surplus"],LEGAL)
    tax_due=prior["tax_due"]+income["tax"]
    tax_paid=min(tax_due,cash)
    cash-=tax_paid
    remit=C.remittance_step(prior["due"],0.,cash)
    remit_paid=remit["paid"]
    due=remit["due_close"]+app["remit"]
    new=dict(loss=income["carried_loss_new"],due=due,tax_due=tax_due-tax_paid,
             interest_due=interest_due-setoff,coupon_recv=prior["coupon_recv"]+accrued-paid,
             legal=prior["legal"]+app["legal"],
             equity=prior["equity"]+income["pretax"]-income["tax"]-app["legal"]-app["remit"])
    reg=C.FlowRegister()
    rows=[]
    def record(label, channel, entries):
        reg.register(label,channel,sum(abs(x[3]) for x in entries))
        a=sum(x[3] for x in entries if x[2]=="A")
        l=sum(x[3] for x in entries if x[2]=="L")
        assert abs(a-l)<=TOL,(label,a,l)
        rows.extend((label,*x) for x in entries if x[3])
    record("COUPON_ACCRUAL","BOJ_GOV",C.coupon_accrual_entries(accrued))
    record("COUPON_CASH","EXISTING_FCE",C.coupon_cash_entries(paid))
    record("INTEREST_ACCRUAL","BOJ_BANK",C.interest_accrual_entries(ir))
    if facility_income:
        record("FACILITY_INTEREST_CASH","RESERVE_DEBIT",[
            ("BOJ","RESERVES","L",-facility_income),("BOJ","EQ","L",facility_income),
            ("BANK","RESERVES","A",-facility_income),("BANK","EQ","L",-facility_income)])
    record("INTEREST_SETOFF","EXISTING_CUSTODY",[
        ("BOJ","CUSTODY","A",-setoff),("BANK","CUSTODY","L",-setoff),
        ("BOJ","INT_PAYABLE","L",-setoff),("BANK","INT_RECV","A",-setoff)])
    record("TAX_ACCRUAL","BOJ_GOV",[
        ("BOJ","EQ","L",-income["tax"]),("GOV","EQ","L",income["tax"]),
        ("BOJ","TAX_PAYABLE","L",income["tax"]),("GOV","TAX_RECV","A",income["tax"])])
    record("TAX_CASH","TREASURY_DEPOSIT",[
        ("BOJ","TAX_PAYABLE","L",-tax_paid),("GOV","TAX_RECV","A",-tax_paid),
        *[x for x in C.pay_tax_entries(tax_paid) if x[1]!="EQ"]])
    record("LEGAL","BOJ",C.legal_reserve_entries(app["legal"]))
    record("REMIT_DECLARE","NEXT_YEAR_ELIGIBLE",C.declare_remittance_entries(app["remit"]))
    record("REMIT_CASH","TREASURY_DEPOSIT",C.pay_remittance_entries(remit_paid))
    result=dict(mode=mode,opening_custody=custody,confirmed_reserves=reserves,
      coupon_accrued=accrued,coupon_paid=paid,coupon_unpaid_close=new["coupon_recv"],
      interest_accrued=ir,interest_setoff=setoff,interest_unpaid_close=new["interest_due"],
      pretax=income["pretax"],carried_loss_open=prior["loss"],carried_loss_close=new["loss"],
      tax_accrued=income["tax"],tax_paid=tax_paid,tax_unpaid_close=new["tax_due"],
      surplus=income["surplus"],legal_increment=app["legal"],legal_close=new["legal"],
      remit_declared=app["remit"],remit_eligible_open=prior["due"],remit_paid=remit_paid,
      remit_unpaid_close=due,treasury_receipt=tax_paid+remit_paid,
      custody_close=custody+paid-tax_paid-remit_paid-setoff,equity_close=new["equity"],
      new_reserves=0.,automatic_underwriting=0.)
    return new,result,rows


def close(book, trace, new):
    released=trace["treasury_receipt"]+trace["interest_setoff"]
    set_(book,"BOJ","COUPON_CUSTODY","A",get(book,"BOJ","COUPON_CUSTODY","A")-released)
    set_(book,"BANK","COUPON_CUSTODY","L",get(book,"BANK","COUPON_CUSTODY","L")-released)
    assert abs(get(book,"BOJ","COUPON_CUSTODY","A")-trace["custody_close"])<=TOL
    for key,value,other,kind in (
        ("INT_PAYABLE",new["interest_due"],"BANK","INT_RECV"),
        ("REMIT_PAYABLE",new["due"],"GOV","REMIT_RECV"),
        ("TAX_PAYABLE",new["tax_due"],"GOV","TAX_RECV")):
        set_(book,"BOJ",key,"L",value)
        set_(book,other,kind,"A",value)
    set_(book,"BOJ","COUPON_RECV","A",new["coupon_recv"])
    set_(book,"GOV","COUPON_PAYABLE","L",new["coupon_recv"])
    set_(book,"BOJ","LEGAL_RES","L",new["legal"])
    set_(book,"BOJ","EQ","L",new["equity"])
    return book
