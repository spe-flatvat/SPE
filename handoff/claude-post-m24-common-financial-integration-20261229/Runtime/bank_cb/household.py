"""Household behaviour pure functions (trillion JPY).  Funds are never created: every outflow is bounded by cash income + existing assets;
in-kind benefits, imputed rent, unpaid accrued income and valuation gains are not cash.  Diagnostic coefficients are assumptions, not calibrated."""
import bank_credit as B
import fin_sector as F
CASH_KINDS = {"wage", "property_cash", "transfer_cash", "pension_cash", "business_cash"}
NON_CASH_KINDS = {"in_kind", "imputed_rent", "accrued_unpaid", "valuation_gain"}

def cash_income(items):
    """items: {kind: amount}.  Only cash kinds count; an unknown kind is an error (no silent monetisation)."""
    tot = 0.0
    for k, v in items.items():
        if k in CASH_KINDS: tot += v
        elif k not in NON_CASH_KINDS: raise ValueError(f"UNKNOWN_INCOME_KIND {k}")
    return tot

def permanent_income(history_recent_first, weights):
    """Weighted average of past/current CASH income (weights sum to 1; shorter history renormalises)."""
    n = min(len(history_recent_first), len(weights)); w = weights[:n]; s = sum(w)
    return sum(h * x for h, x in zip(history_recent_first[:n], w)) / s if s > 0 else 0.0

def funds_split(deposits, desired_consumption, living_months, precaution_factor):
    """Split deposits into living fund, precautionary saving and investable surplus.  The living fund is a reserve target,
    not a creation of funds and not forced consumption."""
    d = max(0.0, deposits); living = min(d, desired_consumption * living_months / 12.0)
    prec = min(d - living, desired_consumption * precaution_factor); inv = d - living - prec
    return dict(living=living, precaution=prec, investable=max(0.0, inv))

def consume_with_withdrawal(target, cash_income_, pools, debt_service=0.0):
    """Debt service (contractual) is paid first from cash, then from the pools in the given order; consumption is financed by the remaining cash,
    then by finite withdrawals in the pool order.  Unmet consumption is a forced reduction (not funded)."""
    cash = cash_income_; paid = min(debt_service, cash); cash -= paid; need_ds = debt_service - paid
    avail = [[n, max(0.0, a)] for n, a in pools]; draws = {}
    for p in avail:
        if need_ds <= 1e-15: break
        x = min(p[1], need_ds); p[1] -= x; need_ds -= x; paid += x; draws[p[0]] = draws.get(p[0], 0.0) + x
    fin = min(target, cash); short = target - fin
    for p in avail:
        if short <= 1e-15: break
        x = min(p[1], short); p[1] -= x; short -= x; fin += x; draws[p[0]] = draws.get(p[0], 0.0) + x
    return dict(financed=fin, unmet=target - fin, draws=draws, debt_paid=paid, debt_unpaid=debt_service - paid)

def bond_sale(wanted, holdings, buyer_cash, price):
    """Sale limited by holdings and by a confirmed buyer's settlement cash; returns executed units and the binding reason."""
    cap_h = max(0.0, holdings); cap_b = max(0.0, buyer_cash) / price if price > 0 else 0.0
    if buyer_cash <= 0: return dict(executed=0.0, reason="NO_BUYER")
    ex = min(wanted, cap_h, cap_b)
    return dict(executed=ex, reason="APPROVED" if ex >= wanted - 1e-12 else ("HOLDINGS" if cap_h <= cap_b else "BUYER_CASH"))

def asset_score(rate, tax, exp_loss, liquidity_cost, maturity_cost=0.0):
    """Net expected return after tax, expected loss, liquidity and maturity cost (diagnostic)."""
    return rate * (1.0 - tax) - exp_loss - liquidity_cost - maturity_cost

def prefer_bond(deposit_net, bond_net, hurdle):
    return bond_net - deposit_net > hurdle

def bond_purchase(wish, issuance_room, deposits, investable):
    """wish -> approved (<= issuance room, i.e. the existing fiscal issuance frame is not bypassed) -> executed (<= deposits and <= investable surplus)."""
    p = B.Pipeline(); p.register("hh", "wish", wish)
    ap = min(wish, max(0.0, issuance_room)); p.register("hh", "applied", wish); p.register("hh", "approved", ap)
    ex = min(ap, max(0.0, deposits), max(0.0, investable)); p.register("hh", "executed", ex)
    return dict(wish=wish, approved=ap, executed=ex, unmet=wish - ex)

def consume_entries(c, hh, firm): return [(hh, "DEP", "A", -c), (firm, "DEP", "A", c)]
def buy_entries(p, hh, gov): return [(hh, "DEP", "A", -p), (gov, "DEP", "A", p), (hh, "BOND", "A", p), (gov, "BOND", "L", p)]
def sell_entries(p, seller, buyer): return [(seller, "BOND", "A", -p), (seller, "DEP", "A", p), (buyer, "DEP", "A", -p), (buyer, "BOND", "A", p)]
def assert_unique(ids):
    seen = set()
    for i in ids:
        if i in seen: raise RuntimeError(f"DUPLICATE_CONSUMPTION_LINE {i}")
        seen.add(i)
Session = F.Session
