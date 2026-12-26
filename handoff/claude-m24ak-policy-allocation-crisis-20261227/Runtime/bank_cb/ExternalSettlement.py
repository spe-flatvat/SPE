"""Observed opening cash and limited linked trade invoice set-off."""
import pandas as pd


def row_opening(root):
    t=pd.read_csv(root/"sjlong.csv")
    row=t[t.sheet.eq(41)&t.cell.eq("H21")&t.period.eq("2025CY")&
          t.period_basis.eq("CY_END")&t.unit.eq("JPY_100_MILLION")&t.status.eq("OBSERVED")]
    if len(row)!=1:
        raise ValueError("Unique BOJ domestic currency-and-deposit counterpart needed")
    value=float(row.iloc[0].value)/10000.
    if value<0:
        raise ValueError("Negative ROW opening means of payment")
    return value


def apply_opening(agent, value):
    if agent.led.A["ROW"]["DEP"] != 0.:
        raise ValueError("ROW opening cash was already allocated")
    agent.led.set_opening("ROW","DEP",asset=value)
    agent.led.fin_sync()
    for s in ("ROW","FIN"):
        agent.nw_prev[s]=agent._nw(s)


def setoff(claims):
    """Only same-year invoices in the dedicated export/input chain.

    This is a diagnostic contract assumed for those two linked claims in
    the aggregate simulation. No other ROW invoice is eligible.
    """
    a=("ROW","NFC","exports")
    b=("NFC","ROW","import_content_of_exports")
    sides={a:0.,b:0.}
    for p,q,item,amount in claims:
        key=(p,q,item)
        if key in sides:
            sides[key]+=amount
    matched=min(sides.values())
    separate=dict.fromkeys(sides,matched)
    remaining=[]
    for p,q,item,amount in claims:
        key=(p,q,item)
        applied=min(amount,separate.get(key,0.))
        if key in separate:
            separate[key]-=applied
        if amount>applied:
            remaining.append((p,q,item,amount-applied))
    return remaining,matched
