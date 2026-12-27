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


def vintage_pro_rata(allot,totals,keys,year_of):
    """M24v diagnostic (SPE_ROW_OLD_ALLOC=PRO_RATA, default OFF): same total to old claims, oldest year first,
    but claims of the same origin year share in proportion to the open amount instead of name order."""
    cash=sum(allot.get(k,0.) for k in keys)
    for year in sorted({year_of[k] for k in keys}):
        tier=[k for k in keys if year_of[k]==year]
        owed=sum(totals[k] for k in tier)
        share=min(1.,max(0.,cash)/owed) if owed else 0.
        for k in tier: allot[k]=totals[k]*share
        cash-=owed*share
    return allot


def clear_rows(claims,funding,sectors,order,tol=TOL,maxit=20000,old_map=None,rowcap=None):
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
      "NO_OLD_PRIORITY":(),
      "TRADE":("trade_export","trade_import_content"),
      "INCOME":("primary_income","secondary_income"),
    }[order]
    ordered=old+list(first)+sorted(current-set(first))
    servicing_groups=defaultdict(list)
    if order=="NO_OLD_PRIORITY" and old_map is not None:
        for idx,(_,_,token,_) in enumerate(claims):
            if token in old_map:
                line=old_map[token]
                servicing_groups[line["year"],line["payee"],line["item"]].append(idx)
    if rowcap is not None:
        from NativeROWCapacity import check_capacity, opening_plan, receipt_class, reserve_waterfall
        eligible = [i for i,(p,q,item,_) in enumerate(claims)
                    if receipt_class(p,q,category(item,p,q)) != "unidentified"]
        excluded = [i for i,(_,q,_,_) in enumerate(claims) if q == "ROW" and i not in eligible]
        # DIAGNOSTIC (default OFF, not adopted): pooled-lineage test for CLR pass-through.
        import os
        lineage = os.environ.get("SPE_ROW_CLR_LINEAGE_DIAG") == "ON"
        clr_row = [i for i in excluded if claims[i][0] == "CLR"] if lineage else []
        import NativeClearing   # M24ab: with the clearing counterparts connected, government is an identified domestic payer
        dom_payers = ("FIN","NFC","HH","NPISH") + (("GOV",) if NativeClearing.basis() else ())
        clr_dom = [i for i,(p,q,_,_) in enumerate(claims) if q == "CLR" and p in dom_payers] if lineage else []
        clr_rin = [i for i,(p,q,_,_) in enumerate(claims) if q == "CLR" and p == "ROW"] if lineage else []
        def lin(paid):
            if not clr_row:
                return 0.
            dom = sum(paid[i] for i in clr_dom); rin = sum(paid[i] for i in clr_rin)
            share = os.environ.get("SPE_ROW_CLR_SHARE", "")   # M24ac identification bounds (default: pooled)
            if share == "ROW_FIRST":
                return min(max(0., sum(paid[i] for i in clr_row) - rin), dom)
            if share == "DOM_FIRST":
                return min(sum(paid[i] for i in clr_row), dom)
            if share:
                raise ValueError("SPE_ROW_CLR_SHARE must be ROW_FIRST, DOM_FIRST or unset")
            w = dom/(dom+rin) if dom+rin > 0 else 0.
            return min(w*sum(paid[i] for i in clr_row), dom)
        opening = max(0., rowcap["opening_actual"] - rowcap["restriction_open"]
                      + min(0.,rowcap["opening_financing"]))
        coupons = [k for k in old if k.startswith(OLD+"BOND:coupon:")]
        principals = [k for k in old if k.startswith(OLD+"BOND:principal:")]
        old_invoices = [k for k in old if k not in coupons and k not in principals]
        old_dues = [(i,totals[k]) for i,k in enumerate(old_invoices)]
        coupon = sum(totals[k] for k in coupons)
        principal = sum(totals[k] for k in principals)
        plan = opening_plan(opening,coupon,principal,old_dues)
    import os
    old_alloc=os.environ.get("SPE_ROW_OLD_ALLOC","")
    if old_alloc not in ("","PRO_RATA"): raise ValueError("SPE_ROW_OLD_ALLOC must be PRO_RATA or unset")
    year_of={k:old_map[k]["year"] for k in old if old_map and k in old_map}
    invoices=[k for k in old if k in year_of]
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
            if p=="CLR":   # M24aa (default OFF): old collections owed to original recipients are not current funds
                import NativeClearing
                cap=max(0.,cap-NativeClearing.reserved(claims,paid,old_map))
            if p!="ROW":
                if p == "HH" and old_map:
                    # Only the separately identified old personal income tax is
                    # added to this waterfall. Other HH uses retain proportional clearing.
                    for i in idx:
                        if claims[i][2] in old_map:
                            new[i] = min(cap, claims[i][3])
                            cap -= new[i]
                    idx = [i for i in idx if claims[i][2] not in old_map]
                junior=[]
                if p == "NFC":   # M24x (default OFF): dividends after every other current claim
                    import NativePayPolicy
                    if "DIV_JUNIOR" in NativePayPolicy.orders():
                        junior=[i for i in idx if claims[i][2] == NativePayPolicy.DIVIDEND]
                        idx=[i for i in idx if claims[i][2] != NativePayPolicy.DIVIDEND]
                total=sum(claims[i][3] for i in idx)
                frac=min(1.,cap/total) if total else 0.
                for i in idx:new[i]=frac*claims[i][3]
                if junior:
                    left=max(0.,cap-sum(new[i] for i in idx)); total=sum(claims[i][3] for i in junior)
                    frac=min(1.,left/total) if total else 0.
                    for i in junior:new[i]=frac*claims[i][3]
                continue
            if rowcap is not None and rowcap["mode"] == "ON":
                cash = sum(paid[i] for i in eligible) + (lin(paid) if lineage else 0.)
                import RowSettlement
                if RowSettlement.alloc():   # M24l diagnostic (default OFF): current items before old claims
                    cpn, red, cur, old_paid = RowSettlement.current_first(
                        opening + cash, coupon, principal, {k:v for k,v in totals.items() if k in current},
                        "proportional" if order=="PROPORTIONAL" else [k for k in ordered if k in current],
                        old_dues, settle_by_priority)
                    allot = {old_invoices[i]: value for i,value in old_paid}
                    if old_alloc: allot = vintage_pro_rata(allot,totals,invoices,year_of)
                    for keys, amount in ((coupons,cpn),(principals,red)):
                        allot.update(settle_by_priority(amount, {k:totals[k] for k in keys}, keys))
                    allot.update(cur)
                    for key,idxs in row_groups.items():
                        frac=allot.get(key,0.)/totals[key] if totals[key] else 0.
                        for i in idxs:new[i]=frac*claims[i][3]
                    continue
                result = reserve_waterfall(opening,cash,coupon,principal,old_dues)
                allot = {old_invoices[i]: value for i,value in result["claims_paid_by_year"]}
                if old_alloc: allot = vintage_pro_rata(allot,totals,invoices,year_of)
                for keys, amount in ((coupons,result["coupon_paid"]),(principals,result["redemption_paid"])):
                    allot.update(settle_by_priority(amount, {k:totals[k] for k in keys}, keys))
                allot.update(settle_by_priority(result["closing_deposit"],
                             {k:v for k,v in totals.items() if k in current},
                             "proportional" if order=="PROPORTIONAL" else [k for k in ordered if k in current]))
            elif order=="NO_OLD_PRIORITY":
                allot=settle_by_priority(cap,totals,"proportional")
            elif order=="PROPORTIONAL":
                allot=settle_by_priority(cap,{k:totals[k] for k in old},old)
                if old_alloc: allot=vintage_pro_rata(allot,totals,invoices,year_of)
                left=max(0.,cap-sum(allot.values()))
                allot.update(settle_by_priority(left,{k:v for k,v in totals.items() if k in current},"proportional"))
            else:
                allot=settle_by_priority(cap,totals,ordered)
                if old_alloc: allot=vintage_pro_rata(allot,totals,invoices,year_of)
            for key,idxs in row_groups.items():
                frac=allot.get(key,0.)/totals[key] if totals[key] else 0.
                for i in idxs:new[i]=frac*claims[i][3]
        # Preserve the invoice's holder waterfall when its aggregate cash
        # allotment changes. Allocate before recomputing eligible incoming cash.
        for group in servicing_groups.values():
            left=sum(new[idx] for idx in group)
            for idx in group:
                new[idx]=min(claims[idx][3],max(0.,left))
                left-=new[idx]
        change=sum(abs(a-b) for a,b in zip(paid,new))
        paid=new
        if change<=tol:
            if rowcap is not None:
                lin_cash = lin(paid) if lineage else 0.
                incoming = sum(paid[i] for i in eligible) + lin_cash
                disbursed = sum(paid[i] for i in by_payer["ROW"])
                if rowcap["mode"] == "ON":
                    check_capacity(opening,incoming,disbursed)
                rowcap.update(eligible_opening=opening,eligible_cash=incoming,
                    excluded_cash=sum(paid[i] for i in excluded)-lin_cash+max(0.,rowcap["opening_financing"]),
                    clearing_payment=disbursed,opening_plan_payment=plan["coupon"]+plan["redemption"]+plan["claims_paid"],
                    coupon_due=coupon,redemption_due=principal,clearing_iterations=it+1)
                if lineage:
                    # Diagnostic output only (no behaviour change): components needed to rebuild the CLR lineage release from the outputs.
                    dom_in = sum(paid[i] for i in clr_dom); row_in = sum(paid[i] for i in clr_rin)
                    to_row = sum(paid[i] for i in clr_row)
                    to_dom = sum(paid[i] for i,(p_,q_,_,_) in enumerate(claims) if p_ == "CLR" and q_ != "ROW")
                    other_in = sum(paid[i] for i,(p_,q_,_,_) in enumerate(claims) if q_ == "CLR" and p_ not in (*dom_payers,"ROW"))
                    rowcap.update(lin_domestic_origin_in=dom_in, lin_row_origin_in=row_in, lin_clr_to_row=to_row,
                                  lin_clr_to_domestic=to_dom, lin_other_origin_in=other_in, lin_w=(dom_in/(dom_in+row_in) if dom_in+row_in > 0 else 0.),
                                  lin_release=lin_cash)
            return paid,it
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
def engine_step(order, observe=False, capacity=""):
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
    bond_legs = o.get("row_funding_service", {})
    self.row_bond_service = {}
    claims.extend(("ROW", holder, token, due) for token, (_,holder,kind,due) in bond_legs.items())
    claims.extend(old_legs)
    if PERSONAL_PRIORITY and y > 2026:
        hh_tax_old = sorted((x for x in self.arrears
            if (x["payer"],x["payee"],x["item"]) == ("HH","GOV","income_tax")
            and x["year"] < y and x["out"] > 1e-12), key=lambda x:x["year"])
        for line in hh_tax_old:
            token = OLD+str(len(old_map))
            old_map[token] = line
            claims.append(("HH","GOV",token,line["out"]))
    row_recovered=0.
    sectors = set(self.dep)''')
    replace('    frac, nit = clear(claims, funding, sorted(sectors), fixed_full=full)',
            '    assert not full\n    CLR_RESERVE(self, y)\n    settled, nit = clear_rows(claims,funding,sorted(sectors),ORDER,old_map=old_map)')
    replace('    stock = sum(', '    rep_y += CLR_PASS(self, y)\n    stock = sum(')
    replace('    for p, q, i, a in claims:\n        paid = frac[p] * a;', '''    for (p,q,i,a),paid in zip(claims,settled):
        if i in bond_legs:
            self._dep_move(p,q,paid)
            self.row_bond_service[i] = paid
            continue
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
    replace('                avail = self.dep[d] - o.floor_frac',
            '                if PERSONAL_PRIORITY and y > 2026 and (d,ln["payee"],ln["item"]) == ("HH","GOV","income_tax"): continue\n                avail = self.dep[d] - o.floor_frac')
    if observe:
        replace("    row_recovered=0.", "    row_recovered=0.\n    self.row_recovery_cash=[]")
        replace(
            '                row_recovered+=paid',
            '                if p == "ROW":\n'
            '                    self.row_recovery_cash.append((y,p,q,line["item"],line["year"],paid))\n'
            '                row_recovered+=paid',
        )
    if capacity:
        replace("    funding = {s:", '    self.rowcap_clearing = dict(mode=CAPACITY, opening_actual=self.dep["ROW"],'
                ' opening_financing=self.fin[y].get("ROW",0.), restriction_open=o.get("rowcap_restricted",0.))\n'
                '    funding = {s:')
        replace("ORDER,old_map=old_map)", "ORDER,old_map=old_map,rowcap=self.rowcap_clearing)")
    import os
    # M24an (default OFF): the financial sector pays its current claims only from its own cash and same-year receipts,
    # by the same proportional rule as every other payer.  No new funding and no priority change.
    fin_cash=os.getenv("SPE_FIN_CASH","")
    if fin_cash not in ("","OWN"): raise ValueError("SPE_FIN_CASH must be OWN or unset")
    if fin_cash:
        replace('    sectors.discard("FIN")\n','')
    import Recovery
    import NativeClearing
    if Recovery.mode()=="NAME_REVERSED":
        replace('key=lambda l: (l["year"], l["payer"], l["payee"], l["item"])):',
                'key=lambda l: (l["year"], REV(l["payer"]), REV(l["payee"]), REV(l["item"]))):')
    elif Recovery.mode()=="PRO_RATA":
        a=source.index("        for it in range(100):"); b=source.index("if moved <= 1e-12: break",a)+len("if moved <= 1e-12: break")
        source=source[:a]+"        rep_y += PRO(self, y, outgo, CLOSURE, PERSONAL_PRIORITY)"+source[b:]
    ns=dict(fce.Engine.step.__globals__,CLOSURE=("CLR","UNID"),clear_rows=clear_rows,ORDER=order,CLR_RESERVE=NativeClearing.reserve,CLR_PASS=NativeClearing.pass_through,OLD=OLD,REV=Recovery.reversed_name,PRO=Recovery.pro_rata,old_destinations=old_destinations,
            PERSONAL_PRIORITY=bool(os.getenv("SPE_PERSONAL_TAX")),CAPACITY=capacity)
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
