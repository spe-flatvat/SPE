"""Staged corporate allocation: opening plan -> external bank approval -> realised-cash settlement (contract waterfall) -> carry-over.
Pure, default OFF, never called by native. Units: trillion JPY. The decision order is explicit, so one set of funds can never be claimed twice."""
from math import isfinite

def _chk(*xs):
    for x in xs:
        if x is None or not isfinite(x): raise ValueError("missing or nonfinite")
        if x < 0: raise ValueError("negative")

def contract_due(cohorts, year, rate=0.2):
    """Scheduled cumulative due of a cohort = principal*min(1, rate*(year-cohort_year)); due now = that minus cumulative paid (arrears included).
    The 5-year linear rule is READ from the opening cohorts of the fixed Work and re-verified in the analysis."""
    if not (0 < rate <= 1): raise ValueError("bad rate")
    by = []
    for y, principal, paid in cohorts:
        _chk(principal, paid)
        if paid > principal + 1e-12: raise ValueError("paid above principal")
        by.append((y, max(0.0, principal * min(1.0, rate * max(0, year - y)) - paid)))
    return dict(by_cohort=by, total=sum(v for _, v in by))

def pay_oldest_first(cohorts, year, amount, rate=0.2):
    """Apply a payment to the oldest cohort first (observed order in the fixed Work). Returns the updated cohorts in the input order."""
    _chk(amount)
    due = dict(contract_due(cohorts, year, rate)["by_cohort"]); left = amount; add = {}
    for y in sorted(due):
        a = min(due[y], left); add[y] = a; left -= a
    new = [(y, p, paid + add.get(y, 0.0)) for y, p, paid in cohorts]
    total = sum(due.values()); spent = amount - left
    return dict(cohorts=new, spent=spent, unspent=left, arrears=total - spent)

def allocate(funds, due, planned_investment, rule):
    """Split ONE year's realised funds between contract principal and investment under an explicit order.
    CONTRACT_SENIOR: principal first (existing contract order), investment from the rest. PRO_RATA_ALL: equal fraction of both claims. INVEST_FIRST: diagnostic only."""
    if rule not in ("CONTRACT_SENIOR", "PRO_RATA_ALL", "INVEST_FIRST"): raise ValueError("unknown rule")
    _chk(funds, due, planned_investment)
    if rule == "CONTRACT_SENIOR": p = min(due, funds); i = min(planned_investment, funds - p)
    elif rule == "INVEST_FIRST": i = min(planned_investment, funds); p = min(due, funds - i)
    else:
        tot = due + planned_investment; f = min(1.0, funds / tot) if tot > 0 else 0.0; p = due * f; i = planned_investment * f
    return dict(principal=p, investment=i, arrears=due - p, leftover=funds - p - i, unfunded_investment=planned_investment - i)

def journal_principal(paid, due):
    """Double entry (assets +, liabilities -; all postings sum to zero). Unpaid principal stays a bank claim and a firm payable."""
    _chk(paid, due)
    if paid > due + 1e-12: raise ValueError("paid above due")
    return dict(postings=[("FIRM.DEP", -paid), ("FIRM.LOAN_LIAB", paid), ("BANK.LOAN", -paid), ("BANK.DEP_LIAB", paid)], arrears_claim=due - paid)

def roll_two_years(f1, f2, due1, sched2, plan1, plan2, rule):
    """Two consecutive years with FROZEN fund pools (a diagnostic, not an equilibrium): arrears of year 1 enter the due of year 2."""
    a = allocate(f1, due1, plan1, rule); due2 = sched2 + a["arrears"]; b = allocate(f2, due2, plan2, rule)
    return dict(principal=(a["principal"], b["principal"]), investment=(a["investment"], b["investment"]), total_principal=a["principal"] + b["principal"], total_investment=a["investment"] + b["investment"], arrears_end=b["arrears"])

def compatibility(left_null, residual):
    """Left-null combination of the residuals; it must vanish for a redundant equation set to be consistent."""
    if len(left_null) != len(residual): raise ValueError("length")
    return sum(a * b for a, b in zip(left_null, residual))

def classify_redundancy(compat, tol):
    c = abs(compat)
    return "CONSISTENT_REDUNDANCY" if c <= tol else ("INCOMPATIBLE" if c > 1e3 * tol else "MARGINAL")

def opening_plan(opening_usable, expected_cash, due, planned_investment, floor_room):
    """Opening-time plan. Uses only opening balances, the contract schedule and an expectation; never realised cash."""
    _chk(opening_usable, expected_cash, due, planned_investment, floor_room)
    avail = opening_usable + expected_cash; p = min(due, avail); own = min(planned_investment, avail - p)
    return dict(planned_principal=p, planned_investment_own=own, credit_request=max(0.0, planned_investment - own - floor_room))

def execute_credit(request, approval):
    _chk(request, approval); return min(request, approval)

def staged_year(opening_usable, expected_cash, realised_cash, due, planned_investment, floor_room, approval, rule):
    """Stage 1 plan (expectation) -> stage 2 external approval -> stage 3 settlement from realised funds only."""
    plan = opening_plan(opening_usable, expected_cash, due, planned_investment, floor_room); credit = execute_credit(plan["credit_request"], approval)
    _chk(realised_cash); funds = opening_usable + realised_cash + credit
    return dict(plan=plan, credit_executed=credit, funds=funds, alloc=allocate(funds, due, planned_investment, rule))
