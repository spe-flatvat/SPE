"""Replay engines for incremental-loan servicing (trn JPY nominal). Pure functions, no I/O.
pool_step  : the rule used by the fixed Work/Claude fin_credit.step (declining-balance, maturity=5), reproduced for replay.
cohort_step: candidate contractual schedule (equal principal instalments per origination cohort; FIFO payment).
Neither creates funds, extends maturity, refinances or forgives principal."""
from copy import deepcopy

def pool_step(inc, arrears, funds, maturity=5.0, lgd=0.5):
    """One year of the fixed pooled rule. Returns (paid, arrears_close, inc_close, scheduled, new_arrears, provision)."""
    if not 0 <= arrears <= inc + 1e-12:
        raise ValueError("Overdue principal must be part of outstanding principal")
    scheduled = min(inc - arrears, inc / maturity)
    due = scheduled + arrears
    paid = min(due, funds)
    arr = due - paid
    prin = min(paid, inc)
    new_arr = max(0.0, arr - arrears)
    return dict(paid=paid, arrears_close=arr, inc_close=inc - prin, scheduled=scheduled, due=due,
                new_arrears=new_arr, provision=lgd * new_arr)

def cohort_new():
    return dict(cohorts=[])          # list of dict(year, principal, paid, term, due_paid_to_date)

def cohort_step(state, year, draw, funds, term=5, lgd=0.5):
    """Contractual schedule: a cohort drawn in year y owes principal/term in each of y+1..y+term.
    Past-due amounts are carried (never cancelled) and served first-in-first-out before current instalments."""
    st = deepcopy(state)
    if year in [c["year"] for c in st["cohorts"]]:
        raise RuntimeError("duplicate cohort year %s" % year)
    due_now = 0.0
    past_due = {c["year"]: max(0.,c.get("due_cum",0.)-c["paid"]) for c in st["cohorts"]}
    for c in st["cohorts"]:
        k = year - c["year"]
        inst = c["principal"] / term if 1 <= k <= term else 0.0
        c["due_cum"] = c.get("due_cum", 0.0) + inst
        due_now += inst
    total_due_unpaid = sum(max(0.0, c["due_cum"] - c["paid"]) for c in st["cohorts"])
    paid = min(total_due_unpaid, funds); rem = paid
    ordered = sorted(st["cohorts"], key=lambda c: c["year"])
    for prior_only in (True,False):
        for c in ordered:
            owe = past_due[c["year"]] if prior_only else max(0.0,c["due_cum"]-c["paid"])
            applied = min(owe, rem)
            c["paid"] += applied
            rem -= applied
    arrears_close = sum(max(0.0, c["due_cum"] - c["paid"]) for c in st["cohorts"])
    inc_close_pre = sum(c["principal"] - c["paid"] for c in st["cohorts"])
    prev_arr = st.get("arrears_prev", 0.0)
    new_arr = max(0.0, arrears_close - prev_arr); st["arrears_prev"] = arrears_close
    if draw > 0:
        st["cohorts"].append(dict(year=year, principal=draw, paid=0.0, due_cum=0.0))
    inc_close = sum(c["principal"] - c["paid"] for c in st["cohorts"])
    not_yet_due = inc_close - arrears_close
    return dict(paid=paid, due_total=total_due_unpaid, instalment_due=due_now, arrears_close=arrears_close,
                inc_close=inc_close, not_yet_due=not_yet_due, new_arrears=new_arr, provision=lgd * new_arr), st
