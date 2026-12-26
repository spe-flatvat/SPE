"""Government market settlement on the common trial. Amounts in nominal JPY trillion."""
from collections import defaultdict
import os

from credit_choice import hh_securities_purchase
from gov_bond_market import balanced, funding_need, issue_plan, order, settle_primary, shortfall

COUPON = .00698
TOL = 1e-8


def cap_issue(step, fin_guess, hh_guess, hh_open, nfc_guess=0., nfc_open=0., ins_guess=0., extra_need=0.):
    """Keep the fiscal frame and legacy redemption; replace only positive placement."""
    need = funding_need(-step["balance"], step["net_redemption"], step["asset_drawdown"])
    plan = issue_plan(need["net_need"], step["frame_cap_nominal"])
    offer = plan["offered"]
    if abs(offer-max(0.,step["net_issuance"])) > TOL:
        raise ValueError(("existing fiscal offer differs", offer, step))
    accrual_offer, accrual_above = offer, plan["above_frame"]
    if extra_need > 0.:   # M24p SPE_GOV_NEED=ARREARS: confirmed opening GOV arrears, inside the same frame
        plan = issue_plan(need["net_need"] + extra_need, step["frame_cap_nominal"])
        add = plan["offered"] - offer
        offer = plan["offered"]
        for key in ("net_financing","net_issuance","debt_close","net_debt","unallocated_cash"):
            step[key] += add
        need = dict(need, net_need=need["net_need"] + extra_need)
    hh = min(offer, max(0.,hh_guess), max(0.,hh_open))
    nfc = min(offer-hh,max(0.,nfc_guess),max(0.,nfc_open))
    fin = min(offer-hh-nfc,max(0.,fin_guess))
    ins = min(max(0.,offer-fin-hh-nfc),max(0.,ins_guess))
    gap = max(0.,offer-fin-hh-nfc-ins)
    if gap:
        for key in ("net_financing","net_issuance","debt_close","net_debt","unallocated_cash"):
            step[key] -= gap
    step["ordinary_issuance"] = step["net_issuance"]
    more = {}
    if extra_need > 0.:
        more = dict(arrears_need=extra_need, accrual_offer=accrual_offer, accrual_above_frame=accrual_above)
    return dict(**more, net_need=need["net_need"],gross_refinancing=need["refinancing"],
                offer=offer,frame=step["frame_cap_nominal"],above_frame=plan["above_frame"],
                fin_actual=fin,hh_actual=hh,nfc_actual=nfc,ins_actual=ins,unabsorbed=gap)


def household_wish(mode, cash, floor):
    return hh_securities_purchase(max(0.,cash-floor),.05 if mode=="G2" else 0.,COUPON,0.)


def clear(plan, fin, hh, cash, nfc=0., nfc_cash=0.):
    common = os.getenv("SPE_COMMON_FINANCIAL_MARKET") == "ON"
    if common:
        from NativeCommonMarket import settlement_check, targets
        fin_target, hh_target, nfc_target = targets(plan, fin, hh, cash, nfc, nfc_cash)
    else:
        orders = [order("HH", cash, hh), order("NFC",nfc_cash,nfc), order("FIN", 0.,fin,capacity_limit=fin,kind="BANK")]
        result = settle_primary(plan["offer"],orders,priority=("HH","NFC","FIN","INS_PENSION"))
        if not balanced(result["entries"]):
            raise AssertionError("Primary bond settlement does not balance")
        fin_target = result["settled"].get("FIN",0.)
        hh_target = result["settled"].get("HH",0.)
        nfc_target = result["settled"].get("NFC",0.)
    actual = settle_primary(plan["offer"],[order("HH",plan["hh_actual"],plan["hh_actual"]),
                  order("NFC",plan["nfc_actual"],plan["nfc_actual"]),
                  order("INS_PENSION",plan["ins_actual"],plan["ins_actual"]),
                  order("FIN",0.,plan["fin_actual"],capacity_limit=plan["fin_actual"],kind="BANK")],
                  priority=("HH","NFC","FIN","INS_PENSION"))
    trace = dict(plan,fin_order=max(0.,plan["offer"]-hh-nfc),hh_order=hh,nfc_order=nfc,fin_approved=fin_target,hh_approved=hh_target,nfc_approved=nfc_target,
                 confirmed_hh_cash=cash,settled=actual["raised"],
                 unraised=shortfall(plan["net_need"],actual["raised"])["unraised"],
                 bank_deposit_creation=plan["fin_actual"],hh_deposit_transfer=plan["hh_actual"],nfc_deposit_transfer=plan["nfc_actual"],
                 reserves_added=0.,boj_underwriting=0.)
    if common:
        trace["common_issue_unplaced"] = settlement_check(plan, actual["raised"], actual["entries"])
        trace["common_preapproved_bank"] = fin
        trace["common_nfc_cash"] = nfc_cash
    return fin_target, hh_target, nfc_target, trace, actual["entries"]


def tagged_gap(actual, funded):
    """Same-opening settlement comparison only. Hypothetical cash is never carried."""
    def details(result):
        a = defaultdict(float)
        for _,p,q,item,_,paid in result["ledger"]:
            if p=="GOV":
                a[q,item] += paid
        return a
    a,b=details(actual),details(funded)
    return [(q,item,a[q,item],b[q,item],b[q,item]-a[q,item]) for q,item in sorted(set(a)|set(b))]
