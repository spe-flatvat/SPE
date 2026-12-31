"""Financial-corporation (FIN) credit supply, liquidity, capital and income attribution. Pure functions, trn JPY nominal.
credit demand -> screening (borrower, capital, liquidity) -> approval -> execution (loan + deposit creation) -> settlement
-> repayment / arrears / provision, plus capital-constrained dividends. No unlimited lending, no central-bank top-up, no forced debt cancellation.
All regulatory-type parameters are diagnostic assumptions (not observed)."""
from copy import deepcopy
from NativeReproduction import ENABLED
from fin_reproduction import free_liquidity_screen, loan_creation, loan_repayment, reserve_roll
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
    reserve_open = s["reserves"]
    import NativeClosure   # M24y (default OFF)
    refi_nfc = 0.
    npl_rs_open = NativeClosure.rescheduled_not_due(s)
    npl_open_nfc = s["arrears_nfc"] + npl_rs_open
    if NativeClosure.on("SPE_BANK_REFI") and "cohort_year" in x:
        refi_nfc = NativeClosure.refinance(s, p["lev_nfc"], p["maturity"], x["cohort_year"])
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

    contracts = {}
    for sector in ("hh", "nfc"):
        if "cohort_year" in x:
            from credit_engine import cohort_new, cohort_step
            contractual, state = cohort_step(
                s.get("cohorts_" + sector, cohort_new()), x["cohort_year"], 0.,
                x[sector + "_funds"], int(p["maturity"]), p["loss_given_arrears"])
            s["cohorts_" + sector] = state
            contracts[sector] = contractual["paid"], contractual["arrears_close"], contractual["instalment_due"]
        else:
            contracts[sector] = serve(s["inc_"+sector], s["arrears_"+sector], x[sector+"_funds"])
    paid_hh, arr_hh, sched_hh = contracts["hh"]
    paid_nfc, arr_nfc, sched_nfc = contracts["nfc"]
    prin_hh = min(paid_hh, s["inc_hh"]); prin_nfc = min(paid_nfc, s["inc_nfc"])    # principal destroyed with deposits
    s["inc_hh"] -= prin_hh; s["inc_nfc"] -= prin_nfc; s["loans_hh"] -= prin_hh; s["loans_nfc"] -= prin_nfc; s["deposits"] -= prin_hh + prin_nfc
    rs_close = NativeClosure.rescheduled_not_due(s)
    # rescheduled (not yet due) principal stays non-performing: a new contract is not a cure and earns no provision release
    new_arrears = max(0.0, arr_hh - s["arrears_hh"]) + max(0.0, arr_nfc + rs_close - npl_open_nfc); s["arrears_hh"] = arr_hh; s["arrears_nfc"] = arr_nfc
    prior_provision = s["provision"]
    if "loss_other_target" in x:
        from NativeLoss import replacement_provision
        effect, private_provision, s["provision"] = replacement_provision(
            s["equity"], prior_provision, arr_hh + arr_nfc + rs_close, x["loss_other_target"])
        provision = effect["provision_change"]
        equity_screen = effect["equity_after"]
    else:
        provision = p["loss_given_arrears"] * new_arrears
        s["provision"] += provision
        equity_screen = s["equity"] - provision
    # screening
    s["other_loans"] = x.get("other_loans", s.get("other_loans", 0.))
    book_adjust = x.get("book_adjust", 0.)   # M24y: non-bank bond holdings out, bought pension assets in (0 when OFF)
    assets_pre = s["loans_hh"] + s["loans_nfc"] + s["bonds"] + s["reserves"] + s["other_loans"] + book_adjust
    cap_hh = max(0.0, p["lev_hh"] * x["hh_income"] - s["loans_hh"]); cap_nfc = max(0.0, p["lev_nfc"] * max(0.0, x["nfc_base"]) - s["loans_nfc"])
    nfc_limit = p["lev_nfc"] * max(0.0, x["nfc_base"]); partial = 0.
    if x.get("partial_cap") is not None:
        # floor on the room, on both sides of the limit (monotone): redraw up to min(principal repaid, maintenance)
        floor = max(0.0, min(prin_nfc, x["partial_cap"]))
        if floor > nfc_limit - s["loans_nfc"]:
            partial = floor; nfc_limit = s["loans_nfc"] + floor; cap_nfc = floor
    a_hh = min(x["demand_hh"], cap_hh); a_nfc = min(x["demand_nfc"], cap_nfc); borrower_limited = (a_hh < x["demand_hh"]) or (a_nfc < x["demand_nfc"])
    cap_capital = max(0.0, equity_screen / p["k_min"] - assets_pre) if p["k_min"] > 0 else float("inf")
    encumbered = p["leak"] * x.get("foreign_bank_stock",0.) + x.get("gov_purchase_encumbrance",0.)
    signed_liq = s["reserves"] - encumbered - p["liq_min"] * s["deposits"]
    if ENABLED:
        signed_liq = free_liquidity_screen(s["reserves"],encumbered,p["liq_min"],s["deposits"])
    import NativeBankLiquidity   # post-M24 C2 (default OFF)
    hqla = x.get("bank_bonds_open", 0.) if NativeBankLiquidity.hqla_on() else 0.
    from Research_Closure import HQLA_REALIZABLE_SHARE
    hqla_eligible_face = hqla
    hqla *= HQLA_REALIZABLE_SHARE
    reserve_only_liq = signed_liq
    signed_liq += hqla
    free_liq = max(0.0, signed_liq)
    if x.get("bank_cb_mode"):
        from NativeLiquidity import liquidity
        free_liq = liquidity(s["reserves"]+hqla,encumbered,p["liq_min"],s["deposits"],p["leak"])["free"]
    screening_reserves, screening_deposits = s["reserves"], s["deposits"]
    # R - leak*q >= liq_min*(D + q) after executing new credit q.
    liquidity_cost = p["leak"] + p["liq_min"]
    cap_liq = free_liq / liquidity_cost if liquidity_cost > 0 else float("inf")
    bank_cap = min(cap_capital, cap_liq); want = a_hh + a_nfc
    if p["existing_credit_frame_on"]: a_hh = a_nfc = 0.0; want = 0.0
    scale = 1.0 if want <= bank_cap or want == 0 else bank_cap / want
    a_hh *= scale; a_nfc *= scale; total = a_hh + a_nfc
    binding = "existing_frame" if p["existing_credit_frame_on"] else ("none" if (scale == 1.0 and not borrower_limited) else ("capital" if (scale < 1.0 and cap_capital <= cap_liq) else ("liquidity" if scale < 1.0 else "borrower")))
    choice = None
    if "choice_mode" in x:
        from NativeChoice import portfolio
        raw_liquidity = s["reserves"] + hqla - encumbered - p["liq_min"] * s["deposits"]
        if NativeBankLiquidity.gov_screen_reserve():
            x = dict(x, gov_reserve_liquidity=raw_liquidity - hqla)
        duration = NativeBankLiquidity.irr_duration()
        if duration is not None:
            x = dict(x, gov_rate_risk_room=max(0., 0.20 * max(0., equity_screen) / (duration * 0.01) - x["bank_bonds_open"] - x.get("research_pledged_open", 0.)))
        x = dict(x, signed_debt_room=(nfc_limit if partial else p["lev_nfc"] * x["nfc_base"]) - s["loans_nfc"],
                 debt_nfc_at_screen=s["loans_nfc"], debt_nfc_limit=nfc_limit if partial else p["lev_nfc"] * x["nfc_base"])
        approved, trace, meta = portfolio(x, p, assets_pre, equity_screen, raw_liquidity,
                                          {"HH":cap_hh,"NFC":cap_nfc})
        a_hh, a_nfc = approved["HH"], approved["NFC"]
        total = a_hh + a_nfc
        binding = "portfolio"
        choice = dict(bank=approved["ROW"], gov=approved.get("GOV",0.), trace=trace, meta=meta)
    s["loans_hh"] += a_hh; s["loans_nfc"] += a_nfc; s["inc_hh"] += a_hh; s["inc_nfc"] += a_nfc; s["deposits"] += total      # loan creates deposit
    if "cohort_year" in x:
        for sector, draw in (("hh",a_hh),("nfc",a_nfc)):
            if draw > 0.:
                s["cohorts_" + sector]["cohorts"].append(
                    dict(year=x["cohort_year"], principal=draw, paid=0., due_cum=0.))
            cohort_balance = sum(c["principal"]-c["paid"] for c in s["cohorts_"+sector]["cohorts"])
            if abs(cohort_balance - s["inc_" + sector]) > 1e-8:
                raise ValueError("cohort and borrower principal differ")
    leak = p["leak"] * total; s["reserves"] -= leak                                                                        # settlement outside modelled sectors (memo)
    if ENABLED:
        creation=loan_creation(total,p["liq_min"],p["leak"])
        recovery=loan_repayment(prin_hh+prin_nfc,p["liq_min"])
        s["reserves"]=reserve_roll(reserve_open,
                                   x["cash_net_fin"],-creation["d_reserves"]-recovery["d_reserves"])
    interest_new = (p["rate_hh"] * (s["inc_hh"]) + p["rate_nfc"] * (s["inc_nfc"])); dep_int_new = p["rate_dep"] * (s["inc_hh"] + s["inc_nfc"])
    net_int_new = interest_new - dep_int_new
    # capital-constrained dividends; unpaid dividends are payable (never cancelled)
    pre_equity = s["equity"] + x["retention_fin"] + x["div_declared_fin"] + net_int_new - provision      # before paying dividends
    assets_post = s["loans_hh"] + s["loans_nfc"] + s["bonds"] + s["reserves"] + s["other_loans"] + book_adjust
    headroom = max(0.0, pre_equity - p["k_min"] * assets_post)
    due_div = x["div_declared_fin"] + s["div_payable"]
    div_limit = min(due_div, headroom)
    if "settled_dividends" in x:
        # On-us scope: the dividend never left reserves; only the requirement on the new deposit is restored.
        cash_before_dividend = s["reserves"] + (p["liq_min"] * x["settled_dividends"] if x.get("onus") else x["settled_dividends"])
        dividend_liquidity = max(0., cash_before_dividend + hqla - encumbered - p["liq_min"] * s["deposits"])
        div_limit = min(div_limit, dividend_liquidity)
    div_paid = x.get("settled_dividends", div_limit)
    s["div_payable"] = due_div - div_paid
    if x.get("bank_cb_mode"):
        # Retention already deducts the full declaration. Settling the resulting
        # payable moves cash and debt with no second charge to equity.
        pre_equity -= x["div_declared_fin"]
        post_headroom = max(0., pre_equity - p["k_min"] * assets_post)
        div_limit = min(div_limit, post_headroom)
        s["equity"] = pre_equity
    else:
        s["equity"] = pre_equity - div_paid
    out = dict(demand_hh=x["demand_hh"], demand_nfc=x["demand_nfc"], approved_hh=a_hh, approved_nfc=a_nfc, approved_total=total, rejected=x["demand_hh"] + x["demand_nfc"] - total,
               binding=binding, cap_borrower_hh=cap_hh, cap_borrower_nfc=cap_nfc, cap_capital=cap_capital, cap_liquidity=cap_liq, deposits_created=total, deposits_destroyed=prin_hh + prin_nfc,
               principal_repaid=prin_hh + prin_nfc, principal_hh=prin_hh, principal_nfc=prin_nfc, scheduled_due=sched_hh + sched_nfc,
               scheduled_hh=sched_hh, scheduled_nfc=sched_nfc,
               arrears_hh_close=arr_hh, arrears_nfc_close=arr_nfc,
               normal_hh_close=s["inc_hh"]-arr_hh, normal_nfc_close=s["inc_nfc"]-arr_nfc, new_arrears=new_arrears, arrears_close=s["arrears_hh"] + s["arrears_nfc"], provision=provision,
               reserve_leak_memo=leak, net_interest_new=net_int_new, fisim_margin_not_added=0.0, dividends_declared=x["div_declared_fin"], dividends_paid=div_paid, dividend_limit=div_limit, dividends_payable_close=s["div_payable"],
               equity_close=s["equity"], reserves_close=s["reserves"], deposits_close=s["deposits"], loans_hh_close=s["loans_hh"], loans_nfc_close=s["loans_nfc"], bonds_close=s["bonds"],
               incremental_loans_close=s["inc_hh"] + s["inc_nfc"], assets_close=assets_post, capital_ratio=s["equity"] / assets_post if assets_post else float("nan"), liquidity_ratio=s["reserves"] / s["deposits"] if s["deposits"] else float("nan"))
    if "nfc_base_current" in x:   # M24at: becomes next year's screening reference when this trial is committed
        s["screen_base_prior"] = x["nfc_base_current"]
    if NativeClosure.on("SPE_BANK_REFI"):
        s["refi_prior"] = dict(base=x["nfc_base"], cash=x.get("signed_operating_cash", x["nfc_funds"]))
    if any(NativeClosure.on(k) for k in NativeClosure.FLAGS):   # no extra columns when every switch is off
        out.update(refi_nfc=refi_nfc, rescheduled_not_due_nfc=NativeClosure.rescheduled_not_due(s), partial_limit_nfc=partial,
                   book_adjust=book_adjust)
    if x.get("bank_cb_mode"):
        out.update(signed_liquidity_at_screen=signed_liq,
                   signed_capital_at_screen=equity_screen-p["k_min"]*assets_pre,
                   proxy_at_screen=screening_reserves, deposits_at_screen=screening_deposits,
                   proxy_encumbered=encumbered, liq_min_parameter=p["liq_min"],
                   external_stock=x.get("foreign_bank_stock",0.),
                   **({"bank_bonds_liquid_at_screen": hqla, "bank_bonds_eligible_face": hqla_eligible_face, "signed_reserve_only_liquidity": reserve_only_liq}
                      if NativeBankLiquidity.hqla_on() else {}),
                   liquidity_cost_parameter=liquidity_cost, leakage_parameter=p["leak"],
                   retention_for_equity=x["retention_fin"], other_loans=s["other_loans"])
    if "loss_other_target" in x:
        from credit_loss import credit_capacity
        capacity = credit_capacity(equity_screen - p["k_min"]*assets_pre, free_liq,
                                   p["k_min"], liquidity_cost)
        out.update(loss_provision_open=prior_provision, loss_provision_close=s["provision"],
                   loss_private_provision=private_provision, loss_other_provision=x["loss_other_target"],
                   loss_capital_screen=equity_screen, loss_cash_effect=effect["cash_change"],
                   loss_capacity_joint=capacity["capacity"], loss_capacity_binding=capacity["binding"],
                   loss_hh_signed_room=p["lev_hh"]*x["hh_income"]-s["loans_hh"]+a_hh,
                   loss_nfc_signed_room=p["lev_nfc"]*x["nfc_base"]-s["loans_nfc"]+a_nfc)
    if choice is not None:
        out["choice"] = choice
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
