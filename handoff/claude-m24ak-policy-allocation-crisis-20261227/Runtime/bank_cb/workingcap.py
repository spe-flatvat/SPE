"""Common working-capital / expected operating cash / investable funds pure functions. Default OFF; never called by native.
Units: trillion JPY per year for flows, days for cycles (annual amount x days/365). None = unidentified."""
from math import isfinite
from contract import usable_opening_deposit

def _chk(*xs):
    for x in xs:
        if x is None: return False
        if not isfinite(x): raise ValueError("nonfinite")
    return True

def cash_outflows(sales, operating_profit):
    """Annual cash operating outflows proxy = sales - operating profit (flow, gross). Negative means inconsistent input."""
    if not _chk(sales, operating_profit): return None
    o = sales - operating_profit
    if o < 0 or sales < 0: raise ValueError("inconsistent sales/profit")
    return o

def coverage_floor(outflows, days):
    """Liquidity floor = days/365 x annual outflows (stock from flow, unit made explicit)."""
    if not _chk(outflows, days): return None
    if outflows < 0 or days < 0: raise ValueError("negative")
    return outflows * days / 365.0

def operating_floor(outflows_ex_contract, days, includes_contract):
    """Floor on operating outflows only; contract payments are deducted separately in fund_chain, so a floor that already contains them is rejected."""
    if includes_contract: raise ValueError("double count of contract payments")
    return coverage_floor(outflows_ex_contract, days)

def implied_coverage_days(floor, outflows):
    if not _chk(floor, outflows) or outflows <= 0: return None
    return floor / outflows * 365.0

def net_trade_credit_need(sales, receivable_days, cost, inventory_days, purchases, payable_days):
    """Net working capital need = receivables + inventory - payables (stocks from annual flows x days/365). May be negative (suppliers finance)."""
    if not _chk(sales, receivable_days, cost, inventory_days, purchases, payable_days): return None
    if min(sales, receivable_days, cost, inventory_days, purchases, payable_days) < 0: raise ValueError("negative")
    return sales * receivable_days / 365.0 + cost * inventory_days / 365.0 - purchases * payable_days / 365.0

def expected_cash(history, gdp_history, rule):
    """Expected operating cash from information available at the opening only: `history` holds PRIOR years' realised cash (oldest first)."""
    if rule not in ("LAST", "MEAN3", "LAST_GROWTH"): raise ValueError("unknown rule")
    if not history: return None
    if rule == "LAST": return history[-1]
    if rule == "MEAN3": h = history[-3:]; return sum(h) / len(h)
    if gdp_history is None or len(gdp_history) < 2: return None
    if gdp_history[-2] <= 0: raise ValueError("non-positive gdp")
    return history[-1] * gdp_history[-1] / gdp_history[-2]

def expectation_error(expected, realised):
    if not _chk(expected, realised): return None
    return realised - expected

def relative_error(expected, realised):
    e = expectation_error(expected, realised)
    return None if e is None or expected == 0 else e / expected

def plan_revision(expected, trial):
    return expectation_error(expected, trial)

def fund_chain(*, opening, restricted, floor, commitments, operating_cash, maintenance, expansion, legacy_room, approval):
    """Needed working capital (floor) -> available own funds -> funds after contract payments -> investment shortfall -> credit request.
    Approval is an input from the bank screen (never created here); only min(approval, request) enters the budget."""
    xs = (opening, restricted, floor, commitments, operating_cash, maintenance, expansion, legacy_room, approval)
    if not all(_chk(x) for x in xs): return None
    if min(opening, restricted, floor, commitments, maintenance, expansion, legacy_room, approval) < 0: raise ValueError("negative input")
    if restricted > opening: raise ValueError("restricted deposit above opening deposit")
    free = usable_opening_deposit(opening, restricted, floor)
    residual = free + operating_cash - commitments
    own = max(0.0, residual); planned = maintenance + expansion
    request = max(0.0, planned - own - legacy_room)
    return dict(opening_discretionary=free, funds_after_contracts=residual, unfunded_prior_uses=max(0.0, -residual), investment_self_funds=own, planned=planned,
                credit_request=request, credit_approval=approval, investment_budget=own + legacy_room + min(approval, request), investment_shortfall_after_own=max(0.0, planned - own))
