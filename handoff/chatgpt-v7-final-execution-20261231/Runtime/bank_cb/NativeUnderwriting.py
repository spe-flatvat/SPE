"""Record the accepted placement without changing allocations or postings."""
import os
from math import isclose
from fin_underwriting import UnderwritingLedger, bank_order, unraised

ENABLED = os.getenv("SPE_UNDERWRITING_AUDIT", "") == "ON"
TOL = 1e-8


def equal(a, b):
    if not isclose(a,b,rel_tol=0.,abs_tol=TOL):
        raise ValueError(("underwriting reconciliation",a,b))


class Audit:
    def __init__(self,params):
        self.book = UnderwritingLedger(enabled=True)
        self.liq_cost = params["liq_min"]+params["leak"]
        self.cap_cost = params["k_min"]
        self.candidate_rows = []
        self.market_rows = []

    def accept(self,year,choice,market,entries):
        rows, seen = [], set()
        liq, cap = (choice["meta"][k] for k in ("liquidity_before","capital_before"))
        for line in choice["trace"]:
            key = line["id"]
            if key in seen:
                raise ValueError("duplicate portfolio candidate")
            seen.add(key)
            test = bank_order(line["screened"],liq,cap,self.liq_cost,self.cap_cost)
            if key == "GOV":
                equal(test["approved"],line["approved"])
                equal(market["fin_actual"],line["approved"])
            after_liq,after_cap = liq-line["liq_used"],cap-line["cap_used"]
            if min(after_liq,after_cap)<-TOL:
                raise ValueError("shared bank capacity overspent")
            after_liq,after_cap = max(0.,after_liq),max(0.,after_cap)
            rows.append(dict(line,year=year,free_liquidity_before=liq,free_capital_before=cap,
                             free_liquidity_after=after_liq,free_capital_after=after_cap,
                             required_liquidity=test["required_liq"],liquidity_margin=test["margin_liq"],
                             pure_capacity_approval=test["approved"],pure_capacity_reason=test["reason"],
                             liquidity_cost=self.liq_cost,capital_cost=self.cap_cost))
            liq,cap = after_liq,after_cap
        if "GOV" not in seen and abs(market["fin_actual"]) > TOL:   # zero request has no candidate line
            raise ValueError("missing government portfolio candidate")
        equal(liq,choice["meta"]["liquidity_after"])
        equal(cap,choice["meta"]["capital_after"])
        result = unraised(market["above_frame"],market["unabsorbed"])
        equal(result["total"],market["unraised"])
        equal(market["reserves_added"],0.)
        equal(market["boj_underwriting"],0.)
        self.book.trial(year,dict(entries=entries,settled=market["settled"],counterfactual=False))
        try:
            self.book.commit()
        except Exception:
            self.book.discard()
            raise
        self.candidate_rows.extend(rows)
        self.market_rows.append(dict(market,year=year,audit_commits=1,automatic_funding=result["automatic_funding"]))
