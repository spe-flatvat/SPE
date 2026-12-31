"""Risk, return and finite sale decisions on the L3 same-year trial."""
from credit_choice import allocate, candidate, decide, hh_securities_purchase, sale_value

MODES = ("C1", "C2", "C3", "C4")
# Claude's diagnostic inputs used for ranking only; no booked interest.
LOAN = {"lo": (.005,.001,.02), "mid": (.01,0.,.005), "hi": (.015,0.,.001)}
KINDS = {"NFC":"DOMESTIC_LOAN_NFC", "HH":"DOMESTIC_LOAN_HH", "ROW":"EXTERNAL_CLAIM",
         "GOV":"GOV_BOND_BUY"}


def portfolio(x, p, assets, equity, raw_liquidity, limits):
    mode = x["choice_mode"]
    external = x["external_actual"]
    sold = x["sold_actual"]
    cost = p["liq_min"] + p["leak"]
    market = "government_voluntary" in x
    restored = x["government_purchase"] if market else 0.
    # The trial balance already includes the ROW purchase. Return it to the
    # shared budget exactly once. A sale releases liquidity via deposits.
    liquid = raw_liquidity + cost * (external+restored)
    capital = equity - p["k_min"] * (assets - external - restored)
    order = "FIXED" if mode == "C1" else "RETURN"
    standard = "ROBUST" if mode == "C3" else "CENTRAL"
    demand = dict(NFC=x["demand_nfc"], HH=x["demand_hh"], ROW=x["external_demand"])
    if market:
        demand["GOV"] = x["government_voluntary"]
    coupon = x["bond_coupon"]
    candidates = {}
    decisions = {}
    gov_cases = {}
    for name in dict.fromkeys((*demand, "GOV")):
        tests = {}
        for grade, (rate, funding, pd) in LOAN.items():
            import expbank
            wo_loss = .5
            cr = x.get("cr")
            if cr is not None and name in ("NFC", "GOV"):
                funding = expbank.RATE_DEP
                if name == "NFC":
                    rate = cr["quote"]
                    pd = {"lo": max(expbank.PD_LO, cr["p_cum"]), "mid": cr["p_cum"], "hi": expbank.PD_FLOOR}[grade]
                    wo_loss = {"lo": expbank.LGD, "mid": cr["loss_given"], "hi": expbank.LGD}[grade]
            elif expbank.risk_mode() == "BOOKED" and name in ("NFC", "GOV"):
                funding = expbank.RATE_DEP
                if name == "NFC":
                    rate = expbank.RATE_NFC
                    pd_mid = expbank.nfc_pd(x.get("nfc_arrears_open"), x.get("nfc_incremental_open"))
                    pd = {"lo": max(expbank.PD_LO, pd_mid), "mid": pd_mid, "hi": expbank.PD_FLOOR}[grade]
            local = name in limits
            scenarios = (
                [dict(p=1.-pd,recovered=1.,written_off=0.),
                 dict(p=pd,recovered=0.,written_off=wo_loss)] if local else None
            )
            args=dict(coupon_rate=rate if local else coupon if name=="GOV" else None,
                      coupon_basis=local or name=="GOV",maturity_years=p["maturity"] if local else None,
                      scenarios=scenarios,funding_rate=funding,liquidity_use=cost,
                      capital_use=p["k_min"],borrower_limit=limits.get(name))
            if name=="GOV":
                gov_cases[grade]=args
            tests[grade] = candidate(name,KINDS[name],demand.get(name,x["government_purchase"]),**args)
        candidates[name] = tests["mid"]
        decisions[name] = decide(tests["mid"], tests, mode=standard)
        import os
        if name == "ROW" and os.environ.get("SPE_EXT_HURDLE_WAIVER_DIAG") == "ON":
            # DIAGNOSTIC (default OFF, not adopted): upper-bound probe. The export claim has no coupon basis and no recovery scenario,
            # so its expected profit is 0 and the existing hurdle rejects it. This probe only waives that test at face price;
            # capital/liquidity limits, the common envelope and all booking rules stay unchanged.
            decisions[name] = dict(decisions[name], ok=True, reason="OK")
    gov = decisions["GOV"]["ev"]["lo" if standard=="ROBUST" else "mid"]
    fixed = [KINDS[k] for k in ("NFC","HH","ROW","GOV")]

    bank_mode = x.get("bank_mode", "")
    bank_screen = {}
    screened_limits = dict(limits)
    if bank_mode:
        from NativeBank import portfolio as bank_portfolio
        from bank_credit import credit_screen
        reason = "EXISTING_BORROWER_LIMIT"
        if bank_mode in ("L1", "L3"):
            screened_limits["NFC"], reason = credit_screen(
                min(demand["NFC"], limits["NFC"]), x.get("screen_cash", x["signed_operating_cash"]), p["maturity"],
                x["debt_nfc_at_screen"], x["debt_nfc_limit"])
        bank_screen = dict(bank_mode=bank_mode, signed_operating_cash=x["signed_operating_cash"],
                           signed_debt_room=x["signed_debt_room"], debt_nfc_at_screen=x["debt_nfc_at_screen"],
                           debt_nfc_limit=x["debt_nfc_limit"], bank_nfc_screened=min(demand["NFC"], screened_limits["NFC"]),
                           bank_nfc_screen_reason=reason)
        if "screen_cash" in x:
            bank_screen["screen_cash_prior"] = x["screen_cash"]

    def plan(liq, cap):
        if bank_mode:
            return bank_portfolio(demand, screened_limits, decisions, KINDS,
                                  mode, bank_mode, liq, cap, cost, p["k_min"])
        if market:
            from gov_bond_market import fin_voluntary
            proposal=fin_voluntary(demand["GOV"],[candidates[k] for k in demand if k!="GOV"],decisions,
                                   gov_cases,max(0.,liq),max(0.,cap),order=order,mode=standard,fixed_order=fixed)
            return proposal["alloc"],proposal["left_liq"],proposal["left_cap"]
        return allocate([candidates[k] for k in demand], decisions, max(0., liq), max(0., cap),
                        order=order, fixed_order=fixed, mode=standard)

    if market and "gov_rate_risk_room" in x:   # post-M24 sensitivity (default OFF)
        demand["GOV"] = min(demand["GOV"], x["gov_rate_risk_room"])
    if market and "gov_reserve_liquidity" in x:   # post-M24 control (default OFF): no liquidity relief for government
        narrow = plan(x["gov_reserve_liquidity"] + cost * (external+restored), capital)[0]
        demand["GOV"] = min(demand["GOV"], sum(a["approved"] for a in narrow if a["id"] == "GOV"))
    result, unused_liq, unused_cap = plan(liquid, capital)
    alone, _, _ = plan(liquid - p["liq_min"] * sold, capital - p["k_min"]*sold)
    no_sale = {a["id"]:a for a in alone}
    shadow = max((a["score"] for a in alone if a["reason"].startswith(("PARTIAL_LIQUIDITY","REJECT_LIQUIDITY"))
                  and a["requested"]>a["approved"] and a["profit_annual"]>0.), default=0.)
    eligible = sum(min(demand[k], candidates[k]["limit"]) for k in demand if decisions[k]["ok"])
    sale_need = max(0., (eligible * cost - (liquid - p["liq_min"] * sold)) / p["liq_min"])
    # Preserve the L3 sale rule for C1 (a change to ordering alone).
    wish = hh_securities_purchase(x["hh_headroom"], .05, coupon, 0.)
    limit = x["sale_limit"]
    sale = sale_value(sale_need, wish, limit, coupon, shadow)
    purchase = x["government_purchase"]
    before = min(max(0., liquid + p["liq_min"]*purchase)/cost,
                 max(0., capital + p["k_min"]*purchase)/p["k_min"])
    after = min(max(0.,liquid)/cost,max(0.,capital)/p["k_min"])
    bond = dict(id="GOV", kind=KINDS["GOV"], requested=purchase, approved=purchase,
                reason="EXISTING_RESIDUAL_PURCHASE_OUTSIDE_DISCRETIONARY_POOL",
                score=gov["per_liq"], profit_annual=gov["profit_annual"],
                exp_loss=0., liq_used=0., cap_used=0.)
    trace = [dict(a,rank=i+1,recovery_status=decisions[a["id"]]["ev"]["lo" if standard=="ROBUST" else "mid"]["status"],
                  diagnostic_only=True) for i,a in enumerate(result)]
    if not market:
        trace += [dict(bond,rank=0,recovery_status="COUPON_EXISTING",diagnostic_only=True)]
    meta = dict(liquidity_before=max(0., liquid), capital_before=max(0., capital),
                liquidity_after=unused_liq, capital_after=unused_cap,
                gov_residual_purchase=purchase, gov_capacity_reabsorbed=before-after,
                sale_shadow=shadow, sale_target=sale["q"] if sale["approve"] else 0.,
                sale_expected_coupon_cost=sale["forgone_income"], sale_expected_capacity_value=sale["capacity_value"],
                hh_willing=wish, sale_limit=limit, government_coupon=coupon)
    if bank_mode:
        meta["bank_screen"] = bank_screen
    meta["gov_allocated"] = next((a["approved"] for a in result if a["id"]=="GOV" and market),0.)
    return {a["id"]:a["approved"] for a in result}, trace, meta
