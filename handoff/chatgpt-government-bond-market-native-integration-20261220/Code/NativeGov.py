"""Government market settlement on the common trial. Amounts in nominal JPY trillion."""
from collections import defaultdict

from credit_choice import hh_securities_purchase
from gov_bond_market import balanced, funding_need, issue_plan, order, settle_primary, shortfall

COUPON = .00698
TOL = 1e-8


def cap_issue(step, fin_guess, hh_guess, hh_open):
    """Keep the fiscal frame and legacy redemption; replace only positive placement."""
    need = funding_need(-step["balance"], step["net_redemption"], step["asset_drawdown"])
    plan = issue_plan(need["net_need"], step["frame_cap_nominal"])
    offer = plan["offered"]
    if abs(offer-max(0.,step["net_issuance"])) > TOL:
        raise ValueError(("existing fiscal offer differs", offer, step))
    hh = min(offer, max(0.,hh_guess), max(0.,hh_open))
    fin = min(offer-hh,max(0.,fin_guess))
    gap = offer-fin-hh
    if gap:
        for key in ("net_financing","net_issuance","debt_close","net_debt","unallocated_cash"):
            step[key] -= gap
    step["ordinary_issuance"] = step["net_issuance"]
    return dict(net_need=need["net_need"],gross_refinancing=need["refinancing"],
                offer=offer,frame=step["frame_cap_nominal"],above_frame=plan["above_frame"],
                fin_actual=fin,hh_actual=hh,unabsorbed=gap)


def household_wish(mode, cash, floor):
    return hh_securities_purchase(max(0.,cash-floor),.05 if mode=="G2" else 0.,COUPON,0.)


def clear(plan, fin, hh, cash):
    orders = [order("HH", cash, hh), order("FIN", 0.,fin,capacity_limit=fin,kind="BANK")]
    result = settle_primary(plan["offer"],orders,priority=("HH","FIN"))
    if not balanced(result["entries"]):
        raise AssertionError("Primary bond settlement does not balance")
    fin_target = result["settled"].get("FIN",0.)
    hh_target = result["settled"].get("HH",0.)
    actual = settle_primary(plan["offer"],[order("HH",plan["hh_actual"],plan["hh_actual"]),
                  order("FIN",0.,plan["fin_actual"],capacity_limit=plan["fin_actual"],kind="BANK")],
                  priority=("HH","FIN"))
    trace = dict(plan,fin_order=plan["offer"]-hh,hh_order=hh,fin_approved=fin_target,hh_approved=hh_target,
                 confirmed_hh_cash=cash,settled=actual["raised"],
                 unraised=shortfall(plan["net_need"],actual["raised"])["unraised"],
                 bank_deposit_creation=plan["fin_actual"],hh_deposit_transfer=plan["hh_actual"],
                 reserves_added=0.,boj_underwriting=0.)
    return fin_target, hh_target, trace, actual["entries"]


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
