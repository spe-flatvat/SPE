"""Pure functions: common personal-tax base formation (policy-neutral) and N3 three-line rules (policy-specific).
Units: trillion JPY, one consistent unit chosen by the caller.  None = unidentified (never treated as zero, never filled by a residual).
Nothing here creates deposits, credit, income or GDP; inheritance/gift is an asset transfer; no refund / negative tax is produced."""
from math import fsum

# ---------------- policy-specific (N3, FORMAL_TEXT 4.1) ----------------
RATES = {"WAGE": 0.30, "BUSINESS": 0.30, "FIN": 0.20, "INHERIT": 0.40, "GIFT": 0.40}
INCOME_LINES = ("WAGE", "BUSINESS", "FIN")

def rate(line):
    if line not in RATES: raise KeyError(line)
    return RATES[line]

# ---------------- common base formation (no policy parameters) ----------------
# class of every observed/Work item.  INCLUDED lines feed a personal tax base; EXCLUDED_* never do; UNCLASSIFIED is reported, not taxed.
CLASS = {"wages": "WAGE", "mixed_income": "BUSINESS", "interest_received": "FIN", "dividends": "FIN", "realised_gains": "FIN",
         "rent_received": "UNCLASSIFIED", "owner_occupied_surplus": "EXCLUDED_IMPUTED", "insurance_policyholder_income": "EXCLUDED_NONCASH",
         "pension_entitlement_income": "EXCLUDED_NONCASH", "fund_holder_income": "EXCLUDED_NONCASH", "employer_contributions": "EXCLUDED_NOT_PERSONAL_INCOME",
         "retained_corporate_profit": "EXCLUDED_CORPORATE", "unrealised_gains": "EXCLUDED_VALUATION", "principal": "EXCLUDED_PRINCIPAL",
         "inheritance_gift": "EXCLUDED_ASSET_TRANSFER", "imputed_rent": "EXCLUDED_IMPUTED"}

def classify(name):
    if name not in CLASS: raise KeyError(f"unclassified item: {name}")
    return CLASS[name]

def personal_base(items):
    """items: dict name -> amount or None.  Returns dict(base={line:amount}, unidentified={line:[names]}, unclassified={name:amount|None}, excluded={name:amount}).
    A None component of an INCLUDED line is carried as unidentified; the line base counts only identified components."""
    base = {l: 0.0 for l in INCOME_LINES}; uni = {l: [] for l in INCOME_LINES}; unc = {}; exc = {}
    for n, v in items.items():
        c = classify(n)
        if c in INCOME_LINES:
            if v is None: uni[c].append(n)
            else:
                if v != v: raise ValueError("NaN")
                base[c] += v
        elif c == "UNCLASSIFIED": unc[n] = v
        else: exc[n] = v
    return dict(base=base, unidentified=uni, unclassified=unc, excluded=exc)

def reject_taxable(name):
    """Principal, valuation gains, imputed or non-cash items, corporate retention and asset transfers are never an income-tax base."""
    c = classify(name)
    if c.startswith("EXCLUDED"): raise ValueError(f"{name} is {c}: not a personal income-tax base")
    return c

def line_tax(line, base, coverage=1.0):
    """No deductions (N3 formal text abolishes them); coverage in [0,1] is a caller-declared illustrative taxable share.
    A negative base gives zero (no refund) and is NOT offset against another line (loss offset undefined)."""
    if base is None: return None
    if not 0.0 <= coverage <= 1.0: raise ValueError("coverage")
    return rate(line) * max(base, 0.0) * coverage

def phase(year, start, full):
    """WORK_ASSUMPTION linear phase-in: 0 before start, (y-start+1)/(full-start+1) in between, 1 from full."""
    if full < start: raise ValueError("full < start")
    if year < start: return 0.0
    if year >= full: return 1.0
    return (year - start + 1) / (full - start + 1)

def n3_income_tax(items, share=1.0, coverage=1.0, lines=INCOME_LINES):
    """Per-line N3 accrued tax on a personal base.  Lines with an unidentified component are still computed on the identified part
    and the unidentified names are returned (never zero-filled silently)."""
    pb = personal_base(items); out = {}
    for l in lines:
        t = line_tax(l, pb["base"][l], coverage); out[l] = None if t is None else t * share
    return dict(tax=out, total=fsum(v for v in out.values() if v is not None), unidentified=pb["unidentified"], unclassified=pb["unclassified"])

def replacement(existing_replaced, n3_accrued, mode):
    """Government/household net change.  REPLACE: existing individual income tax removed and N3 applied; COEXIST: existing kept, N3 added.
    existing_replaced None (unidentified) -> None for REPLACE; COEXIST needs no existing value."""
    if mode == "COEXIST": return n3_accrued
    if mode == "REPLACE":
        if existing_replaced is None or n3_accrued is None: return None
        return n3_accrued - existing_replaced
    raise ValueError(mode)

# ---------------- inheritance / gift: asset transfer ----------------
def inheritance_tax(base, gift_tax_credit=0.0, r=None):
    """base = 課税価格-type amount (already includes gifts added back, so a gift is not counted twice); gift tax already paid on it is credited."""
    if base is None: return None
    if base < 0 or gift_tax_credit < 0: raise ValueError("negative")
    r = RATES["INHERIT"] if r is None else r
    if not 0 <= r <= 1: raise ValueError("rate")
    return max(0.0, r * base - gift_tax_credit)

def asset_transfer(estate, tax):
    """Estate -> heirs (net) and government (tax).  No income is created, GDP effect is exactly zero, tax cannot exceed the estate."""
    if tax is None: return None
    if estate < 0 or tax < 0 or tax > estate + 1e-12: raise ValueError("tax exceeds estate")
    return dict(heirs_net=estate - tax, government=tax, gdp_effect=0.0, income_created=0.0)

# ---------------- cash / arrears ----------------
def settle(old_arrears, new_accrual, cash_room):
    """Old arrears first, then new accrual within the remaining cash room.  Shortfall becomes unpaid (never plugged, never cancelled)."""
    for v in (old_arrears, new_accrual, cash_room):
        if v < 0 or v != v: raise ValueError("negative or NaN")
    cash_old = min(old_arrears, cash_room); room = cash_room - cash_old
    cash_new = min(new_accrual, room)
    return dict(cash_old=cash_old, cash_new=cash_new, unpaid_new=new_accrual - cash_new, arrears_close=old_arrears - cash_old + new_accrual - cash_new)

def journal(item, cash, payer="HH", payee="GOV"):
    """Counter-posting of cash collected: payer deposit CR, payee deposit DR; the sum is zero by construction (checked)."""
    if cash < 0: raise ValueError("negative cash")
    lines = [(f"{payer}.deposit", "CR", cash), (f"{payee}.deposit", "DR", cash), (f"{payer}.tax_expense:{item}", "DR", cash), (f"{payee}.tax_revenue:{item}", "CR", cash)]
    if abs(sum(a if d == "DR" else -a for _, d, a in lines)) > 1e-12: raise RuntimeError("unbalanced")
    return lines

class Ledger:
    """One accrual per (year, line, source key) and one commit per year; trial/commit/discard."""
    def __init__(self): self.committed = {}; self.years = set()
    def trial(self): return Trial(self)
class Trial:
    def __init__(self, ledger): self.L = ledger; self.pending = {}; self.open = True
    def accrue(self, year, line, source, amount):
        k = (year, line, source)
        if not self.open: raise RuntimeError("closed")
        if k in self.L.committed or k in self.pending: raise ValueError(f"duplicate source {k}")
        if amount is None or amount < 0 or amount != amount: raise ValueError("amount")
        self.pending[k] = amount
    def discard(self): self.pending = {}; self.open = False
    def commit(self, year):
        if not self.open: raise RuntimeError("closed")
        if year in self.L.years: raise ValueError(f"year {year} already committed")
        if any(k[0] != year for k in self.pending): raise ValueError("mixed years")
        self.L.committed.update(self.pending); self.L.years.add(year); self.open = False
        return fsum(self.pending.values())
