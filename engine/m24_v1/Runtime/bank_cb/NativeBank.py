"""Optional bank diagnostics within the existing annual portfolio trial."""
import bank_credit
from NativeReproduction import ENABLED
from fin_reproduction import sequential_candidates


def portfolio(demand, limits, decisions, kinds, mode, branch, liquid, capital, cost, capital_cost):
    scores = {k: decisions[k]["ev"]["mid"]["per_liq"] for k in demand}
    ordered = list(demand)
    exclusions = {}
    if branch in ("L2B", "L3") or mode == "C2":
        exclusions = {k: decisions[k]["reason"] for k in demand if not decisions[k]["ok"]}
        ordered = bank_credit.order_by_score(scores, ids=[k for k in demand if k not in exclusions])
    elif branch == "L2A" and not decisions["ROW"]["ok"]:
        exclusions["ROW"] = decisions["ROW"]["reason"]
        ordered.remove("ROW")
    requested = {k: min(v, limits.get(k, v)) for k, v in demand.items()}
    volume = max(0., capital) / capital_cost
    import expbank
    prorata_mode = expbank.alloc_mode() == "PRORATA"
    if prorata_mode:
        allocation = expbank.prorata(requested, ordered, max(0., liquid), cost, volume)
    else:
        allocation = bank_credit.allocate(requested, ordered, max(0., liquid), cost, volume)
    if ENABLED and not prorata_mode:
        new, left = sequential_candidates(max(0.,liquid),max(0.,capital),
                                          [(k,requested[k]) for k in ordered],cost,capital_cost,native=True)
        for result in new:
            k=result["id"]
            if allocation["approved"][k] != result["approved"]:
                raise ValueError(("portfolio constraint changed",k))
            allocation["approved"][k]=result["approved"]
        allocation["liquidity_left"]=left[0]
    rows = []
    used = 0.
    for k in ordered + list(exclusions):
        approved = allocation["approved"][k]
        reason = allocation["reasons"][k]
        if k in exclusions:
            reason = exclusions[k]
        elif approved < requested[k] - 1e-12 and volume - used <= approved + 1e-12:
            reason = "REJECT_CAPITAL" if approved <= 1e-12 else "PARTIAL_CAPITAL"
        elif approved < demand[k] - 1e-12 and reason == "APPROVED":
            reason = "BORROWER_LIMIT"
        used += approved
        ref = decisions[k]["ev"]["mid"]
        rows.append(dict(id=k, kind=kinds[k], requested=demand[k], screened=requested[k],
                         approved=approved, reason=reason, score=scores[k],
                         profit_annual=ref["profit_annual"], exp_loss=ref["worst_loss"],
                         liq_used=approved * cost, cap_used=approved * capital_cost))
    return rows, max(0., allocation["liquidity_left"]), max(0., capital - used * capital_cost)
