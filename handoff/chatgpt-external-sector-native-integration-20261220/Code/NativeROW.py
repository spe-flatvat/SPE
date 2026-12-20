"""Scoped ROW settlement in the FCE's ordinary circular-clearing pass."""
from collections import defaultdict
from functools import lru_cache
from inspect import getsource
from textwrap import dedent

from ext_sector import classify, payment_capacity, settle_by_priority

OLD="__ROW_OLD:"
TOL=1e-10


def category(item,payer,payee):
    try:
        return classify(item,payer,payee)[0]
    except ValueError:
        if "gov_" in item and "transfer" in item:
            return "government_transfer_current_capital_mixed"
        return "UNIDENTIFIED"


def clear_rows(claims,funding,sectors,order,tol=TOL,maxit=20000):
    by_payer=defaultdict(list)
    for idx,(p,q,item,amount) in enumerate(claims):
        by_payer[p].append(idx)
    row_groups=defaultdict(list)
    for i in by_payer["ROW"]:
        p,q,item,amount=claims[i]
        key=item if item.startswith(OLD) else category(item,p,q)
        row_groups[key].append(i)
    old=[k for k in row_groups if k.startswith(OLD)]
    current={k for k in row_groups if not k.startswith(OLD)}
    totals={k:sum(claims[i][3] for i in idx) for k,idx in row_groups.items()}
    first={
      "PROPORTIONAL":(),
      "TRADE":("trade_export","trade_import_content"),
      "INCOME":("primary_income","secondary_income"),
    }[order]
    ordered=old+list(first)+sorted(current-set(first))
    paid=[a for _,_,_,a in claims]
    for it in range(maxit):
        inc=defaultdict(float)
        for (_,q,_,_),x in zip(claims,paid):
            inc[q]+=x
        new=paid.copy()
        for p in sectors:
            idx=by_payer[p]
            if not idx:
                continue
            cap=payment_capacity(funding.get(p,0.),inc[p])
            if p!="ROW":
                total=sum(claims[i][3] for i in idx)
                frac=min(1.,cap/total) if total else 0.
                for i in idx:new[i]=frac*claims[i][3]
                continue
            if order=="PROPORTIONAL":
                allot=settle_by_priority(cap,{k:totals[k] for k in old},old)
                left=max(0.,cap-sum(allot.values()))
                allot.update(settle_by_priority(left,{k:v for k,v in totals.items() if k in current},"proportional"))
            else:
                allot=settle_by_priority(cap,totals,ordered)
            for key,idxs in row_groups.items():
                frac=allot.get(key,0.)/totals[key] if totals[key] else 0.
                for i in idxs:new[i]=frac*claims[i][3]
        change=sum(abs(a-b) for a,b in zip(paid,new))
        paid=new
        if change<=tol:return paid,it
    raise RuntimeError("ROW gross clearing did not converge")


def old_destinations(row_old, assignments):
    """Real destinations before clearing; keep the original servicing key."""
    held=defaultdict(list)
    for x in assignments:
        held[x["origin"],x["item"]].append([x["owner"],x["balance"]])
    old_map={}
    legs=[]
    for line in row_old:
        q=line["payee"]
        remaining=line["out"]
        owners=held[line["year"],line["item"]] if q=="NFC" else []
        for owned in owners:
            x=min(remaining,owned[1])
            if x>1e-12:
                token=OLD+str(len(old_map))
                old_map[token]=line
                legs.append(("ROW",owned[0],token,x))
                remaining-=x
                owned[1]-=x
        if remaining>1e-12:
            token=OLD+str(len(old_map))
            old_map[token]=line
            legs.append(("ROW",q,token,remaining))
    return old_map,legs


@lru_cache(maxsize=3)
def engine_step(order):
    """Insert two scoped hooks while preserving all other FCE postings."""
    import fce
    source=dedent(getsource(fce.Engine.step))
    def replace(a,b):
        nonlocal source
        if source.count(a)!=1:raise ValueError("FCE anchor changed: "+a)
        source=source.replace(a,b)
    replace('    sectors = set(self.dep)', '''    row_old = sorted((x for x in self.arrears if x["payer"]=="ROW" and x["year"]<y and x["out"]>1e-12),
                     key=lambda x:(x["year"],x["payee"],x["item"]))
    old_map,old_legs=old_destinations(row_old,o.get("row_assignments",()))
    current_total=sum(a for _,_,_,a in claims)
    claims.extend(old_legs)
    row_recovered=0.
    sectors = set(self.dep)''')
    replace('    frac, nit = clear(claims, funding, sorted(sectors), fixed_full=full)',
            '    assert not full\n    settled, nit = clear_rows(claims,funding,sorted(sectors),ORDER)')
    replace('    for p, q, i, a in claims:\n        paid = frac[p] * a;', '''    for (p,q,i,a),paid in zip(claims,settled):
        if i in old_map:
            if paid>1e-12:
                line=old_map[i]
                line["out"]-=paid
                self._dep_move(p,q,paid)
                self.repay_lines.append((y,p,line["payee"],line["item"],line["year"],paid))
                row_recovered+=paid
            continue
       ''')
    replace('    rep_y = 0.0','    rep_y = row_recovered')
    replace('if d in CLOSURE and (d != "UNID"):', 'if d == "ROW" or (d in CLOSURE and d != "UNID"):')
    replace('claims_total=sum(a for _, _, _, a in claims)', 'claims_total=current_total')
    ns=dict(fce.Engine.step.__globals__,CLOSURE=("CLR","UNID"),clear_rows=clear_rows,ORDER=order,OLD=OLD,old_destinations=old_destinations)
    exec(compile(source,"<fixed FCE ROW hooks>","exec"),ns)
    return ns["step"]


def servicing(year,opening,closing,result):
    """Both sides of every serviced claim, before domestic ownership rerouting."""
    def book(rows):
        a=defaultdict(float)
        for row in rows:
            p,q,i=row["payer"],row["payee"],row["item"]
            if "ROW" in (p,q):
                a[p,q,i,row["year"]]+=row["out"]
        return a
    start,end=book(opening["arrears"]),book(closing["arrears"])
    fresh,rep=defaultdict(float),defaultdict(float)
    for _,p,q,i,a,u in result["unpaid_lines"]:
        if "ROW" in (p,q):fresh[p,q,i,year]+=u
    for _,p,q,i,y,x in result["repayments"]:
        if "ROW" in (p,q):rep[p,q,i,y]+=x
    answer=[]
    for key in sorted(start.keys()|end.keys()|fresh.keys()|rep.keys()):
        p,q,i,y=key
        residual=start[key]+fresh[key]-rep[key]-end[key]
        if abs(residual)>1e-8:
            raise ValueError((year,key,residual))
        answer.append((year,p,q,i,y,start[key],fresh[key],rep[key],end[key],residual))
    return answer
