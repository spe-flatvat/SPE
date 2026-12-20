"""Sector books, reclassification, central-bank accounts and finite sector purchase decisions (pure functions; trillion JPY).
A book is {sector: {instrument: {'A': asset, 'L': liability}}}.  Bank deposits (DEP), bank reserves at the central bank (RESERVES),
currency (CURRENCY) and the government account at the central bank (GOVDEP) are different instruments.
Central bank automatic underwriting and unconditional reserve supply are not available: they require explicit authority AND an explicit funding path."""
import copy

def new_book(): return {}
def get(book, s, i, side): return book.get(s, {}).get(i, {}).get(side, 0.0)
def set_(book, s, i, side, v): book.setdefault(s, {}).setdefault(i, {"A": 0.0, "L": 0.0})[side] = v
def total(book, instr, side): return sum(get(book, s, instr, side) for s in book)
def net_worth(book, s):
    a = sum(v["A"] for v in book.get(s, {}).values()); l = sum(v["L"] for v in book.get(s, {}).values()); return a - l

def post(book, entries, allow_negative=False, tol=1e-9):
    """entries: [(sector, instrument, 'A'|'L', delta)].  Must balance (sum A deltas = sum L deltas) and may not create negative positions."""
    a = sum(d for s, i, k, d in entries if k == "A"); l = sum(d for s, i, k, d in entries if k == "L")
    if abs(a - l) > tol: raise ValueError(f"unbalanced entries: A {a} L {l}")
    nb = copy.deepcopy(book)
    for s, i, k, d in entries:
        set_(nb, s, i, k, get(nb, s, i, k) + d)
        if not allow_negative and get(nb, s, i, k) < -tol: raise ValueError(f"negative position {s}/{i}/{k}")
    return nb

def reclassify(book, src, dst, asset, x, counter, y, tol=1e-9):
    """Move an existing asset x and its counter-liability y from src to dst at the same time.  x must equal y (no net worth transfer between
    sectors, no fictitious net worth); consolidated totals and every sector's net worth other than the transferred pair are unchanged."""
    if abs(x - y) > tol: raise ValueError("asset and counter-liability must be moved together and equal (no net-worth transfer)")
    nb = copy.deepcopy(book)
    if get(nb, src, asset, "A") + tol < x or get(nb, src, counter, "L") + tol < y: raise ValueError("source position too small")
    set_(nb, src, asset, "A", get(nb, src, asset, "A") - x); set_(nb, dst, asset, "A", get(nb, dst, asset, "A") + x)
    set_(nb, src, counter, "L", get(nb, src, counter, "L") - y); set_(nb, dst, counter, "L", get(nb, dst, counter, "L") + y)
    return nb

def swap_with_central_bank(book, bank, x, tol=1e-9):
    """Identified deconsolidation of central-bank bonds funded by reserves: bank BOND -x, bank RESERVES asset +x, CB BOND +x, CB RESERVES liability +x.
    Every sector's net worth is unchanged; consolidated reserves cancel."""
    return post(book, [(bank, "BOND", "A", -x), (bank, "RESERVES", "A", x), ("BOJ", "BOND", "A", x), ("BOJ", "RESERVES", "L", x)])

def total_reserves_change(entries):
    return sum(d for s, i, k, d in entries if i == "RESERVES" and s == "BOJ" and k == "L")

# ---- central bank operations ---------------------------------------------------------------------------------------------------
def boj_buy_existing(book, seller, x, authority=False):
    """Secondary-market purchase: needs explicit authority.  Creates reserves (total reserves +x)."""
    if not authority: raise PermissionError("CENTRAL_BANK_OPERATION_REQUIRES_EXPLICIT_AUTHORITY")
    return post(book, [(seller, "BOND", "A", -x), (seller, "RESERVES", "A", x), ("BOJ", "BOND", "A", x), ("BOJ", "RESERVES", "L", x)])

def boj_buy_primary(book, x, authority=False, funding_path=None):
    """Primary underwriting is rejected unless BOTH an explicit authority and a stated funding path are given; it is never part of the main diagnostics."""
    if not authority or not funding_path: raise PermissionError("AUTOMATIC_UNDERWRITING_FORBIDDEN")
    return post(book, [("GOV", "BOND", "L", x), ("BOJ", "BOND", "A", x), ("BOJ", "GOVDEP", "L", x), ("GOV", "GOVDEP", "A", x)])

def tax_payment(book, payer, bank, x):
    """Payer deposits -> government account at the central bank: bank deposit liability and bank reserves fall, BOJ reserve liability falls, GOVDEP rises."""
    return post(book, [(payer, "DEP", "A", -x), (bank, "DEP", "L", -x), (bank, "RESERVES", "A", -x), ("BOJ", "RESERVES", "L", -x), ("BOJ", "GOVDEP", "L", x), ("GOV", "GOVDEP", "A", x)])

def government_payment(book, payee, bank, x):
    """Reverse: government account -> payee deposit, bank reserves rise (no deposit is created from nothing: it needs government funds)."""
    return post(book, [("GOV", "GOVDEP", "A", -x), ("BOJ", "GOVDEP", "L", -x), ("BOJ", "RESERVES", "L", x), (bank, "RESERVES", "A", x), (bank, "DEP", "L", x), (payee, "DEP", "A", x)])

def interbank_transfer(book, a, b, x):
    """Reserve movement between banks: total reserves unchanged (BOJ liability unchanged)."""
    return post(book, [(a, "RESERVES", "A", -x), (b, "RESERVES", "A", x)])

def currency_withdrawal(book, holder, bank, x):
    return post(book, [(holder, "DEP", "A", -x), (bank, "DEP", "L", -x), (bank, "RESERVES", "A", -x), ("BOJ", "RESERVES", "L", -x), ("BOJ", "CURRENCY", "L", x), (holder, "CURRENCY", "A", x)])

def boj_income(bond_stock, coupon_rate, reserves, reserve_rate, expenses, retained_loss=0.0):
    """Interest and remittance.  Remittance to the government is max(0, income) and never automatic funding; losses are carried (no top-up)."""
    inc = bond_stock * coupon_rate - reserves * reserve_rate - expenses - retained_loss
    return dict(income=inc, remittance=max(0.0, inc), carried_loss=max(0.0, -inc))

def bond_cash_split(face, coupon_rate, price_ratio_change, matured=0.0):
    """Principal, interest and valuation are different: coupon is cash, valuation change is non-cash, principal cash occurs only at maturity."""
    return dict(coupon_cash=face * coupon_rate, principal_cash=matured, valuation_noncash=face * price_ratio_change, face_after=face - matured)

# ---- sector purchase decisions ---------------------------------------------------------------------------------------------------
def insurer_budget(opening_cash, premiums, benefits, liability_growth_funding, liquidity_floor):
    """Insurance/pension purchase room = cash surplus above the liquidity floor; it can never use insured assets for government or household purposes."""
    return max(0.0, opening_cash + premiums - benefits - liquidity_floor)

def foreign_budget(confirmed_yen_deposits, fx_limit=None):
    """Foreign buyers: only confirmed yen funds, and an explicit FX limit if one is given; no fictitious foreign currency, no BOP completion."""
    return max(0.0, confirmed_yen_deposits if fx_limit is None else min(confirmed_yen_deposits, fx_limit))

def shared_budget(budget, requests):
    """One buyer, one budget, several uses in the stated order (new issue, existing bonds, ...): no double use."""
    left = max(0.0, budget); out = []
    for k, q in requests:
        a = min(max(0.0, q), left); out.append((k, a)); left -= a
    return out, left

def finite_purchase(budget, willing, offer_left):
    return max(0.0, min(budget, willing, offer_left))

def forbid_diversion(from_sector_assets_kind, to_sector):
    """Institutional assets (insured/pension/social-security funds) are not free funds of the government or households."""
    if from_sector_assets_kind in ("INSURANCE_RESERVE", "PENSION_FUND", "SOCIAL_SECURITY_FUND") and to_sector in ("GOV", "HH"): raise PermissionError("INSTITUTIONAL_ASSET_DIVERSION_FORBIDDEN")
    return True

class Session:
    def __init__(self, on=True): self.on = on; self.committed = {}; self._t = None
    def trial(self, year, x): self._t = (year, x)
    def discard(self): self._t = None
    def commit(self):
        if not self.on: self._t = None; return False
        y, x = self._t
        if y in self.committed: raise RuntimeError(f"duplicate commit {y}")
        self.committed[y] = x; self._t = None; return True
