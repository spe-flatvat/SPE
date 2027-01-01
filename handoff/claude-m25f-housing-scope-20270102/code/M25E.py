"""M-25e research module (not part of the formal engine; every switch default OFF).

SPE_M25E_CAPITAL=1   capital is carried by asset class and dwelling services follow the dwelling stock.
SPE_M25E_COVENANT_B=1  the dividend covenant deducts only scheduled principal paid with own money (the part
                     refinanced in the previous accepted year is not a cash use).
SPE_M25E_FIRM=1      (needs CAPITAL) the firm rule works on productive capital B+N+G and market output and replaces
                     its own depreciation; government capital is given, dwellings are left to households.

Asset classes: B firm non-dwelling capital, N non-profit capital, H dwellings, G public capital.  B+N+G is the
productive capital of market output; H produces dwelling services.  The consolidated total is the sum of the four
and stays the single capital figure of the model.

Opening split  : ESRI fixed capital stock flash 2026Q2 (2020 chain, net) business 852.2, private dwellings 431.0,
                 public 793.1; the public-corporation part of public capital is moved to B; non-profit taken as a
                 fixed share of B (model investment share).
Depreciation   : identity (I - change in K) / K per class, scaled so that the opening aggregate rate equals the
                 model's 7.348 percent (research calibration, not a settled value).
Capacity       : 580 * D * [ (1-s) * A^(1/(1-s)) * L^(0.65/(1-s)) * (KP/KP0)^((0.35-s)/(1-s)) + s * H/H0 ]
                 s = observed imputed-rent share of GDP.  Opening factor shares (capital .35, labour .65) and the
                 aggregate non-labour growth rate are unchanged; only dwellings stop responding to labour.
Imputed rent   : share of GDP in year t = s * (H_open/H0) * (580 / previous real GDP), fixed before the year is
                 solved, so the service follows the stock and no later result is used.
"""
import os
from math import fsum

ESRI_BUSINESS, ESRI_DWELLINGS, ESRI_PUBLIC = 852.2, 431.0, 793.1
# Share of ESRI public capital held by general government; the rest is public corporations, which are NFC/FIN in
# the SNA.  Set so that general government depreciation matches its observed share of model depreciation (12.8%).
GG_OF_PUBLIC = 0.755
ESRI = dict(B=ESRI_BUSINESS + (1 - GG_OF_PUBLIC) * ESRI_PUBLIC, H=ESRI_DWELLINGS, G=GG_OF_PUBLIC * ESRI_PUBLIC)
NPISH_IN_B = 0.025
# B: business 11.91% blended with public corporations at the public rate 3.26%.
RATE = dict(B=0.1030, N=0.1030, H=0.0587, G=0.0326)
ALPHA = 0.35
BASE_REAL_GDP = 580.0
CTX = {}


def on():
    v = os.getenv("SPE_M25E_CAPITAL", "")
    if v not in ("", "1"):
        raise ValueError("SPE_M25E_CAPITAL must be 1 or unset")
    return v == "1"


def _triple(name, default):
    v = os.getenv(name, "")
    if not v:
        return default
    b, h, g = (float(x) for x in v.split(","))
    return dict(B=b, H=h, G=g)


def rates():
    t = _triple("SPE_M25E_DELTA", dict(B=RATE["B"], H=RATE["H"], G=RATE["G"]))
    for x in t.values():
        if not 0.0 <= x <= 0.2:
            raise ValueError("SPE_M25E_DELTA out of range")
    return dict(B=t["B"], N=t["B"], H=t["H"], G=t["G"])


def ensure(prod, growth):
    """Split the consolidated opening stock once."""
    if hasattr(prod, "asset"):
        return
    split = _triple("SPE_M25E_SPLIT", ESRI)
    scale = prod.capital / fsum(split.values())
    b = split["B"] * scale
    prod.asset = dict(B=b * (1 - NPISH_IN_B), N=b * NPISH_IN_B, H=split["H"] * scale, G=split["G"] * scale)
    prod.asset0 = dict(prod.asset)
    prod.damaged = dict(B=0.0, N=0.0, H=0.0, G=0.0)


def productive(stock):
    return stock["B"] + stock["N"] + stock["G"]


def year_start(growth, prod, params, annual):
    """Fix this year's imputed-rent share before the year is solved."""
    if not on():
        return
    ensure(prod, growth)
    for p in params:
        if "m25e_ratio0" not in p:
            p.update(m25e_ratio0=p["owner_service_ratio"], m25e_os0=p["owner_os_share"],
                     m25e_cfc0=p["owner_cfc_share"])
    s0 = params[0]["m25e_ratio0"]
    previous = float(annual[-1]["real_gdp"])
    mult = (prod.asset["H"] / prod.asset0["H"]) * (BASE_REAL_GDP / previous)
    rent = os.getenv("SPE_M25F_RENT", "")   # M-25f diagnostic only: keep the formal rent/GDP ratio (default OFF)
    if rent not in ("", "FIXED"):
        raise ValueError("SPE_M25F_RENT must be FIXED or unset")
    if rent:
        mult = 1.0
    for p in params:
        p["owner_service_ratio"] = s0 * mult
        p["owner_os_share"] = p["m25e_os0"] * mult
        p["owner_cfc_share"] = p["m25e_cfc0"] * mult
    CTX.update(s0=s0, s=s0 * mult, previous=previous)


def install(growth, params):
    """Wrap the production class.  Nothing changes unless the switch is set."""
    if not on():
        return
    base = growth.Production
    open0, close0 = base.open, base.close
    tfp = 0.0 if os.getenv("SPE_M25E_TFP", "") == "0" else 1.0

    def open_(self, year, labor, legacy_demand_core):
        ensure(self, growth)
        state = open0(self, year, labor, legacy_demand_core)
        if year == 2026:
            return state
        s = float(params["m25e_ratio0"])   # observed share, set by year_start
        if not 0.05 < s < 0.2:
            raise ValueError(("imputed-rent share out of range", s))
        alpha_m, beta_m = (ALPHA - s) / (1 - s), (1 - ALPHA) / (1 - s)
        if abs(fsum(self.asset.values()) - self.capital) > 1e-8:
            raise ValueError(("asset stocks do not sum to capital", year))
        delta = rates()
        dep = {a: delta[a] * self.asset[a] for a in self.asset}
        growth.DEPRECIATION = fsum(dep.values()) / self.capital
        k = self.capital
        damage = {a: state["damage"] * self.asset[a] / k for a in self.asset}
        kp = productive(self.asset) - productive(damage)
        housing_left = (self.asset["H"] - damage["H"]) / self.asset0["H"]
        exponent = 1.0 / (1.0 - s) if tfp else 1.0
        market = (1 - s) * state["technology"] ** exponent * state["labor_index"] ** beta_m * (
            kp / productive(self.asset0)) ** alpha_m
        output0 = growth.INITIAL_OUTPUT * state["disruption"]
        formal = state["capacity"]
        state["capacity"] = output0 * (market + s * housing_left)
        state.update(m25e_capacity_formal=formal, m25e_capacity_market=output0 * market,
                     m25e_capacity_housing=output0 * s * housing_left)
        CTX.update(year=year, dep=dep, damage=damage, capital=k, kp=productive(self.asset),
                   kp0=productive(self.asset0), market_fraction=market / (market + s * housing_left),
                   alpha_m=alpha_m)
        return state

    def close_(self, state, orders, desired, output, trace):
        initial = state["year"] == 2026
        before = dict(self.asset) if hasattr(self, "asset") else None
        close0(self, state, orders, desired, output, trace)
        if initial or before is None:
            return
        flow = state["m25e_flow"]
        dep = CTX["dep"]
        damage = CTX["damage"]
        for a in self.damaged:
            self.damaged[a] += damage[a]
        outstanding = fsum(self.damaged.values())
        repair = {a: (state["repair"] * self.damaged[a] / outstanding if outstanding > 1e-12 else
                      state["repair"] * before[a] / fsum(before.values())) for a in before}
        for a in self.damaged:
            self.damaged[a] = max(0.0, self.damaged[a] - repair[a])
        self.asset = {a: before[a] - dep[a] - damage[a] + flow[a] + repair[a] for a in before}
        residual = fsum(self.asset.values()) - self.capital
        if abs(residual) > 1e-8 or min(self.asset.values()) <= 0.0:
            raise ValueError(("asset roll-forward fails", state["year"], residual, self.asset))
        for a in before:
            trace.update({"m25e_%s_open" % a: before[a], "m25e_%s_dep" % a: dep[a],
                          "m25e_%s_damage" % a: damage[a], "m25e_%s_invest" % a: flow[a],
                          "m25e_%s_repair" % a: repair[a], "m25e_%s_close" % a: self.asset[a]})
        trace.update(m25e_rent_share=CTX["s"], m25e_asset_residual=residual)

    base.open, base.close = open_, close_
    try:
        import M25C
    except ImportError:
        return
    opened = M25C.open_year

    def open_year(year, caprow, backlog, annual):
        opened(year, caprow, backlog, annual)
        if not firm_on():
            return
        share = CTX["kp"] / CTX["capital"]   # dwelling damage and backlog do not enter the productive target
        M25C.CTX.update(damage=M25C.CTX["damage"] * share, backlog=M25C.CTX["backlog"] * share)
        M25C.ETA = CTX["alpha_m"]

    M25C.open_year = open_year


def firm_on():
    v = os.getenv("SPE_M25E_FIRM", "")
    if v not in ("", "1") or (v and not on()):
        raise ValueError("SPE_M25E_FIRM must be 1 or unset and needs SPE_M25E_CAPITAL=1")
    return v == "1"


def v0(formal):
    """Capital per unit of market output at the opening."""
    if not firm_on():
        return formal
    return CTX["kp0"] / ((1 - CTX["s0"]) * BASE_REAL_GDP)


def firm_inputs(capital, capacity, forecast, depreciation, share):
    """Restate the firm rule on productive capital and market output; own depreciation is replaced in full."""
    if not firm_on():
        return capital, capacity, forecast, depreciation
    own = CTX["dep"]["B"]
    return CTX["kp"], capacity * CTX["market_fraction"], forecast * (1 - CTX["s"]), own / share


def asset_flows(caprow, row, invest, public_recon, recon_extra):
    """Accepted formation by asset class; reconstruction orders are added by the repair schedule, not twice."""
    if not on():
        return
    private = 0.0 if not recon_extra else recon_extra["private_recon_delivered_real"]
    owner = 0.0 if not recon_extra else recon_extra.get("hh_recon_delivered_real", 0.0)
    flow = dict(B=row["capital_firm_real"] - (private - owner), N=row["capital_npish_real"],
                H=row["capital_housing_real"] - owner, G=row["capital_government_real"] - public_recon)
    if abs(fsum(flow.values()) - invest) > 1e-8:
        raise ValueError(("asset investment does not sum to accepted formation", fsum(flow.values()), invest))
    caprow["m25e_flow"] = flow


def covenant_scheduled(accepted):
    """Scheduled principal the dividend covenant deducts (accepted values of the previous year only)."""
    scheduled = float(accepted.get("scheduled_nfc", 0.0))
    v = os.getenv("SPE_M25E_COVENANT_B", "")
    if v not in ("", "1"):
        raise ValueError("SPE_M25E_COVENANT_B must be 1 or unset")
    if v:
        return max(0.0, scheduled - float(accepted.get("refi_nfc", 0.0) or 0.0))
    return scheduled


def hh_recon_mode():
    v = os.getenv("SPE_M25F_HH_RECON", "")
    if v not in ("", "1", "ALL") or (v and not on()):
        raise ValueError("SPE_M25F_HH_RECON must be 1, ALL or unset and needs SPE_M25E_CAPITAL=1")
    return v


def hh_recon_share(prod, damage):
    """Share of the private half of reconstruction ordered by owner-occupiers (M-25f, default OFF).

    Outstanding damage by class at the start of the year plus this year's damage allocated as in the roll-forward.
    "1": dwellings over privately owned classes (B, N, H); government damage is met by the public half.
    "ALL": dwellings over all classes (sensitivity)."""
    mode = hh_recon_mode()
    if not mode:
        return 0.0
    k = fsum(prod.asset.values())
    out = {a: prod.damaged[a] + damage * prod.asset[a] / k for a in prod.asset}
    base = fsum(out[a] for a in (("B", "N", "H") if mode == "1" else ("B", "N", "H", "G")))
    return out["H"] / base if base > 1e-12 else 0.0
