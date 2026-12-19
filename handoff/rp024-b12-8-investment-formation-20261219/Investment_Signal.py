"""Dimensionless investment signal based on demand, realized sales and slack."""
import math


def realized_expansion(sales_growth, orders_growth, utilization):
    if not all(math.isfinite(x) for x in (sales_growth, orders_growth, utilization)):
        raise ValueError("Non-finite signal input")
    if not 0. <= utilization <= 1. + 1e-9:
        raise ValueError("Utilization outside the feasible interval")
    slack=max(0.,1.-utilization)
    return max(0.,min(sales_growth,orders_growth,utilization)-slack)
