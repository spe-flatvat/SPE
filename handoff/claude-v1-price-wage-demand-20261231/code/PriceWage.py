"""Research switches for price, wage, wealth and interest channels.  Every switch is OFF unless set.

All inputs are the accepted rows of earlier years plus the current-year price, which the price rule
itself forms from lagged states (and an explicit shock).  No later year is read.
"""
import math
import os

ANCHOR_INFLATION = math.log(1.02)   # 2% price target used as the neutral reference
BASE_POLICY = .015                  # policy rate behind the model's booked rates (Dec 2026 level)
BASE_DEPOSIT, BASE_LOAN = .0056, .0061
PASS_DEPOSIT, PASS_LOAN, PASS_GOV = .4, .7, 1.0   # pass-through of a policy-rate change
GOV_ADD = {}


def _num(name, lo, hi):
    raw = os.getenv(name, "")
    if not raw:
        return None
    value = float(raw)
    if not lo <= value <= hi:
        raise ValueError(f"{name} must be in [{lo},{hi}]")
    return value


RULE = _num("SPE_PW_RULE", 0., 4.)          # reaction coefficient on inflation (common to every policy)
SMOOTH = _num("SPE_PW_SMOOTH", 0., .95)
SMOOTH = .5 if SMOOTH is None else SMOOTH
RSTAR = _num("SPE_PW_RSTAR", -.02, .02) or 0.
SIGMA_C = _num("SPE_PW_RATE_C", 0., 3.) or 0.   # % consumption per 1pp real-rate gap
ETA_I = _num("SPE_PW_RATE_I", 0., 6.) or 0.     # % firm and housing investment per 1pp real-rate gap
THETA = _num("SPE_PW_WEALTH", 0., .1) or 0.     # spending out of a change in real deposits net of loans
EROSION = _num("SPE_PW_GOV_EROSION", 0., 1.) or 0.
ANCHOR = _num("SPE_PW_GOV_ANCHOR", 0., 1.) or 0.   # diagnostic: budgets fixed on the 2% price path (cumulative)
_wage = os.getenv("SPE_PW_WAGE", "")
WAGE = None
if _wage:
    beta, lam, gamma, alpha = (float(x) for x in _wage.split(","))
    if not (0 <= beta <= 1 and 0 <= lam <= 1 and 0 <= gamma <= .5 and 0 <= alpha <= 1):
        raise ValueError("SPE_PW_WAGE=beta,lambda,gamma,alpha out of range")
    WAGE = dict(beta=beta, lam=lam, gamma=gamma, alpha=alpha)
ACTIVE = any((RULE is not None, SIGMA_C, ETA_I, THETA, EROSION, ANCHOR, WAGE))


def gov_add(year):
    return GOV_ADD.get(year, 0.)


def begin(year, price_state, annual, share):
    """Parameters of year `year` from the accepted rows (annual[0] is 2026, annual[-1] the previous year)."""
    prior = annual[-1]
    lag = (math.log(prior["defl"] / annual[-2]["defl"]) if len(annual) >= 2 else ANCHOR_INFLATION)
    now = price_state["log_inflation"]
    out = dict(PW_infl_lag=lag, PW_infl=now)
    # ---- policy rate and booked rates
    delta = 0.
    if RULE is not None:
        target = max(0., RSTAR + ANCHOR_INFLATION + RULE * (lag - ANCHOR_INFLATION)) - BASE_POLICY
        delta = SMOOTH * prior.get("PW_delta", 0.) + (1. - SMOOTH) * target
        delta = max(-BASE_POLICY, min(.08, delta))
    out["PW_delta"] = delta
    out["PW_policy_rate"] = BASE_POLICY + delta
    out["PW_dep_add"] = max(-BASE_DEPOSIT, PASS_DEPOSIT * delta)
    out["PW_loan_add"] = max(-BASE_LOAN, PASS_LOAN * delta)
    previous = prior.get("PW_gov_add", 0.)
    out["PW_gov_add"] = previous + share * (PASS_GOV * delta - previous)
    GOV_ADD[year] = out["PW_gov_add"]
    # ---- real policy rate relative to the neutral rate: the interest channel
    gap = max(-.03, min(.03, out["PW_policy_rate"] - lag - RSTAR))
    out["PW_rate_gap"] = gap
    out["PW_c_factor"] = 1. - SIGMA_C * gap
    out["PW_inv_factor"] = 1. - ETA_I * gap
    # ---- real value of deposits net of loans (purchasing power of liquid wealth)
    ref = annual[0]
    wealth_ref = (ref.get("DEP_HH", prior.get("DEP_HH", 0.)) - ref.get("LOAN_L_HH", prior.get("LOAN_L_HH", 0.))) / ref["defl"]
    if "PW_wealth_ref" in prior:
        wealth_ref = prior["PW_wealth_ref"]
    elif "DEP_HH" not in ref:
        wealth_ref = None
    real_wealth = ((prior["DEP_HH"] - prior["LOAN_L_HH"]) / price_state["adjusted_deflator"]) if "DEP_HH" in prior else None
    if wealth_ref is None and real_wealth is not None:
        wealth_ref = real_wealth
    if wealth_ref is not None:
        out["PW_wealth_ref"] = wealth_ref
    add_real = THETA * (real_wealth - wealth_ref) if real_wealth is not None else 0.
    out["PW_wealth_add_real"] = add_real
    out["PW_wealth_add_nominal"] = add_real * price_state["adjusted_deflator"]
    # ---- wage: error correction towards a productivity target, partial current-year price pass-through
    if WAGE:
        w = WAGE
        omega_prev = prior.get("PW_omega", 1.)
        prod_1 = prior.get("PW_prod", 1.)
        prod_2 = annual[-2].get("PW_prod", 1.) if len(annual) >= 2 else 1.
        slack = 0.
        if "research_desired_volume" in prior or "desired_real" in prior:
            slack = prior.get("research_desired_volume", prior.get("desired_real")) / prior["capacity"] - 1.
        slack = max(-.10, min(.10, slack))
        step = (w["alpha"] * math.log(prod_1 / prod_2) + w["lam"] * (w["alpha"] * math.log(prod_1) - math.log(omega_prev))
                - (1. - w["beta"]) * (now - ANCHOR_INFLATION) + w["gamma"] * slack)
        out["PW_omega"] = omega_prev * math.exp(step)
        out["PW_labour_gap_lag"] = slack
    # ---- nominal budgets set at the target price rise: surprise inflation lowers real public purchases
    factor = 1.
    if EROSION and now > ANCHOR_INFLATION:
        factor = math.exp(-EROSION * (now - ANCHOR_INFLATION))
    if ANCHOR:
        path = (600. / 580.) * 1.02 ** (year - 2026)
        factor *= min(1., path / price_state["adjusted_deflator"]) ** ANCHOR
    out["PW_gov_factor"] = factor
    return out
