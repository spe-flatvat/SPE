"""Cross-agent claims / credit loss / valuation / unpaid treatment: pure functions (trillion JPY).  A provision or valuation change is NON-CASH and never
extinguishes the debtor's liability; legal extinction needs a stated basis and counter-entries; unidentified risk is never silently zero."""
import fin_sector as F
from bank_credit import HolderRegister, Pipeline, Session

def roll(open_, accrued, acquired, transferred, repaid, extinguished):
    """close = open + accrued + acquired - transferred - repaid - extinguished; a negative close is refused."""
    c = open_ + accrued + acquired - transferred - repaid - extinguished
    if c < -1e-9: raise ValueError("NEGATIVE_CLOSING_BALANCE")
    return max(0.0, c) if c < 0 else c

def valuation(face, overdue, recovery_rate, **_):
    """Diagnostic recoverable amount.  recovery_rate=None means UNIDENTIFIED: no recoverable amount or provision is asserted (book value kept,
    flagged; this is NOT a zero-risk claim)."""
    if recovery_rate is None: return dict(status="UNIDENTIFIED", recoverable=None, provision=None, book_net=face)
    rec = (face - overdue) + overdue * recovery_rate
    return dict(status="DIAGNOSTIC", recoverable=rec, provision=face - rec, book_net=rec)

def provision_effect(equity, provision_before, provision_after):
    """Equity moves by minus the change in the provision; cash / reserves do not move (a reversal creates no cash)."""
    d = provision_after - provision_before
    return dict(equity_after=equity - d, cash_change=0.0, provision_change=d)

def writeoff(face, provision, amount, basis, counterpart):
    """Legal extinction / write-off: needs a stated basis and a counterpart.  The provision is used first (no double loss); only the excess is a new loss."""
    if not basis: raise ValueError("NO_LEGAL_BASIS")
    if not counterpart: raise ValueError("NO_COUNTERPART")
    if amount > face + 1e-12: raise ValueError("WRITEOFF_EXCEEDS_FACE")
    used = min(provision, amount); loss = amount - used
    return dict(provision_used=used, loss_realised=loss, creditor_claim_after=face - amount, debtor_liability_after=face - amount)

def credit_capacity(capital, liquidity, cap_coef, liq_coef, provision=0.0):
    """Maximum new credit supported by capital (after provision) and by settlement liquidity; the smaller binds.  Coefficients are the Work's
    observed model coefficients, NOT regulatory ratios (unidentified)."""
    cap = max(0.0, capital - provision) / cap_coef if cap_coef > 0 else float("inf"); liq = max(0.0, liquidity) / liq_coef if liq_coef > 0 else float("inf")
    return dict(by_capital=cap, by_liquidity=liq, capacity=min(cap, liq), binding="LIQUIDITY" if liq <= cap else "CAPITAL")

def age_bucket(origin_year, year):
    if origin_year is None: return "UNKNOWN"
    a = year - origin_year
    if a < 0: raise ValueError("ORIGIN_AFTER_YEAR")
    return "0" if a == 0 else "1" if a == 1 else "2-3" if a <= 3 else "4-9" if a <= 9 else "10+"

def fifo_cohorts(net_increase_by_year, stock_close):
    """Proxy (assumption: oldest claims are repaid first): allocate the closing stock to the most recent net-increase cohorts.  NOT an observation."""
    left = stock_close; out = {}
    for y in sorted(net_increase_by_year, reverse=True):
        x = min(left, max(0.0, net_increase_by_year[y])); out[y] = x; left -= x
    return out

def accrue_entries(x, creditor, debtor): return [(creditor, "RECV", "A", x), (debtor, "PAYB", "L", x)]
def pay_entries(x, creditor, debtor): return [(debtor, "DEP", "A", -x), (creditor, "DEP", "A", x), (creditor, "RECV", "A", -x), (debtor, "PAYB", "L", -x)]
def provision_entries(x, holder): return [(holder, "PROV", "A", -x), (holder, "EQ", "L", -x)]

def threshold_jump(f, x, eps):
    """Left / right values of f around a threshold x: a continuous map has |f(x+eps)-f(x-eps)| small; a floor like max(0, limit - loan) is continuous
    but kinked, a rule that switches a regime is not."""
    l, r = f(x - eps), f(x + eps); return dict(left=l, right=r, jump=abs(r - l))

def multi_start(step, starts, tol=1e-10, max_iter=2000):
    """Run a fixed-point iteration from several starting values; report distinct limit points, iteration counts and non-convergence (2-cycles included)."""
    res = []
    for s in starts:
        x = s; it = 0; hist = []
        while it < max_iter:
            y = step(x); hist.append(y)
            if abs(y - x) <= tol: x = y; break
            x = y; it += 1
        res.append(dict(start=s, limit=x, iterations=it, converged=it < max_iter))
    lim = sorted(set(round(r["limit"], 6) for r in res if r["converged"]))
    return dict(runs=res, distinct_limits=lim, multiple=len(lim) > 1, n_unconverged=sum(not r["converged"] for r in res))
