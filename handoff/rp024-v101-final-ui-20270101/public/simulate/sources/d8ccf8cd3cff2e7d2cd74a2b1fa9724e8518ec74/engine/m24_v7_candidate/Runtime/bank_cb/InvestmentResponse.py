"""Demand expectations and profitability weighting for the research investment rule.

SPE_INVEST_RETURN (default unset = unchanged):
  ONCE     apply the profitability factor once to each part of the demand increment.  The unchanged rule
           multiplies the part above the user-cost target by the factor twice (inside profitable_target and again
           on the whole increment).
  UNGATED  diagnostic only: factor fixed at 1, to measure how much the profitability gate holds investment back.
"""
import os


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
    mode = os.getenv("SPE_INVEST_RETURN", "")
    if mode not in ("", "ONCE", "UNGATED"):
        raise ValueError("SPE_INVEST_RETURN must be ONCE, UNGATED or unset")
    if mode == "UNGATED":
        return_factor = 1.0
    # The user-cost target gives the initial profitability envelope. A bounded
    # increase in expected sales moves that envelope only with observed returns.
    extra_sales = max(0.0, weight * backlog - spare)
    profitable_target = user_cost_target + ratio * extra_sales * return_factor
    incremental_target = max(0.0, min(demand_target, profitable_target) - legacy_target)
    effective_target = legacy_target + incremental_target * return_factor
    if mode == "ONCE":
        # The part up to the user-cost target is undiscounted so far; the part above it already carries the factor.
        below = max(0.0, min(demand_target, user_cost_target) - legacy_target)
        above = max(0.0, min(demand_target, profitable_target) - max(user_cost_target, legacy_target))
        effective_target = legacy_target + below * return_factor + above
    return effective_target, {
        "research_demand_pressure": pressure,
        "research_spare_output": spare,
        "research_expected_sales": expected_sales,
        "research_lagged_return": net_return,
        "research_return_factor": return_factor,
        "research_target_capital": effective_target,
        "research_incremental_target_capital": effective_target - legacy_target,
    }
