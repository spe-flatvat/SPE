"""Stock-linked external property income, generalised (Claude 2026-12-20).
Pure functions. Reproduces Work AssetIncome.asset_link when cap_mode='work', scale=1, shift=0, compounding=True.
Partial re-derivation on FIXED inputs (profit / operating surplus series): NOT an endogenous recalculation."""
import csv, copy
from dataclasses import dataclass, field, asdict

ITEMS = ("direct_dividend", "direct_reinvested", "direct_interest", "portfolio_bond_interest")

def load_table(path):
    with open(path, newline="") as f:
        return {(r["side"], r["income_item"]): (r["instrument"], float(r["opening_2025_end_trn"]), float(r["diagnostic_yield"])) for r in csv.DictReader(f)}

@dataclass
class Params:
    cap_mode: str = "work"          # work | none | os_index | signed_aftertax_index
    equity_yield_scale_asset: float = 1.0
    equity_yield_scale_liab: float = 1.0
    dividend_share_shift: float = 0.0   # added to rd/(rd+rr), both sides, clipped to [0,1]
    open_scale: float = 1.0         # scales opening direct-equity stocks (both sides)
    compounding: bool = True        # reinvested earnings added to next-year equity (accounting-consistent)
    index_ref_year: int = 2027
    first_cap_year: int = 2027

def new_state(table, p=None):
    p = p or Params()
    return dict(equity_asset=table["credit", "direct_dividend"][1] * p.open_scale, equity_liab=table["debit", "direct_dividend"][1] * p.open_scale, ref_os=None, ref_profit=None)

def step(state, year, table, p, os_total, profit_aftertax):
    """One year. os_total = os_nfc+os_fin ; profit_aftertax = os_total - corporate tax (all firms). Returns (new_state, records)."""
    st = copy.deepcopy(state); rec = []
    if year == p.index_ref_year and st["ref_os"] is None:
        st["ref_os"], st["ref_profit"] = os_total, profit_aftertax
    out = {}
    for side, key in (("credit", "equity_asset"), ("debit", "equity_liab")):
        _, _, rd = table[side, "direct_dividend"]; _, _, rr = table[side, "direct_reinvested"]
        sc = p.equity_yield_scale_asset if side == "credit" else p.equity_yield_scale_liab
        S = st[key]; total = S * (rd + rr) * sc
        d = rd / (rd + rr) + p.dividend_share_shift; d = min(1.0, max(0.0, d))
        cap_note = ""
        if side == "debit" and year >= p.first_cap_year:
            if p.cap_mode == "work":
                total_c = min(total, max(0.0, profit_aftertax)); cap_note = "work_aggregate_cap"
            elif p.cap_mode == "none":
                total_c = total
            elif p.cap_mode == "os_index":
                ref = st["ref_os"] if st["ref_os"] else os_total
                total_c = total * max(0.0, os_total / ref); cap_note = "operating_surplus_index"
            elif p.cap_mode == "signed_aftertax_index":
                ref = st["ref_profit"] if st["ref_profit"] else profit_aftertax
                total_c = total * (profit_aftertax / ref); cap_note = "after_tax_profit_index_signed"
            else: raise ValueError(p.cap_mode)
        else: total_c = total
        div = max(0.0, total_c) * d
        reinv = total_c - div                    # negative only in signed mode (loss reduces equity)
        out[side] = (S, div, reinv, total, total_c, cap_note)
        if p.compounding: st[key] = S + reinv
    for side in ("credit", "debit"):
        S, div, reinv, total, total_c, note = out[side]
        p_, q_ = ("ROW", "CLR") if side == "credit" else ("CLR", "ROW")
        rec.append(dict(year=year, side=side, payer=p_, payee=q_, item="direct_dividend", instrument="direct_equity", principal_open=S, accrual=div, cash=True, cap=note, uncapped_total=total))
        rec.append(dict(year=year, side=side, payer=p_, payee=q_, item="direct_reinvested", instrument="direct_equity", principal_open=S, accrual=reinv, cash=False, cap=note, uncapped_total=total))
        for it in ("direct_interest", "portfolio_bond_interest"):
            ins, stock, rate = table[side, it]
            rec.append(dict(year=year, side=side, payer=p_, payee=q_, item=it, instrument=ins, principal_open=stock, accrual=stock * rate, cash=True, cap="", uncapped_total=stock * rate))
    return st, rec

def run(years, table, p, os_series, profit_series):
    st = new_state(table, p); rows = []
    for y in years:
        st, r = step(st, y, table, p, os_series[y], profit_series[y]); rows += r
        for x in r:
            if x["item"] == "direct_reinvested": x["equity_close"] = st["equity_asset" if x["side"] == "credit" else "equity_liab"]
    return rows

def net_external(rows, year):
    a = sum(r["accrual"] for r in rows if r["year"] == year and r["side"] == "credit")
    l = sum(r["accrual"] for r in rows if r["year"] == year and r["side"] == "debit")
    return a, l, a - l
