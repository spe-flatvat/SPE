"""Classify legacy cross-border property claims without adding accrued income."""
import csv
from pathlib import Path

KINDS=("direct_dividend","direct_reinvested","direct_interest","portfolio_equity",
       "portfolio_bond_interest","other_investment")
PREFIX="property_income_external_"
REINVEST=PREFIX+"direct_reinvested"
LEGACY={"property_income_from_abroad":("ROW","CLR","credit",65.5869),
        "property_income_to_abroad":("CLR","ROW","debit",25.9671)}


def allocation(path):
    with Path(path).open(newline="") as f:
        table={r["item"]:r for r in csv.DictReader(f)}
    weights={}
    for _,(_,_,side,sna) in LEGACY.items():
        column="fy2024_"+side
        total=float(table["investment_total"][column])
        parts={k:float(table[k][column]) for k in KINDS}
        if min(parts.values())<0. or abs(sum(parts.values())-total)>0.0005:
            raise ValueError("BOP investment subitems inconsistent")
        denom=max(total,sna,sum(parts.values()))
        weights[side]={k:v/denom for k,v in parts.items()}
    return weights


def split_property(claims, weights):
    matched=[]
    for p,q,item,a in claims:
        if item not in LEGACY:
            matched.append((p,q,item,a))
            continue
        lp,lq,direction,_=LEGACY[item]
        if (p,q)!=(lp,lq) or a<0.:
            raise ValueError("Unexpected ROW property source direction")
        parts=[(PREFIX+kind,a*w) for kind,w in weights[direction].items()]
        residual=a-sum(value for _,value in parts)
        matched.extend((p,q,label,value) for label,value in parts if value)
        if residual>0.:
            matched.append((p,q,PREFIX+"definition_unidentified",residual))
    return matched


def equity_pair(reinvest_rows, year, opening):
    """Mirror noncash income in unallocated direct-investment equity."""
    a=sum(x[4] for x in reinvest_rows if x[1]=="ROW")
    l=sum(x[4] for x in reinvest_rows if x[2]=="ROW")
    ao,lo=opening.get("reinvest_assets",0.),opening.get("reinvest_liabilities",0.)
    return (year,ao,lo,a,l,ao+a,lo+l)
