"""Recognized domestic bond holdings and stock-linked external income."""
from collections import defaultdict
import csv
from functools import lru_cache
import os
from pathlib import Path
import pandas as pd


def domestic_bonds(statistics):
    t=pd.read_csv(statistics/"sjlong.csv")
    t=t[t.period.eq("2026/1Q")&t.status.eq("OBSERVED")&t.unit.eq("JPY_100_MILLION")]
    result={}
    for sector,sheet,cell in (("HH",35,"N45"),("NFC",33,"N15")):
        x=t[t.sheet.eq(sheet)&t.cell.eq(cell)]
        if len(x)!=1:
            raise ValueError((sector,sheet,cell))
        result[sector]=float(x.iloc[0].value)/10000
    return result


def reclassify_bonds(agent, holdings):
    l=agent.led
    for sector,amount in holdings.items():
        if l.A[sector]["BOND"]!=0. or not 0<=amount<=l.A[sector]["OTHER"]:
            raise ValueError("Bond amount must come from the same holder's OTHER")
        l.A[sector]["OTHER"]-=amount
        l.A[sector]["BOND"]+=amount
    l.fin_sync()
    for sector in l.A:
        agent.nw_prev[sector]=agent._nw(sector)


def match_government_coupon(claims, opened_bonds, gov_debt):
    """Cut the three existing legs before posting the direct coupon."""
    totals=defaultdict(float)
    for p,q,k,a in claims: totals[p,q,k]+=a
    parts=[]
    gov=("GOV","FIN","gg_interest_paid")
    intermediary=("FIN","CLR","property_income_paid")
    envelope=totals[gov]
    left=dict(totals)
    for holder,bond in opened_bonds.items():
        recipient=("CLR",holder,"property_income_received")
        target=envelope*bond/gov_debt if gov_debt>0 else 0.
        matched=min(target,left[gov],left[intermediary],left[recipient])
        if matched>0.:
            for leg in (gov,intermediary,recipient):
                left[leg]-=matched
            direct = ("GOV",holder,"gg_interest_direct_holder")
            # With the household module enabled, keep the coupon already traced from
            # prior primary/secondary holdings when adding the opening legacy-stock leg.
            carried = left.get(direct, 0.) if os.getenv("SPE_HOUSEHOLD") and holder=="HH" else 0.
            left[direct] = carried + matched
        parts.append((holder,bond,gov_debt,target,matched))
    return [(*key,a) for key,a in left.items() if a>0.],parts


@lru_cache(maxsize=4)
def external_table(path):
    with Path(path).open(newline="") as f:
        return {(r["side"],r["income_item"]):(r["instrument"],float(r["opening_2025_end_trn"]),
                 float(r["diagnostic_yield"])) for r in csv.DictReader(f)}


def payout(stock, dividend_rate, retention_rate, available_profit=None):
    distributable=stock*(dividend_rate+retention_rate)
    if available_profit is not None:
        distributable=min(distributable,max(0.,available_profit))
    fraction=dividend_rate/(dividend_rate+retention_rate)
    dividend=distributable*fraction
    return dividend,distributable-dividend


def asset_link(claims, opening_state, year, profit):
    table=external_table(os.environ["SPE_ASSET_TABLE"])
    pre="property_income_external_"
    linked={}
    records=[]
    for side,p,q,carry in (("credit","ROW","CLR","reinvest_assets"),("debit","CLR","ROW","reinvest_liabilities")):
        _,equity,rd=table[side,"direct_dividend"]
        _,_,rr=table[side,"direct_reinvested"]
        equity+=opening_state.get(carry,0.)
        dividend,reinvest=payout(equity,rd,rr,profit if side=="debit" and year>2026 else None)
        for item in ("direct_dividend","direct_reinvested","direct_interest","portfolio_bond_interest"):
            product,stock,rate=table[side,item]
            if product=="direct_equity":
                stock=equity
                output=dividend if item=="direct_dividend" else reinvest
            else:
                output=stock*rate
            linked[p,q,pre+item]=output
            records.append((year,p,q,item,product,stock,rate,output))
    rebuilt=[]
    for p,q,k,value in claims:
        rebuilt.append((p,q,k,linked.pop((p,q,k),value)))
    if linked:
        rebuilt.extend((*key,amount) for key,amount in linked.items())
    return rebuilt,records
