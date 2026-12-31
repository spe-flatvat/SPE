"""Bounded reclassification of modeled property income and external cash."""
from types import FunctionType

import pandas as pd

CAPS = {
    "HH": ("2024i5_jp", "AF47", "AF45"),
    "NFC": ("2024i2_jp", "AF36", "AF35"),
    "FIN": ("2024i3_jp", "AF41", "AF40"),
}


def limits(root):
    values = {}
    for sector, (name, receive, pay) in CAPS.items():
        table = pd.read_csv(root / f"{name}.csv")
        table = table[table.sheet.eq("年度（１）") & table.period.eq(2024) & table.period_basis.eq("FY")].set_index("cell")
        values[sector] = tuple(float(table.at[cell, "value"]) / 1000 for cell in (receive, pay))
    return values


def match_property(ledger, envelope, nominal_gdp, gdp_reference, caps, deposit_rate, loan_rate):
    """Cut both legs of the CLR envelope before booking a matched direct claim."""
    income = {sector: list(amounts) for sector, amounts in envelope.items()}
    scale = nominal_gdp/gdp_reference
    fin_capacity = [v*scale for v in caps["FIN"]]
    requested = []
    for sector in ("HH", "NFC"):
        deposit = ledger._open[(sector, "DEP")][0]
        loan = ledger._open[(sector, "LOAN")][1]
        for payer, payee, instrument, rate, stock, ceiling, fin_index in (
            ("FIN", sector, "deposit", deposit_rate, deposit, caps[sector][0], 1),
            (sector, "FIN", "loan", loan_rate, loan, caps[sector][1], 0),
        ):
            modeled = max(stock, 0.)*rate
            amount = max(0., min(modeled, ceiling*scale, fin_capacity[fin_index],
                                  income[payer][1], income[payee][0]))
            income[payer][1] -= amount
            income[payee][0] -= amount
            fin_capacity[fin_index] -= amount
            ledger.pay(payer, payee, "direct_"+instrument+"_interest", amount)
            requested.append((payer,payee,instrument,stock,rate,modeled,amount))
    for sector, (received, paid) in income.items():
        ledger.pay("CLR", sector, "property_income_received", received)
        ledger.pay(sector, "CLR", "property_income_paid", paid)
    return requested


def own_cash_settler():
    """Keep Claude FIFO and proportional clearing, admit ROW own-funded repayment."""
    import fce
    from fce_api import settle_year

    scope = dict(fce.Engine.step.__globals__, CLOSURE=("CLR","UNID"))
    step = FunctionType(fce.Engine.step.__code__, scope, "step", fce.Engine.step.__defaults__)
    import os
    mode=os.getenv("SPE_NATIVE_ROW","")
    observe = bool(mode) and os.getenv("SPE_ROW_CASH_TRACE") == "1"
    capacity=os.getenv("SPE_ROW_CAPACITY","")
    if capacity and (capacity not in ("AUDIT","ON") or not observe):
        raise ValueError("ROW capacity requires the observed finite route")
    if mode:
        from NativeROW import engine_step
        order={"E1":"PROPORTIONAL","E2":"PROPORTIONAL","E3T":"TRADE","E3I":"INCOME"}[mode]
        step=engine_step("NO_OLD_PRIORITY" if os.getenv("SPE_DISCONTINUITY")=="NO_OLD_PRIORITY" else order, observe=observe, capacity=capacity)
    engine = type("OwnCashEngine", (fce.Engine,), {"step": step})
    if observe:
        from RowCashTrace import observed_settler
        return observed_settler(settle_year, engine)
    api = dict(settle_year.__globals__, Engine=engine)
    return FunctionType(settle_year.__code__, api, "settle_year", settle_year.__defaults__)


class FixedPointStep:
    """Short-memory acceleration of the same equations, with bounded trial step."""

    def __init__(self):
        self.x = []
        self.residual = []

    def update(self, guess, error):
        import numpy as np

        x = np.asarray(guess,dtype=float)
        r = np.asarray(error,dtype=float)
        standard = x + .35*r
        import os
        depth = int(os.getenv("SPE_RESEARCH_ANDERSON", "5") or 5)
        if not 5 <= depth <= 60:
            raise ValueError("SPE_RESEARCH_ANDERSON must be 5..60")
        self.x = (self.x + [x])[-depth:]
        self.residual = (self.residual + [r])[-depth:]
        if len(self.x) < 5:
            return standard.tolist()
        dr = np.diff(self.residual,axis=0).T
        dx = np.diff(self.x,axis=0).T
        gamma, *_ = np.linalg.lstsq(dr,r,rcond=1e-8)
        candidate = standard - (dx+.35*dr)@gamma
        if not np.isfinite(candidate).all() or candidate[0]<=0.:
            return standard.tolist()
        delta = candidate-x
        limit = 40.*max(float(np.max(np.abs(r))),1e-12)
        magnitude=max(float(np.max(np.abs(delta))),1e-12)
        return (x + delta*min(1.,limit/magnitude)).tolist()
