"""Common tax-source formation and F / N3 policy rules as pure functions.

Units: trillion JPY (caller-consistent).  Nothing here creates deposits, credit or debt cancellation; no residual is plugged.
Fixed inputs (ratios, thresholds) are passed as parameters and are labelled by status OBSERVED / FORMAL_TEXT / WORK_ASSUMPTION /
DIAGNOSTIC in the caller.  Policy differences are STATIC rule evaluations on the same delivered bases, not endogenous effects.
"""
from math import fsum

# ---- categories of consumption (VAT) bases --------------------------------------------------------------------------------------
STD, FOOD, MED, EDU, LAND, RENT = "STD", "FOOD", "MED", "EDU", "LAND", "RENT"
BROADENING = (MED, EDU, LAND, RENT)          # SQ-exempt sectors that F broadens (formal text 4.1)
POLICIES = ("SQ", "F", "N3")

def _chk(*v):
    for x in v:
        if x != x or x < 0: raise ValueError("negative or NaN input")


# ---- M23 candidate (default OFF): enacted temporary food VAT cut (2026 law no. 102, Reiwa 8) ------------------------------------
# SPE_M23_FOOD_VAT: "" (OFF, the previous fixed premise) | "LAW" (statutory period weighted by months within the calendar year,
# uniform monthly taxable base assumed) | "LAW_YEAR" (sensitivity: a calendar year counts as fully reduced when it contains the start month and
# fully reduced until the end year, i.e. 2027 and 2028 at 1 %, 2029 back at 8 %).
# SPE_M23_F_START: "JAN" (default, unchanged F text path: 1 % for all of 2027-2029) | "APR" (F's own 1 % starts in April 2027 like the statute).
import os
LAW_START, LAW_END = (2027, 4), (2029, 3)          # first and last month of the statutory 1 % period (inclusive)
LAW_RATE, LAW_BASE_FOOD = 0.01, 0.08               # statutory rate in the period and the reduced rate that applies outside it
def law_months(year):
    """Months of the calendar year inside the statutory period (0..12)."""
    a = max(year * 12 + 1, LAW_START[0] * 12 + LAW_START[1])
    b = min(year * 12 + 12, LAW_END[0] * 12 + LAW_END[1])
    return max(0, b - a + 1)
def law_food_rate(year, mode):
    if mode == "LAW":
        m = law_months(year)
        return (m * LAW_RATE + (12 - m) * LAW_BASE_FOOD) / 12
    if mode == "LAW_YEAR":
        return LAW_RATE if LAW_START[0] <= year < LAW_END[0] else LAW_BASE_FOOD
    raise ValueError("unknown SPE_M23_FOOD_VAT " + mode)
def _m23():
    mode = os.environ.get("SPE_M23_FOOD_VAT", "")
    if mode not in ("", "LAW", "LAW_YEAR"): raise ValueError("unknown SPE_M23_FOOD_VAT " + mode)
    fs = os.environ.get("SPE_M23_F_START", "JAN")
    if fs not in ("JAN", "APR"): raise ValueError("unknown SPE_M23_F_START " + fs)
    return mode, fs

# ---- M23 candidate 2 (default OFF): local consumption tax compensation grant (地方消費税減収補塡特例交付金) -------------------------------
# SPE_M23_LTG=ON requires SPE_M23_FOOD_VAT=LAW or LAW_YEAR.  Grant = local consumption tax share (statutory 22 % of the consumption tax, both at 8 % and at 1 %)
# of the STATUTORY reduction (8 % -> statutory rate) on the household food base, less an unidentified collection-cost deduction (SPE_M23_LTG_COST, a fraction of the
# grant; the statute names a provisional collection-handling cost but no value was found, default 0 and flagged, not a calibrated value).
LOCAL_TAX_SHARE = 0.22
def ltg_flags():
    on = os.environ.get("SPE_M23_LTG", "")
    if on not in ("", "ON"): raise ValueError("unknown SPE_M23_LTG " + on)
    cost = float(os.environ.get("SPE_M23_LTG_COST", "0"))
    if on == "ON" and _m23()[0] == "": raise ValueError("SPE_M23_LTG=ON requires SPE_M23_FOOD_VAT")
    if not (0.0 <= cost < 1.0): raise ValueError("SPE_M23_LTG_COST out of range")
    return on == "ON", cost
def local_special_grant(year, food_gross):
    """Grant of one accepted year; 0 outside the statutory period, never negative."""
    on, cost = ltg_flags()
    if not on or food_gross is None: return 0.0
    cut = vat_in_gross(food_gross, LAW_BASE_FOOD) - vat_in_gross(food_gross, law_food_rate(year, _m23()[0]))
    return max(0.0, LOCAL_TAX_SHARE * cut * (1.0 - cost))

# ---- rate schedules (formal text; FormalPolicies 4.1 / New3lines 4.2) -----------------------------------------------------------
def rate_sq(year, cat):
    """SQ: standard 10 %, reduced 8 % on food; broadening sectors outside the base."""
    if cat == STD: return 0.10
    if cat == FOOD:
        mode, _ = _m23()
        return law_food_rate(year, mode) if mode else 0.08
    return None

# ---- M24 diagnostic gate (default OFF): control runs that remove ONE element of F's own rate path (isolation of what is connected; not a policy proposal) -------
# SPE_M24_F_RATES: "" (F as in the formal text, unchanged) | "SQ" (F standard/food rates = SQ's incl. the M23 LAW when on; no broadening) |
# "NO_FOOD1" (F's own 2027-2029 food 1 % removed: food follows SQ) | "NO_CUT33" (F stays at the 2030 level 8 % from 2033; broadening at 5 % unchanged) |
# "NO_BROAD" (F rate path unchanged; broadening share 0 = no medical output tax).
def m24_f_rates():
    v = os.environ.get("SPE_M24_F_RATES", "")
    if v not in ("", "SQ", "NO_FOOD1", "NO_CUT33", "NO_BROAD"): raise ValueError("unknown SPE_M24_F_RATES " + v)
    return v

def rate_f(year, cat):
    """F (FreedomPolicies 4.1 table).  2026 standard 10 / food 8; 2027 food 1; 2030 all existing taxable 8; 2033 all existing 5 (broadening starts);
    2035 complete flat 5.  Broadening sectors are taxed at 5 % from 2033 at the share given by broaden_share_f."""
    g = m24_f_rates()
    if g == "SQ": return rate_sq(year, cat)
    if cat in BROADENING: return 0.05 if year >= 2033 else None
    if year >= 2033: return 0.08 if g == "NO_CUT33" else 0.05
    if year >= 2030: return 0.08
    if cat == FOOD and g == "NO_FOOD1": return rate_sq(year, cat)
    if cat == FOOD:
        mode, fs = _m23()
        own = 0.01 if year >= 2027 else 0.08
        if fs == "APR" and year == 2027: own = (law_months(2027) * 0.01 + (12 - law_months(2027)) * 0.08) / 12
        # F's own path and the statute overlap: the lower rate applies, never both (no double reduction); the statute adds nothing below F's own rate.
        return min(own, law_food_rate(year, mode)) if mode else own
    return 0.10

def broaden_share_f(year, cat, path="LINEAR_THIRDS"):
    """Share of the broadening-sector base inside the tax base.  Formal text: staged 2033-2035, complete 2035; sector timing/progress is NOT
    fixed by the text (WORK_ASSUMPTION: linear thirds 1/3, 2/3, 1)."""
    if cat not in BROADENING or year < 2033: return 0.0
    if m24_f_rates() in ("SQ", "NO_BROAD"): return 0.0
    if path != "LINEAR_THIRDS": raise ValueError("unknown path")
    return {2033: 1 / 3, 2034: 2 / 3}.get(year, 1.0)

N3_STEPS = {2030: 0.10, 2032: 0.12, 2034: 0.15, 2038: 0.18, 2040: 0.20}     # New3lines 4.2 (2040 20 % is a target)
def rate_n3_planned(year):
    """Planned standard rate when every step is executed on schedule (food reduced rate abolished from 2030)."""
    return max((r for y, r in N3_STEPS.items() if y <= year), default=0.10)

def rate_n3(year, cat, executed_rate):
    """N3 rate for a category given the EXECUTED standard rate.  Food keeps 8 % before the 2030 abolition of the reduced rate; broadening sectors stay outside."""
    if cat in BROADENING: return None
    if cat == FOOD and year < 2030:
        mode, _ = _m23()
        return law_food_rate(year, mode) if mode else 0.08
    return executed_rate

def rate_policy(policy, year, cat, n3_executed=None):
    if policy == "SQ": return rate_sq(year, cat)
    if policy == "F": return rate_f(year, cat)
    if policy == "N3": return rate_n3(year, cat, rate_n3_planned(year) if n3_executed is None else n3_executed)
    raise ValueError(policy)

# ---- N3 pre-hike review: confirmed prior-year information only ------------------------------------------------------------------
N3_PARAMS = dict(floor=0.005, severe=-0.02, slow_step=0.01)   # WORK_ASSUMPTION (Settings.json of 2812582f B1); formal text leaves thresholds to institutional design

def n3_review(state, year, confirmed_real_income, danger_prev_year, params=N3_PARAMS, planned=N3_STEPS):
    """One annual decision.  state = dict(rate, queue(list of (planned_year, target)), log).  Returns (executed_rate, decision, new_state).
    Uses ONLY confirmed values of years <= year-1 (keys >= year are rejected): growth = (inc[y-1]/inc[y-3])**0.5 - 1.
    Decision order: (1) scheduled steps join the queue; (2) 2035 is a mid-term evaluation flag (no step); (3) empty queue -> hold;
    (4) danger in the previous year or growth below `severe` or no 2-year history -> defer; (5) growth below `floor` -> at most one slow step (+slow_step);
    (6) otherwise the OLDEST queued step is executed (one per year, no bulk increase)."""
    if any(k >= year for k in confirmed_real_income): raise ValueError("future or current-year information is not allowed")
    st = dict(rate=state["rate"], queue=list(state["queue"]))
    inc = confirmed_real_income
    growth = None
    if (year - 1) in inc and (year - 3) in inc and inc[year - 3] > 0 and inc[year - 1] > 0:
        growth = (inc[year - 1] / inc[year - 3]) ** 0.5 - 1
    if year in planned and year != 2026: st["queue"].append((year, planned[year]))
    if year == 2035: return st["rate"], "MIDTERM_FLAG_NO_STEP", growth, st
    if not st["queue"]: return st["rate"], "NO_PENDING_STEP", growth, st
    _, target = st["queue"][0]
    if danger_prev_year or growth is None or growth < params["severe"]:
        return st["rate"], "DEFER_CRISIS_OR_SEVERE_OR_NO_HISTORY", growth, st
    if growth < params["floor"]:
        new = min(target, st["rate"] + params["slow_step"])
        if new >= target - 1e-12: st["queue"].pop(0)
        st["rate"] = new
        return new, "SLOW_ONE_PP", growth, st
    st["queue"].pop(0); st["rate"] = target
    return target, "ONE_STEP_EXECUTED", growth, st

# ---- price/tax conversion ---------------------------------------------------------------------------------------------------------
def vat_in_gross(gross, rate):
    """Tax-inclusive price: tax = gross * r / (1 + r)."""
    _chk(gross, rate); return gross * rate / (1 + rate)

def net_of_vat(gross, rate): return gross - vat_in_gross(gross, rate)

# ---- accrual from fulfilment (invoice level) --------------------------------------------------------------------------------------
class TaxLedger:
    """Rejects double taxation: one accrual per invoice id and category; old-debt collection never accrues tax."""
    def __init__(self): self.seen = set(); self.unpaid_by_invoice = {}
    def accrue(self, inv_id, cat, delivered, cash, credit, rate, kind="NEW_SALE", payee_is_row=False, input_credit=0.0):
        _chk(delivered, cash, credit, rate, input_credit)
        key = (inv_id, cat)
        if kind == "OLD_DEBT_COLLECTION":
            return dict(key=key, accrued=0.0, cash_remit=0.0, unpaid=0.0, input_credit=0.0, entries=[], note="old-debt collection is not a new taxable transaction")
        if key in self.seen: raise ValueError("duplicate tax accrual " + str(key))
        if abs(delivered - cash - credit) > 1e-9: raise ValueError("delivered != cash + credit")
        self.seen.add(key)
        tax = vat_in_gross(delivered, rate)
        cr = min(input_credit, tax)                      # credit limited to output tax; refund of excess is a separate explicit act
        net = tax - cr
        cash_share = (cash / delivered) if delivered > 0 else 0.0
        remit = net * cash_share if not payee_is_row else net          # border VAT is collected at customs in cash
        unpaid = net - remit
        self.unpaid_by_invoice[key] = unpaid
        e = []
        e += [("buyer.deposit", "CR", cash), ("seller.deposit", "DR", cash - (remit if not payee_is_row else 0.0))]
        e += [("seller.deposit", "CR", remit), ("GOV.deposit", "DR", remit)]
        if unpaid > 0: e += [("seller.tax_payable", "CR", unpaid), ("GOV.tax_receivable", "DR", unpaid)]
        return dict(key=key, accrued=tax, cash_remit=remit, unpaid=unpaid, input_credit=cr, entries=e, note="")
    def settle_unpaid(self, inv_id, cat, paid):
        """Later remittance of previously accrued unpaid tax (e.g. when the credit portion is collected).  Cannot exceed the recorded unpaid amount."""
        key = (inv_id, cat); _chk(paid)
        if paid > self.unpaid_by_invoice.get(key, 0.0) + 1e-12: raise ValueError("remittance exceeds unpaid tax")
        self.unpaid_by_invoice[key] -= paid
        return [("seller.deposit", "CR", paid), ("GOV.deposit", "DR", paid), ("seller.tax_payable", "DR", paid), ("GOV.tax_receivable", "CR", paid)]

def input_tax_credit(delivered_taxable_purchases_gross, rate, taxable_business=True):
    """仕入税額控除: tax embedded in DELIVERED taxable purchases of a taxable business.  Exempt / non-business buyers have no credit (their tax is a 損税)."""
    _chk(delivered_taxable_purchases_gross, rate)
    return vat_in_gross(delivered_taxable_purchases_gross, rate) if taxable_business else 0.0

def vat_filing(output_tax, credit):
    """Net payable; negative = refund claim on GOV (explicit, never netted silently into another source)."""
    _chk(output_tax, credit); return output_tax - credit

# ---- consumption VAT for a year from category bases -------------------------------------------------------------------------------
def vat_year(policy, year, bases, n3_executed=None, broaden_path="LINEAR_THIRDS"):
    """bases: dict cat -> delivered tax-inclusive gross (HH market consumption by category).  Broadening sectors are weighted by broaden_share_f for F only.
    Returns dict(by_cat, total, unidentified_bases=[...]).  Categories with base None are reported as unidentified, never filled."""
    by = {}; unid = []
    for cat, b in bases.items():
        if b is None: unid.append(cat); continue
        r = rate_policy(policy, year, cat, n3_executed)
        if r is None: by[cat] = 0.0; continue
        w = broaden_share_f(year, cat, broaden_path) if (policy == "F" and cat in BROADENING) else 1.0
        by[cat] = vat_in_gross(b * w, r)
    return dict(by_cat=by, total=fsum(by.values()), unidentified_bases=unid)

def sq_unidentified_remainder(sq_total, bases_std_food, year=2027):
    """Part of the fixed SQ consumption-tax total NOT explained by statutory SQ rates on the identified household base (non-household purchases, non-deductible
    input VAT, mix, other product taxes).  Held unchanged in every policy; not allocated to any category."""
    v = vat_year("SQ", year, bases_std_food)["total"]
    return sq_total - v

# ---- F surplus allocation (2036+) --------------------------------------------------------------------------------------------------
class RebateLedger:
    """50:50 split of the allocation-eligible increase: additional-debt repayment and middle-class rebate.  One distribution per pool id; funded from CASH actually
    collected in the pool year; excess-over-forecast consumption tax that is already routed to the automatic rebate (FreedomPolicies 9.3) is excluded (no double rebate)."""
    def __init__(self): self.done = set()
    def plan(self, pool_id, year, tax_F_cash, tax_ref_cash, overlap_excess, crisis_deferral, quintile_households, target_quintiles=(2, 3, 4), start_year=2036):
        _chk(tax_F_cash, tax_ref_cash, overlap_excess)
        if year < start_year: return dict(pool=0.0, repay=0.0, rebate=0.0, flows=[], note="before start year")
        if pool_id in self.done: raise ValueError("duplicate distribution " + pool_id)
        pool = max(0.0, tax_F_cash - tax_ref_cash - overlap_excess)
        if crisis_deferral: return dict(pool=pool, repay=0.0, rebate=0.0, flows=[], carry=pool, note="deferred by crisis (carried, not paid)")
        self.done.add(pool_id)
        repay, rebate = 0.5 * pool, 0.5 * pool
        hh = {q: quintile_households[q] for q in target_quintiles}
        tot = fsum(hh.values())
        flows = [("GOV.deposit", "CR", pool)]
        flows += [("GOV.debt_additional", "DR", repay)]                                  # creditor side unidentified (kept separate)
        flows += [(f"HH_Q{q}.deposit", "DR", rebate * hh[q] / tot) for q in target_quintiles]
        return dict(pool=pool, repay=repay, rebate=rebate, flows=flows, carry=0.0, note="paid next period from confirmed cash")

def corporate_tax(profit, rate):
    _chk(profit, rate); return profit * rate
