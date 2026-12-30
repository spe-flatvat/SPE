"""Demand expectations and profitability weighting for the research investment rule."""


def target(signal, weight, legacy_target, capital, capacity, forecast, ratio, normal_use, user_cost_target):
    if signal is None or weight == 0:
        return legacy_target, {}

    realized, orders, prior_capacity, net_return, anchor_return = signal
    # Use only accepted information and limit the extrapolation of rationed orders.
    # Existing spare capacity serves projected sales before new expansion is sought.
    pressure = max(0.0, orders - realized)
    backlog = min(pressure, 0.3 * prior_capacity)
    expected_sales = forecast + weight * backlog
    spare = max(0.0, normal_use * capacity - forecast)
    demand_target = ratio * expected_sales / normal_use

    # Discount incremental investment by lagged net operating return. Screening
    # and credit limits remain in the funding engine. The floor stabilizes the
    # scale when the anchor operating surplus is close to zero.
    return_factor = min(1.0, max(0.0, net_return / max(0.01, anchor_return)))
    # The user-cost target gives the initial profitability envelope. A bounded
    # increase in expected sales moves that envelope only with observed returns.
    extra_sales = max(0.0, weight * backlog - spare)
    profitable_target = user_cost_target + ratio * extra_sales * return_factor
    incremental_target = max(0.0, min(demand_target, profitable_target) - legacy_target)
    effective_target = legacy_target + incremental_target * return_factor
    return effective_target, {
        "research_demand_pressure": pressure,
        "research_spare_output": spare,
        "research_expected_sales": expected_sales,
        "research_lagged_return": net_return,
        "research_return_factor": return_factor,
        "research_target_capital": effective_target,
        "research_incremental_target_capital": effective_target - legacy_target,
    }
