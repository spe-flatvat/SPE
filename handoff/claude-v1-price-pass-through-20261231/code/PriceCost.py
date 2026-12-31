"""Research switch: unit-labour-cost pass-through into the price level.  Default OFF.

SPE_PRICE_PASS=phi        total price response to a rise in real unit labour cost (0<phi<=1).
SPE_PRICE_PASS_INDEX=th   share of the pass-through price rise that nominal wages index to (0..1, default 0.5).
SPE_PRICE_PASS_SPEED=s    annual adjustment speed (default 0.5).
Only accepted rows of earlier years are read.
"""
import math
import os

EXISTING = 0.15      # cost response already in the inherited price rule (not added twice)
BAND = 0.05          # demand this far below capacity removes the pass-through
RESET = 0.5          # share of a surprise price rise the existing wage contract already leaves unindexed


def _num(name, lo, hi, default=None):
    raw = os.getenv(name, "")
    if not raw:
        return default
    value = float(raw)
    if not lo <= value <= hi:
        raise ValueError(f"{name} must be in [{lo},{hi}]")
    return value


PHI = _num("SPE_PRICE_PASS", EXISTING, 1.0)
INDEX = _num("SPE_PRICE_PASS_INDEX", 0.0, 1.0, 0.5)
SPEED = _num("SPE_PRICE_PASS_SPEED", 0.01, 1.0, 0.5)
_DQ = {}


def dq(year):
    return _DQ.get(year, 0.0)


def share(row):
    return (row["comp_total"] + row["employer_contribution"]) / row["gdp_nominal"]


def begin(year, prior):
    if PHI is None:
        return None
    q_prev = prior.get("PC_q", 0.0)
    ref, pressure, factor, target, q = prior.get("PC_ref"), 0.0, 1.0, 0.0, 0.0
    if year > 2027:
        ref = share(prior) if ref is None else ref
        pressure = math.log(share(prior) / ref) + (1.0 - INDEX) * q_prev
        desired = prior.get("research_desired_volume", prior.get("desired_real"))
        if desired is not None:
            factor = min(1.0, max(0.0, 1.0 + (desired / prior["capacity"] - 1.0) / BAND))
        target = (PHI - EXISTING) * factor * max(0.0, pressure)
        q = q_prev + SPEED * (target - q_prev)
    step = q - q_prev
    _DQ[year] = step
    out = dict(PC_q=q, PC_dq=step, PC_target=target, PC_pressure=pressure, PC_demand_factor=factor,
               PC_wage_factor=math.exp(-(1.0 - INDEX) * q + RESET * step))
    if ref is not None:
        out["PC_ref"] = ref
    return out
