"""Government real demand and foreign demand formation.  Research only; every switch is default OFF.

SPE_XD_WORLD   CSV (year,world_growth): real growth of world output.  Export orders in volume become
               X0 x (W_t / W_2027) ** ETA x (1 + SHARE) ** (t - 2027), X0 = the 2027 value of SPE_EXPORT_PATH_CSV.
               No domestic result of any year enters after 2027.
SPE_XD_ETA     elasticity of Japanese export orders to world output (default 1).
SPE_XD_SHARE   annual trend of Japan's share relative to world output (default 0; e.g. -0.01).
SPE_FX_PPP     lambda in [0,1].  Log yen price of foreign currency moves by lambda x (previous year's domestic inflation
               - reference foreign inflation).  It enters the export and import relative price and, with the
               existing pass-through weight 0.5, imported inflation.  External positions are NOT revalued.
SPE_FX_BOP     psi in [0,2].  The yen appreciates (log price of foreign currency falls) by psi x the previous year's
               (exports - imports) / nominal GDP, and depreciates symmetrically with a deficit.
SPE_PUBCAP     ON: public gross fixed capital formation = depreciation of the public capital stock plus a partial
               adjustment to a target stock that follows population with elasticity EPS.  Stock accumulates the
               previous year's executed government capital formation.
SPE_PUBCAP_K0  opening public fixed capital, real (default 785.3, SNA public fixed assets end-2023, 2015 chain).
SPE_PUBCAP_PHI adjustment speed (default 0.1).  SPE_PUBCAP_EPS population elasticity of the target (default 0).
"""
import csv
import math
import os

from ExportDemand import _path as _export_path

BASE_DEFL = 600.0 / 580.0
XD_WORLD = os.getenv("SPE_XD_WORLD", "")
ETA = float(os.getenv("SPE_XD_ETA", "") or 1.0)
SHARE = float(os.getenv("SPE_XD_SHARE", "") or 0.0)
LAM = float(os.getenv("SPE_FX_PPP", "") or 0.0)
PSI = float(os.getenv("SPE_FX_BOP", "") or 0.0)
PUBCAP = os.getenv("SPE_PUBCAP", "")
K0 = float(os.getenv("SPE_PUBCAP_K0", "") or 785.3)
PHI = float(os.getenv("SPE_PUBCAP_PHI", "") or 0.1)
EPS = float(os.getenv("SPE_PUBCAP_EPS", "") or 0.0)

if PUBCAP not in ("", "ON"):
    raise ValueError("SPE_PUBCAP must be ON or unset")
if not (0.0 <= ETA <= 3.0 and -0.05 <= SHARE <= 0.05 and 0.0 <= LAM <= 1.0):
    raise ValueError("external demand switch out of range")
if not 0.0 <= PSI <= 2.0:
    raise ValueError("SPE_FX_BOP out of range")
if not (300.0 <= K0 <= 2000.0 and 0.01 <= PHI <= 1.0 and 0.0 <= EPS <= 2.0):
    raise ValueError("public capital switch out of range")
if (os.getenv("SPE_XD_ETA") or os.getenv("SPE_XD_SHARE")) and not XD_WORLD:
    raise ValueError("SPE_XD_ETA / SPE_XD_SHARE need SPE_XD_WORLD")
if (os.getenv("SPE_PUBCAP_K0") or os.getenv("SPE_PUBCAP_PHI") or os.getenv("SPE_PUBCAP_EPS")) and not PUBCAP:
    raise ValueError("SPE_PUBCAP_* need SPE_PUBCAP=ON")
if XD_WORLD and os.getenv("SPE_EXPORT_DEMAND") != "PATH":
    raise ValueError("SPE_XD_WORLD starts from SPE_EXPORT_DEMAND=PATH")

FX = {}       # year -> yen price of foreign currency, 2027 = 1
TRACE = {}    # year -> diagnostics written to the annual row
BALANCE = {}  # year -> previous year's (exports - imports) / nominal GDP
_BASE = {}


def _world():
    g = {}
    for r in csv.DictReader(open(XD_WORLD, encoding="utf-8")):
        g[int(r["year"])] = float(r["world_growth"])
    return g


_W = _world() if XD_WORLD else {}


def world_index(year):
    w = 1.0
    for y in range(2028, year + 1):
        w *= 1.0 + _W[y]
    return w


def real_orders(year, base_ratio):
    """Foreign demand in volume before the relative price; uses no model outcome."""
    w = world_index(year)
    v = _export_path()[2027] * w ** ETA * (1.0 + SHARE) ** (year - 2027)
    TRACE.setdefault(year, {}).update(EG_world_index=w, EG_export_demand_before_price=v)
    return v


def fx_step(year, previous_inflation, ref_log):
    """Return the change in log FX for this year; predetermined by last year's inflation."""
    if not (LAM or PSI):
        return 0.0
    change = LAM * (previous_inflation - ref_log) - (PSI * BALANCE[year] if PSI else 0.0) if year >= 2028 else 0.0
    FX[year] = FX.get(year - 1, 1.0) * math.exp(change)
    TRACE.setdefault(year, {})["EG_fx_index"] = FX[year]
    return change


def set_prior(year, prior):
    """Previous accepted year's external balance; used only by the following year."""
    if PSI:
        if int(prior["year"]) != year - 1:
            raise ValueError(("external balance history gap", year, prior["year"]))
        BALANCE[year] = (float(prior["X"]) - float(prior["M"])) / float(prior["gdp_nominal"]) if year >= 2028 else 0.0
        TRACE.setdefault(year, {})["EG_prior_balance"] = BALANCE[year]


def fx(year):
    return FX.get(year, 1.0)


def public_capital(rules, year, annual, population, deflator):
    """Replace the constant-in-real-terms government capital lines by a stock-based rule.

    Pure function of the accepted history: safe inside the within-year iteration."""
    if year == 2027:   # the first projected year calibrates the base, so it equals the current rule
        dep = sum(float(v["depreciation"]) for v in rules.values()) / deflator
        gross = sum(float(v["depreciation"]) + float(v["net_fixed_capital"]) for v in rules.values()) / deflator
        _BASE.update(dep=dep, gross=gross, delta=dep / K0, target=K0 + (gross - dep) / PHI, population=population)
    history = {int(r["year"]): r for r in annual if int(r["year"]) >= 2027}
    k = K0
    for y in range(2027, year):
        k = k * (1.0 - _BASE["delta"]) + float(history[y]["capital_government_real"])
    target = _BASE["target"] * (population / _BASE["population"]) ** EPS
    dep_real = _BASE["delta"] * k
    gross_real = max(0.0, dep_real + PHI * (target - k))
    for v in rules.values():
        old_dep = float(v["depreciation"])
        old_gross = old_dep + float(v["net_fixed_capital"])
        new_dep = old_dep * dep_real / _BASE["dep"]
        v["depreciation"] = new_dep
        v["net_fixed_capital"] = old_gross * gross_real / _BASE["gross"] - new_dep
    TRACE.setdefault(year, {}).update(EG_public_capital_open=k, EG_public_capital_target=target,
                                      EG_public_invest_desired_real=gross_real, EG_public_dep_real=dep_real,
                                      EG_public_invest_constant_rule_real=_BASE["gross"])
    return rules


def row(year):
    return TRACE.get(year, {})
