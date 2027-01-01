"""M-25d research module: household housing demand from households, dwelling stock, income, price.  Default OFF.
Switch SPE_M25D_DEMAND=1 replaces the formal rule  desired = (HH_GFCF/HH_disposable) * permanent income  by
  H*  = kappa*H0 * (N/N0) * (y/y0)**eta_y * (p/p0)**(-eta_p) * (uc0/(uc0+x))**eta_p
  I*  = max(0, delta*H + lam * (gap if gap > 0 else u*gap)),   gap = H* - (H + s*unrepaired backlog)
  desired nominal = I* * capital-goods quote.
Units: model real prices.  N = general households (IPSS 2024 national projection, published before 2027),
y = permanent real income per household, p = capital-goods price / GDP deflator.  Base year of y and p is 2027
(first behavioural year), so 2027 desired investment does not depend on the policy or the risk case.
H is an auxiliary ledger rebuilt every call from ACCEPTED prior years only (no state, no look-ahead):
  H(t+1) = H(t)*(1-delta) + realised household formation - s*damage + s*repair,   s = H/K.
Disaster rebuilding keeps its existing channel; it is not ordered again here."""
import os

H0 = 431.0 * 24.34 / 27.56     # private dwelling net stock (2026Q2, 2020 chain) x household share of housing GFCF FY2024
UC0 = 0.049                    # assumed user cost (rate 1% + depreciation 5.6% - price trend 1.8%); used only by the shock
IPSS = {2020: 55705, 2025: 57273, 2030: 57732, 2035: 57262, 2040: 56080, 2045: 54416, 2050: 52607}  # thousand households


def par(name, default):
    v = os.getenv("SPE_M25D_" + name, "")
    return float(v) if v else default


def households(t):
    years = sorted(IPSS)
    if t <= years[-1]:
        a = max(y for y in years if y <= t)
        b = min(y for y in years if y >= t)
        n = IPSS[a] if a == b else IPSS[a] + (IPSS[b] - IPSS[a]) * (t - a) / (b - a)
    else:
        n = IPSS[2050] + (IPSS[2050] - IPSS[2045]) / 5.0 * (t - 2050)
    return n * (1.0 + par("HH_SHIFT", 0.0) * min(1.0, max(0.0, t - 2027) / 23.0))


def ledger(rows, t):
    """Opening dwelling stock and unrepaired household-dwelling backlog of year t from accepted years < t."""
    delta = par("DELTA", 0.056)
    stock, backlog, prior = H0, 0.0, {}
    for r in rows:
        y = int(r["year"])
        if 2027 <= y < t:
            prior[y] = r          # the last entry of a year is the accepted one
    for y in range(2027, t):
        r = prior[y]
        share = stock / float(r["b10_capital_open"])
        damage, repair = share * float(r["b10_damage"]), share * float(r["b10_repair"])
        stock = stock * (1.0 - delta) + float(r["capital_housing_real"]) - damage + repair
        backlog = max(0.0, backlog + damage - repair)
    return stock, backlog, prior


def demand(agent, t, income, deflator, iv, d, formal):
    delta, lam, kappa = par("DELTA", 0.056), par("LAMBDA", 0.1), par("KAPPA", 0.96)
    eta_y, eta_p, usable = par("ETA_Y", 0.5), par("ETA_P", 0.5), par("USABLE", 1.0)
    quote = float(iv.get("native_investment_quote", deflator))
    n = households(t)
    y = income / deflator / n
    p = quote / deflator
    stock, backlog, prior = ledger(agent.rows, t)
    if t == 2027:
        y0, p0 = y, p
    else:
        base = prior[2027]
        y0, p0 = float(base["M25D_income_per_household"]), float(base["M25D_relative_price"])
    y0, p0 = par("Y0", y0), par("P0", p0)   # optional common base for all policies (unset: each run's own 2027)
    shock = par("SHOCK_UC", 0.0)
    target = (kappa * H0 * (n / households(2027)) * (y / y0) ** eta_y * (p / p0) ** (-eta_p)
              * (UC0 / (UC0 + shock)) ** eta_p)
    gap = target - (stock + backlog)
    real = max(0.0, delta * stock + lam * (gap if gap > 0 else usable * gap))
    d.update(M25D_households=n, M25D_income_per_household=y, M25D_relative_price=p, M25D_stock_open=stock,
             M25D_target_stock=target, M25D_gap=gap, M25D_backlog=backlog, M25D_desired_real=real,
             M25D_desired_nominal=real * quote, M25D_formal_desired_nominal=formal,
             M25D_surplus_rate=1.0 - target / stock)
    return real * quote
