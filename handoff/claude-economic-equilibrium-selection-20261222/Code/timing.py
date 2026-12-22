"""Pure timing/information-set diagnostics for firm funds allocation and bank credit. Default OFF, trial inputs never mutated. None = unidentified (never zero-filled)."""
LIQ_MIN = 0.13159428651214328     # model parameter observed in fixed Work outputs (NOT the statutory reserve ratio)
LIQ_COST = 0.18159428651214327    # model parameter: liq_min + leakage 0.05

def free_liquidity(reserves, deposits, liq_min=LIQ_MIN):
    if reserves is None or deposits is None: return None
    return reserves - liq_min * deposits

def credit_cap_from_free(free, cost=LIQ_COST):
    if free is None: return None
    return max(0.0, free) / cost

def screen_dependence(r_open, d_open, r_screen, d_screen, liq_min=LIQ_MIN):
    """Decompose screen-time free liquidity into opening-information part and same-year flow part."""
    fo, fs = free_liquidity(r_open, d_open, liq_min), free_liquidity(r_screen, d_screen, liq_min)
    if fo is None or fs is None: return dict(free_open=fo, free_screen=fs, flow_part=None)
    return dict(free_open=fo, free_screen=fs, flow_part=fs - fo)

def plan_and_realise(open_deposit, expected_op, realised_op, due, wanted, credit_cap):
    """Contract-first with expectation-based plan (CANDIDATE, not adopted).
    plan: funds_exp=open_deposit+expected_op; P_plan=min(due,funds_exp); internal_plan=funds_exp-P_plan; request=max(0,wanted-internal_plan); C=min(request,max(0,cap)); I_plan=min(wanted,internal_plan+C).
    realise (only if realised_op given): funds_real=open_deposit+realised_op; P_real=min(due,funds_real); I_real=min(I_plan, funds_real-P_real+C); C_used=clip(I_real-(funds_real-P_real),0,C)."""
    for v in (open_deposit, due, wanted): 
        if v is None or v < 0: raise ValueError("invalid input")
    if credit_cap is None: raise ValueError("credit cap unidentified")
    if expected_op is None: raise ValueError("expected operating cash unidentified")
    if expected_op < 0 or (realised_op is not None and realised_op < 0): raise ValueError("negative cash")
    fe = open_deposit + expected_op; pp = min(due, fe); ip = fe - pp; req = max(0.0, wanted - ip); c = min(req, max(0.0, credit_cap)); iplan = min(wanted, ip + c)
    out = dict(funds_expected=fe, principal_plan=pp, internal_plan=ip, request=req, credit=c, investment_plan=iplan, funds_real=None, principal_real=None, arrears=None, investment_real=None, credit_used=None, unfunded_orders=None, expectation_error=None, closing_deposit=None)
    if realised_op is None: return out
    fr = open_deposit + realised_op; pr = min(due, fr); avail = fr - pr; ireal = min(iplan, avail + c); cu = min(c, max(0.0, ireal - avail))
    out.update(funds_real=fr, principal_real=pr, arrears=due - pr, investment_real=ireal, credit_used=cu, unfunded_orders=iplan - ireal, expectation_error=fr - fe, closing_deposit=fr - pr - (ireal - cu))
    return out

def pair_slope(d_principal, d_investment):
    """dI/dP between two solutions at identical GDP; None if dP == 0 (no allocation movement)."""
    if d_principal is None or d_investment is None or d_principal == 0: return None
    return d_investment / d_principal

def seed_branch_groups(cases):
    """cases: list of (seed, label). Returns dict label -> sorted unique seeds."""
    out = {}
    for s, l in cases: out.setdefault(l, set()).add(s)
    return {k: sorted(v) for k, v in out.items()}

def branch_spread(values):
    """max-min of a list of floats (None ignored); None if fewer than 2 numbers."""
    v = [x for x in values if x is not None]
    return None if len(v) < 2 else max(v) - min(v)

def rank_of(value, others):
    """1-based rank (1 = highest) of value among others+[value]."""
    return 1 + sum(o > value for o in others)
