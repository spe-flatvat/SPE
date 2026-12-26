"""Pure functions: bank interest on incremental cohorts, income -> equity -> next-year constraints.  Units trillion JPY.
None = unidentified (never zero-filled).  Default OFF.  Profit and interest NEVER raise the reserve proxy automatically; no fund creation, no residual plug."""

class IncomeError(Exception): pass

def eligible_cohort(origination_year, first_live_year):
    """Interest on the incremental path applies only to cohorts originated in live years; the stock existing at the 2026 anchor already carries its interest in the FIN accounts (no double count)."""
    return origination_year >= first_live_year

def incremental_interest(inc_stock, rate):
    if inc_stock is None or rate is None: return None
    if inc_stock < 0 or rate < 0: raise IncomeError("negative stock or rate")
    return inc_stock * rate

def margin_bounds(loan_rate, deposit_cost_upper):
    """(lower, upper) net margin on a unit of new loan whose deposit stays in the bank: deposit cost is only bounded above, so the point margin is unidentified."""
    if loan_rate is None: return (None, None)
    if deposit_cost_upper is None: return (None, loan_rate)
    return (loan_rate - deposit_cost_upper, loan_rate)

def interest_entries(amount):
    """Borrower pays interest from its deposit: DR borrower deposit (bank liability falls), CR bank interest income.  Balanced; reserves untouched."""
    if amount is None: return None
    return [("BORROWER_DEPOSIT", amount, "DR"), ("BANK_INTEREST_INCOME", amount, "CR")]

def settle_interest(accrued, paid_cash):
    if accrued is None or paid_cash is None: return None, "UNIDENTIFIED"
    if paid_cash < 0 or paid_cash > accrued + 1e-12: raise IncomeError("cash cannot exceed accrual or be negative")
    return accrued - paid_cash, ("PAID" if abs(accrued - paid_cash) < 1e-12 else "PARTIAL")

def required_reserve_release(cash_interest, liq_min):
    """Interest paid out of deposits lowers deposits, hence required reserves by liq_min x amount; the reserve proxy itself is unchanged."""
    if cash_interest is None or liq_min is None: return None
    return liq_min * cash_interest

def reserve_effect_of_profit(profit): return 0.0     # profit / retention never raise the reserve proxy automatically

def equity_update(equity_open, retention, provision, extra_pretax=0.0, tax_rate=None):
    """existing: close = open + retention - provision (exact in the fixed output).  Extra pre-tax income enters equity only when the tax is identified."""
    if None in (equity_open, retention, provision): return dict(without_extra=None, with_extra=None, extra_after_tax=None)
    base = equity_open + retention - provision
    if extra_pretax is None or tax_rate is None: return dict(without_extra=base, with_extra=None, extra_after_tax=None)
    after = extra_pretax * (1.0 - tax_rate); return dict(without_extra=base, with_extra=base + after, extra_after_tax=after)

def capital_status(equity, assets, k_min, request=0.0):
    if None in (equity, assets, k_min): return dict(ratio=None, free_capital=None, status="UNIDENTIFIED")
    free = equity - k_min * assets; need = k_min * request
    return dict(ratio=equity / assets, free_capital=free, status="NON_BINDING" if need <= free + 1e-12 else "BINDING")

def profit_chain(os_net, prop_received, prop_paid_nondiv):
    if None in (os_net, prop_received, prop_paid_nondiv): return None
    return os_net + prop_received - prop_paid_nondiv

def sector_remainder(total, parts):
    """Remainder of a total after identified sub-sectors; None when the total or any part is unidentified.  It is a list of unseparated sectors, never allocated by ratio."""
    if total is None or any(p is None for p in parts): return None
    return total - sum(parts)

class BankIncomeLedger:
    """trial / commit / discard; one commit per (series, year); duplicate rejection; opening = prior close; balanced entries; default OFF."""
    def __init__(self, enabled=False): self.enabled = enabled; self.committed = {}; self._t = None; self.closing = {}
    def trial(self, key, opening, entries, closing, counterfactual=False, boj_authority=False):
        if boj_authority: raise IncomeError("AUTO_UNDERWRITING_FORBIDDEN")
        if key in self.committed: raise IncomeError("year already committed")
        series, year = key; prev = self.closing.get((series, year - 1))
        if prev is not None:
            for k, v in opening.items():
                if k in prev and v is not None and prev[k] is not None and abs(prev[k] - v) > 1e-9: raise IncomeError(f"opening {k} != prior close")
        if abs(sum(e[1] for e in entries if e[2] == "DR") - sum(e[1] for e in entries if e[2] == "CR")) > 1e-9: raise IncomeError("entries not balanced")
        self._t = (key, closing, counterfactual)
    def discard(self): self._t = None
    def commit(self):
        if not self.enabled or self._t is None: return False
        key, closing, cf = self._t
        if cf: raise IncomeError("counterfactual cannot be committed")
        self.committed[key] = True; self.closing[key] = closing; self._t = None; return True
