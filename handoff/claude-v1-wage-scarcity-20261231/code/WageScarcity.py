"""Research switches: wage reaction to labour tightness, and its link to desired capital.  All default OFF.

SPE_WAGE_SCARCITY=gamma       annual wage response to the previous year's labour tightness (0 < gamma <= 2)
SPE_WAGE_SCARCITY_DECAY=lam   speed at which the premium returns to the existing wage rule (0..1, default 0.2; assumption)
SPE_INVEST_WAGE=ON            desired capital responds to the premium (cost minimisation, elasticity sigma)

Labour tightness (a proxy, not an observed labour-market series) = labour needed to produce desired demand at the
first projection year's capital/output ratio, over labour supply, minus one:
    tight = (Yd / Yc) * ((K / Yc) / kappa0) ** (alpha/(1-alpha)) - 1,   Yc = capacity without the temporary event loss.
Goods excess demand that is due to capital being scarcer than in the reference year is thereby taken out.
    ln premium_t = max(0, (1-lam) * ln premium_(t-1) + gamma * max(0, tight_(t-1)))
The premium multiplies the existing nominal wage factor; prices and productivity are already in the existing rule.
Slack does not push wages below the existing rule (downward rigidity).
"""
import math
import os

ALPHA = 0.35
_raw = os.getenv("SPE_WAGE_SCARCITY", "")
GAMMA = float(_raw) if _raw else None
DECAY = float(os.getenv("SPE_WAGE_SCARCITY_DECAY") or 0.2)
LINK = os.getenv("SPE_INVEST_WAGE", "")
if GAMMA is not None and not 0.0 < GAMMA <= 2.0:
    raise ValueError("SPE_WAGE_SCARCITY must be in (0, 2]")
if not 0.0 <= DECAY <= 1.0:
    raise ValueError("SPE_WAGE_SCARCITY_DECAY must be in [0, 1]")
if LINK not in ("", "ON") or (LINK and GAMMA is None):
    raise ValueError("SPE_INVEST_WAGE must be ON (with SPE_WAGE_SCARCITY) or unset")
CURRENT = {"premium": 1.0}


def begin(year, prior):
    """Premium of `year` from the previous accepted row only.  Returns the columns to record."""
    CURRENT["premium"] = 1.0
    if GAMMA is None:
        return {}
    if year <= 2027:   # the 2026 anchor row has no projected demand: no reaction in the first year
        return dict(WS_premium=1.0, WS_tight_lag=0.0, WS_kappa0=0.0)
    demand = prior["research_desired_volume"] if "research_desired_volume" in prior else prior["desired_real"]
    capacity = prior["capacity"] / prior["capacity_disruption"]
    kappa = (prior["capital_open"] - prior.get("b10_damage", 0.0)) / capacity
    kappa0 = prior.get("WS_kappa0") or kappa
    tight = (demand / capacity) * (kappa / kappa0) ** (ALPHA / (1.0 - ALPHA)) - 1.0
    premium = math.exp(max(0.0, (1.0 - DECAY) * math.log(prior.get("WS_premium", 1.0)) + GAMMA * max(0.0, tight)))
    CURRENT["premium"] = premium
    return dict(WS_premium=premium, WS_tight_lag=tight, WS_kappa0=kappa0)


def capital_factors():
    """Multipliers on (user-cost target given labour, sales target given output)."""
    if not LINK:
        return 1.0, 1.0
    sigma = float(os.getenv("SPE_INVEST_SUBSTITUTION") or 1.0)
    return CURRENT["premium"] ** sigma, CURRENT["premium"] ** (sigma * (1.0 - ALPHA))
