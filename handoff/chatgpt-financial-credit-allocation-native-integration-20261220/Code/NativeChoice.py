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
    # The trial balance already includes the ROW purchase. Return it to the
    # shared budget exactly once. A sale releases liquidity via deposits.
    liquid = raw_liquidity + cost * external
    capital = equity - p["k_min"] * (assets - external)
    order = "FIXED" if mode == "C1" else "RETURN"
    standard = "ROBUST" if mode == "C3" else "CENTRAL"
    demand = dict(NFC=x["demand_nfc"], HH=x["demand_hh"], ROW=x["external_demand"])
    coupon = x["bond_coupon"]
    candidates = {}
    decisions = {}
    for name in (*demand, "GOV"):
        tests = {}
        for grade, (rate, funding, pd) in LOAN.items():
            local = name in limits
            scenarios = (
                [dict(p=1.-pd,recovered=1.,written_off=0.),
                 dict(p=pd,recovered=0.,written_off=.5)] if local else None
            )
            tests[grade] = candidate(
                name, KINDS[name], demand.get(name, x["government_purchase"]),
                coupon_rate=rate if local else coupon if name == "GOV" else None,
                coupon_basis=local or name=="GOV", maturity_years=p["maturity"] if local else None,
                scenarios=scenarios, funding_rate=funding, liquidity_use=cost,
                capital_use=p["k_min"], borrower_limit=limits.get(name),
            )
        candidates[name] = tests["mid"]
        decisions[name] = decide(tests["mid"], tests, mode=standard)
    gov = decisions["GOV"]["ev"]["lo" if standard=="ROBUST" else "mid"]
    fixed = [KINDS[k] for k in ("NFC","HH","ROW")]

    def plan(liq, cap):
        return allocate([candidates[k] for k in demand], decisions, max(0., liq), max(0., cap),
                        order=order, fixed_order=fixed, mode=standard)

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
    trace += [dict(bond,rank=0,recovery_status="COUPON_EXISTING",diagnostic_only=True)]
    meta = dict(liquidity_before=max(0., liquid), capital_before=max(0., capital),
                liquidity_after=unused_liq, capital_after=unused_cap,
                gov_residual_purchase=purchase, gov_capacity_reabsorbed=before-after,
                sale_shadow=shadow, sale_target=sale["q"] if sale["approve"] else 0.,
                sale_expected_coupon_cost=sale["forgone_income"], sale_expected_capacity_value=sale["capacity_value"],
                hh_willing=wish, sale_limit=limit, government_coupon=coupon)
    return {a["id"]:a["approved"] for a in result}, trace, meta
