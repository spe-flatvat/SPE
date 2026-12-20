"""Financial-corporation (FIN) credit supply, liquidity, capital and income attribution. Pure functions, trn JPY nominal.
credit demand -> screening (borrower, capital, liquidity) -> approval -> execution (loan + deposit creation) -> settlement
-> repayment / arrears / provision, plus capital-constrained dividends. No unlimited lending, no central-bank top-up, no forced debt cancellation.
All regulatory-type parameters are diagnostic assumptions (not observed)."""
from copy import deepcopy
P0 = dict(existing_credit_frame_on=False,   # True keeps the existing path: no new credit is created here
          lev_hh=2.0, lev_nfc=6.0,           # borrower limit: loans <= lev * income base (assumption)
          k_min=0.0371, liq_min=0.15,        # capital/assets and reserves/deposits minima (assumptions)
          leak=0.05,                         # share of new deposits settled with reserves outside the modelled sectors (assumption)
          maturity=5.0, loss_given_arrears=0.5, rate_hh=0.0048, rate_nfc=0.0061, rate_dep=0.0030)
def initial_state(equity, reserves, deposits, loans_hh, loans_nfc, bonds):
    return dict(equity=equity, reserves=reserves, deposits=deposits, loans_hh=loans_hh, loans_nfc=loans_nfc, bonds=bonds, inc_hh=0.0, inc_nfc=0.0,
                arrears_hh=0.0, arrears_nfc=0.0, provision=0.0, div_payable=0.0)
def step(x, p, s):
    """x: d_loans_hh_exist, d_loans_nfc_exist, d_bonds_exist, d_deposits_exist, cash_net_fin, retention_fin, div_declared_fin,
    demand_hh, demand_nfc, hh_income, nfc_base, hh_funds, nfc_funds. Returns (out, new_state); inputs not mutated."""
    p = {**P0, **p}; s = deepcopy(s)
    for k in ("d_loans_hh_exist", "d_loans_nfc_exist", "d_bonds_exist", "d_deposits_exist", "cash_net_fin", "retention_fin", "div_declared_fin", "demand_hh", "demand_nfc", "hh_income", "nfc_base", "hh_funds", "nfc_funds"):
        if k not in x: raise KeyError(k)
    if min(x["demand_hh"], x["demand_nfc"], x["div_declared_fin"], x["hh_funds"], x["nfc_funds"]) < 0: raise ValueError("negative amount where non-negative required")
    # existing path (unchanged)
    s["loans_hh"] += x["d_loans_hh_exist"]; s["loans_nfc"] += x["d_loans_nfc_exist"]; s["bonds"] += x["d_bonds_exist"]; s["deposits"] += x["d_deposits_exist"]
    s["reserves"] += x["cash_net_fin"]
    # repayment of incremental loans first (scheduled), limited by borrower funds; shortfall -> arrears (claim kept)
    def serve(inc, arrears, funds):
        if not 0 <= arrears <= inc:
            raise ValueError("Overdue principal must be part of outstanding principal")
        scheduled = min(inc - arrears, inc / p["maturity"])
        due = scheduled + arrears
        paid = min(due, funds)
        return paid, due - paid, scheduled

    paid_hh, arr_hh, sched_hh = serve(s["inc_hh"], s["arrears_hh"], x["hh_funds"])
    paid_nfc, arr_nfc, sched_nfc = serve(s["inc_nfc"], s["arrears_nfc"], x["nfc_funds"])
    prin_hh = min(paid_hh, s["inc_hh"]); prin_nfc = min(paid_nfc, s["inc_nfc"])    # principal destroyed with deposits
    s["inc_hh"] -= prin_hh; s["inc_nfc"] -= prin_nfc; s["loans_hh"] -= prin_hh; s["loans_nfc"] -= prin_nfc; s["deposits"] -= prin_hh + prin_nfc
    new_arrears = max(0.0, arr_hh - s["arrears_hh"]) + max(0.0, arr_nfc - s["arrears_nfc"]); s["arrears_hh"] = arr_hh; s["arrears_nfc"] = arr_nfc
    provision = p["loss_given_arrears"] * new_arrears; s["provision"] += provision
    # screening
    s["other_loans"] = x.get("other_loans", s.get("other_loans", 0.))
    assets_pre = s["loans_hh"] + s["loans_nfc"] + s["bonds"] + s["reserves"] + s["other_loans"]
    cap_hh = max(0.0, p["lev_hh"] * x["hh_income"] - s["loans_hh"]); cap_nfc = max(0.0, p["lev_nfc"] * max(0.0, x["nfc_base"]) - s["loans_nfc"])
    a_hh = min(x["demand_hh"], cap_hh); a_nfc = min(x["demand_nfc"], cap_nfc); borrower_limited = (a_hh < x["demand_hh"]) or (a_nfc < x["demand_nfc"])
    cap_capital = max(0.0, (s["equity"] - provision) / p["k_min"] - assets_pre) if p["k_min"] > 0 else float("inf")
    free_liq = max(0.0, s["reserves"] - p["liq_min"] * s["deposits"])
    # R - leak*q >= liq_min*(D + q) after executing new credit q.
    liquidity_cost = p["leak"] + p["liq_min"]
    cap_liq = free_liq / liquidity_cost if liquidity_cost > 0 else float("inf")
    bank_cap = min(cap_capital, cap_liq); want = a_hh + a_nfc
    if p["existing_credit_frame_on"]: a_hh = a_nfc = 0.0; want = 0.0
    scale = 1.0 if want <= bank_cap or want == 0 else bank_cap / want
    a_hh *= scale; a_nfc *= scale; total = a_hh + a_nfc
    binding = "existing_frame" if p["existing_credit_frame_on"] else ("none" if (scale == 1.0 and not borrower_limited) else ("capital" if (scale < 1.0 and cap_capital <= cap_liq) else ("liquidity" if scale < 1.0 else "borrower")))
    s["loans_hh"] += a_hh; s["loans_nfc"] += a_nfc; s["inc_hh"] += a_hh; s["inc_nfc"] += a_nfc; s["deposits"] += total      # loan creates deposit
    leak = p["leak"] * total; s["reserves"] -= leak                                                                        # settlement outside modelled sectors (memo)
    interest_new = (p["rate_hh"] * (s["inc_hh"]) + p["rate_nfc"] * (s["inc_nfc"])); dep_int_new = p["rate_dep"] * (s["inc_hh"] + s["inc_nfc"])
    net_int_new = interest_new - dep_int_new
    # capital-constrained dividends; unpaid dividends are payable (never cancelled)
    pre_equity = s["equity"] + x["retention_fin"] + x["div_declared_fin"] + net_int_new - provision      # before paying dividends
    assets_post = s["loans_hh"] + s["loans_nfc"] + s["bonds"] + s["reserves"] + s["other_loans"]
    headroom = max(0.0, pre_equity - p["k_min"] * assets_post)
    due_div = x["div_declared_fin"] + s["div_payable"]
    div_limit = min(due_div, headroom)
    if "settled_dividends" in x:
        cash_before_dividend = s["reserves"] + x["settled_dividends"]
        dividend_liquidity = max(0., cash_before_dividend - p["liq_min"] * s["deposits"])
        div_limit = min(div_limit, dividend_liquidity)
    div_paid = x.get("settled_dividends", div_limit)
    s["div_payable"] = due_div - div_paid
    s["equity"] = pre_equity - div_paid
    out = dict(demand_hh=x["demand_hh"], demand_nfc=x["demand_nfc"], approved_hh=a_hh, approved_nfc=a_nfc, approved_total=total, rejected=x["demand_hh"] + x["demand_nfc"] - total,
               binding=binding, cap_borrower_hh=cap_hh, cap_borrower_nfc=cap_nfc, cap_capital=cap_capital, cap_liquidity=cap_liq, deposits_created=total, deposits_destroyed=prin_hh + prin_nfc,
               principal_repaid=prin_hh + prin_nfc, principal_hh=prin_hh, principal_nfc=prin_nfc, scheduled_due=sched_hh + sched_nfc, new_arrears=new_arrears, arrears_close=s["arrears_hh"] + s["arrears_nfc"], provision=provision,
               reserve_leak_memo=leak, net_interest_new=net_int_new, fisim_margin_not_added=0.0, dividends_declared=x["div_declared_fin"], dividends_paid=div_paid, dividend_limit=div_limit, dividends_payable_close=s["div_payable"],
               equity_close=s["equity"], reserves_close=s["reserves"], deposits_close=s["deposits"], loans_hh_close=s["loans_hh"], loans_nfc_close=s["loans_nfc"], bonds_close=s["bonds"],
               incremental_loans_close=s["inc_hh"] + s["inc_nfc"], assets_close=assets_post, capital_ratio=s["equity"] / assets_post if assets_post else float("nan"), liquidity_ratio=s["reserves"] / s["deposits"] if s["deposits"] else float("nan"))
    return out, s
def attribute(paid, classes, holder_shares):
    """Attribute FIN property income paid to income classes (shares from SNA labels) and to final holders only where the class label
    identifies them (holder_shares: {class: {holder: share<=1}}). The remainder of each class is 'UNATTRIBUTED'. Conserves: sum(values)==paid."""
    tot = sum(classes.values()); res = {}
    for c, sh in classes.items():
        amt = paid * sh / tot; rem = amt
        for h, w in holder_shares.get(c, {}).items(): res[(c, h)] = amt * w; rem -= amt * w
        res[(c, "UNATTRIBUTED")] = rem
    return res
class Session:
    def __init__(self, p, s0): self.p = p; self.s = s0; self.hist = {}; self._t = None
    def trial(self, year, x):
        if year in self.hist: raise RuntimeError("duplicate commit year %s" % year)
        o, s2 = step(x, self.p, self.s); self._t = (year, o, s2); return o
    def commit(self):
        if self._t is None: raise RuntimeError("nothing to commit")
        y, o, s2 = self._t
        if y in self.hist: raise RuntimeError("duplicate commit year %s" % y)
        self.hist[y] = o; self.s = s2; self._t = None; return o
    def discard(self): self._t = None
