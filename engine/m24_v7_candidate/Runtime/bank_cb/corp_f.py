"""F corporate defense surcharge and hyper-depreciation as pure functions (trillion JPY nominal, caller-consistent).

The formal F text (FreedomPolicies 4.6) fixes only the 23 % corporate rate.  Surcharge rate/scope/steps/base and hyper-depreciation rate/scope are NOT defined and
must not be back-solved from simulation inputs: every such number here is a caller-supplied ILLUSTRATIVE parameter, never a policy condition.
Nothing creates deposits, credit, negative tax or unconditional refunds; book depreciation (CFC) and real capital are never changed by tax depreciation.
"""
from copy import deepcopy

def _chk(*v):
    for x in v:
        if x is None or x != x or x < 0: raise ValueError("negative, NaN or None where a non-negative amount is required")

# ---- surcharge -------------------------------------------------------------------------------------------------------------------
def surcharge(base_kind, tax_amount, taxable_income, s, tax_includes_surcharge=False):
    """base_kind 'TAX' (surcharge on corporate tax amount), 'INCOME' (on taxable income), None (undecided -> None, never zero)."""
    if tax_includes_surcharge: raise ValueError("surcharge already included in the tax amount (double application)")
    _chk(s)
    if base_kind is None: return None
    if base_kind == "TAX": _chk(tax_amount); return s * tax_amount
    if base_kind == "INCOME": return s * max(0.0, taxable_income)
    raise ValueError("base_kind")

def surcharge_increment(base, s_f, s_sq):
    """F raises the surcharge relative to the status quo: increment = (s_F - s_SQ) x base; unidentified SQ rate -> None."""
    _chk(base, s_f)
    if s_sq is None: return None
    return (s_f - s_sq) * base

# ---- tax depreciation schedules and cohorts --------------------------------------------------------------------------------------
def schedule(kind, life, a=None):
    """Deduction shares by year offset 0..life-1 summing to 1.  SL: straight line.  ACC: share a at once plus the rest straight line (a=1: full expensing)."""
    if not isinstance(life, int) or life < 1: raise ValueError("life")
    if kind == "SL": return [1.0 / life] * life
    if kind == "ACC":
        if a is None or a < 0 or a > 1: raise ValueError("a")
        sh = [(1 - a) / life] * life; sh[0] += a; return sh
    raise ValueError("kind")

def deductions(cohorts, year, life, kind, a=None):
    """cohorts: {acquisition(in-service) year: eligible cost}.  Sum of deductions in `year`."""
    sh = schedule(kind, life, a); tot = 0.0
    for y0, cost in cohorts.items():
        _chk(cost); k = year - y0
        if 0 <= k < life: tot += cost * sh[k]
    return tot

def hyper_delta(cohorts, year, life, a):
    """Extra tax deduction of year t from accelerating eligible cohorts (ACC minus SL).  Sums to zero over the asset lives: timing, not a permanent cut."""
    return deductions(cohorts, year, life, "ACC", a) - deductions(cohorts, year, life, "SL")

def balance(cohorts, year, life, kind, a=None):
    """Undepreciated tax balance at the end of `year` (cohorts acquired up to `year`)."""
    sh = schedule(kind, life, a); b = 0.0
    for y0, cost in cohorts.items():
        if y0 > year: continue
        used = sum(sh[:max(0, min(life, year - y0 + 1))]); b += cost * (1 - used)
    return b

def apply_deduction(taxable_before, deduction, carry_in, cap_share, carry_allowed):
    """Apply (new + carried) deduction to taxable income.  Loss years use nothing and never produce negative tax; add-backs (negative deduction) raise income.
    cap_share: usable deduction <= cap_share x positive income (None = no cap).  Unused deduction is carried (assumption flag) or reported lost."""
    _chk(carry_in)
    D = deduction + carry_in
    if D < 0: return dict(taxable=max(0.0, taxable_before) - D, used=D, carry_out=0.0, lost=0.0)
    room = max(0.0, taxable_before)
    if cap_share is not None: room = cap_share * room
    used = min(D, room); unused = D - used
    return dict(taxable=max(0.0, taxable_before) - used, used=used, carry_out=unused if carry_allowed else 0.0, lost=0.0 if carry_allowed else unused)

def hyper_tax_change(used_deduction, rate):
    """Tax change from the used extra deduction at the statutory corporate rate (negative = saving; add-back positive)."""
    _chk(rate); return -rate * used_deduction

# ---- one year -------------------------------------------------------------------------------------------------------------------
def corporate_year(tax_existing, income, rate, cohorts, year, life, acc, base_kind, s, cap, carry_in, surcharge_on, hyper_on, carry_allowed=True):
    """tax_existing: the model's existing corporate tax (kept as is).  income: taxable-income proxy.  Static diagnostic increment: surcharge (on the tax/income AFTER
    the hyper effect when both are on) and the hyper-depreciation tax change; total tax is floored at zero (no refund)."""
    _chk(tax_existing, rate)
    ex = hyper_delta(cohorts, year, life, acc) if hyper_on else 0.0
    h = apply_deduction(income, ex, carry_in, cap, carry_allowed) if hyper_on else dict(taxable=max(0.0, income), used=0.0, carry_out=carry_in, lost=0.0)
    hchg = hyper_tax_change(h["used"], rate) if hyper_on else 0.0
    sur = None
    if surcharge_on:
        sur = surcharge(base_kind, max(0.0, tax_existing + hchg), (income - h["used"]) if hyper_on else income, s)
    if surcharge_on and sur is None:
        return dict(extra_deduction=ex, used=h["used"], carry_out=h["carry_out"], lost=h["lost"], hyper_tax_change=hchg, surcharge=None, delta_accrued=None, tax_total=None, unabsorbed_saving=0.0)
    total_unfloored = tax_existing + hchg + (sur or 0.0); total = max(0.0, total_unfloored)
    return dict(extra_deduction=ex, used=h["used"], carry_out=h["carry_out"], lost=h["lost"], hyper_tax_change=hchg, surcharge=(sur if surcharge_on else 0.0),
                delta_accrued=total - tax_existing, tax_total=total, unabsorbed_saving=max(0.0, -total_unfloored))

# ---- cash settlement ------------------------------------------------------------------------------------------------------------
def settle(delta_accrued, paid_ratio, arrears_open, cash_room):
    """Old arrears are repaid first (not new income/accrual), then the new accrual up to the cash room; the rest becomes arrears.  Savings (negative accrual) reduce tax paid."""
    _chk(paid_ratio, arrears_open, cash_room)
    if paid_ratio > 1: raise ValueError("paid_ratio")
    repay = min(arrears_open, cash_room); room = cash_room - repay
    if delta_accrued >= 0:
        new_paid = min(delta_accrued * paid_ratio, room); new_arrears = delta_accrued - new_paid
    else: new_paid = delta_accrued; new_arrears = 0.0
    return dict(new_accrual=max(0.0, delta_accrued) if delta_accrued >= 0 else delta_accrued, new_paid=new_paid, repay_old=repay, paid_total=new_paid + repay,
                new_arrears=new_arrears, arrears_close=arrears_open - repay + new_arrears)

def funds_link(paid_total_delta):
    """Corporate investable funds fall by the tax paid change and the government cash rises by it.  Investment response is NOT computed here: it must go through
    the model's demand / funds / supply constraints (never 'tax cut -> investment/GDP up')."""
    return dict(investable_funds_delta=-paid_total_delta, gov_cash_delta=paid_total_delta, investment_response=None)

def vat_pool(vat_f_cash, vat_ref_cash, corporate_tax_cash):
    """F consumption-tax rebate pool basis: consumption tax only; corporate tax is excluded by construction."""
    _chk(vat_f_cash, vat_ref_cash); return max(0.0, vat_f_cash - vat_ref_cash)

class CorpSession:
    """trial / commit / discard with one commit per year."""
    def __init__(self): self.state = dict(carry=0.0, arrears=0.0); self.hist = {}; self._t = None
    def trial(self, year, new_state):
        if year in self.hist: raise RuntimeError("duplicate commit year")
        self._t = (year, deepcopy(new_state))
    def commit(self):
        if self._t is None: raise RuntimeError("nothing to commit")
        y, st = self._t
        if y in self.hist: raise RuntimeError("duplicate commit year")
        self.hist[y] = st; self.state = st; self._t = None
    def discard(self): self._t = None
