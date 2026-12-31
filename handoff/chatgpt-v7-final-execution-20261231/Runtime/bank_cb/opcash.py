"""Accrual income -> operating cash -> executable investment funds. Pure, default OFF, never called by native.
Units: trillion JPY per year. None = unidentified (propagates). Expectation never becomes spendable cash."""
from math import isfinite
import workingcap as W

def _ok(*xs):
    for x in xs:
        if x is None: return False
        if not isfinite(x): raise ValueError("nonfinite")
    return True

def indirect_bridge(accrual_income, noncash_expense, d_receivable, d_inventory, d_payable):
    """Operating cash = accrual income + non-cash expense - increase in receivables - increase in inventory + increase in payables."""
    if not _ok(accrual_income, noncash_expense, d_receivable, d_inventory, d_payable): return None
    if noncash_expense < 0: raise ValueError("negative non-cash expense")
    return accrual_income + noncash_expense - d_receivable - d_inventory + d_payable

def direct_cash(cash_receipts_current, collections_old, cash_payments_current, payments_old, wages_paid, tax_paid, interest_paid):
    """Direct method; investment, borrowing, principal, dividends and asset sales are NOT in here (separate sections)."""
    xs = (cash_receipts_current, collections_old, cash_payments_current, payments_old, wages_paid, tax_paid, interest_paid)
    if not _ok(*xs): return None
    if min(xs) < 0: raise ValueError("negative flow")
    return cash_receipts_current + collections_old - cash_payments_current - payments_old - wages_paid - tax_paid - interest_paid

def build_both(T):
    """Build indirect and direct operating cash from one transaction set and reconcile them."""
    if T["credit_sales"] > T["sales"] or T["credit_purch"] > T["purchases"] or T["credit_sales"] < 0 or T["credit_purch"] < 0: raise ValueError("credit above gross")
    pre = T["sales"] - T["purchases"] - T["wages"] - T["depreciation"] - T["interest"]
    after = pre - T["tax"]
    d_ar = T["credit_sales"] - T["old_collect"]; d_ap = T["credit_purch"] - T["old_pay"]
    ind = indirect_bridge(after, T["depreciation"], d_ar, 0.0, d_ap)
    dr = direct_cash(T["sales"] - T["credit_sales"], T["old_collect"], T["purchases"] - T["credit_purch"], T["old_pay"], T["wages"], T["tax"], T["interest"])
    return dict(accrual_income=after, indirect=ind, direct=dr, difference=ind - dr)

def claim_gap(sector, claims, repay_paid, repay_received, excluded_prefixes=("capex_purchase", "consumption_incl_vat")):
    """Mirror of the native CashBridge gap: payer +(accrued-paid), payee -(accrued-paid); old-claim repayments paid -, received +.
    claims: (payer, payee, item, accrued, paid); repay_*: (payer, payee, amount) with `sector` on the paying/receiving side."""
    g = 0.0
    for payer, payee, item, accrued, paid in claims:
        if payer == payee or item.startswith(excluded_prefixes): continue
        if paid > accrued + 1e-12 or paid < 0 or accrued < 0: raise ValueError("paid outside [0, accrued]")
        if payer == sector: g += accrued - paid
        if payee == sector: g -= accrued - paid
    g -= sum(a for p, q, a in repay_paid if p == sector); g += sum(a for p, q, a in repay_received if q == sector)
    return g

def roll_claims(opening, accrued, collected_new, collected_old):
    """Claim stock roll: close = open + new accrued - collected from new - collected from old. Collections cannot exceed what exists."""
    if min(opening, accrued, collected_new, collected_old) < 0: raise ValueError("negative")
    if collected_old > opening + 1e-12 or collected_new > accrued + 1e-12: raise ValueError("collection above stock")
    return opening + accrued - collected_new - collected_old

def _rate(x):
    if x is None: return None
    if x < 0 or x > 1: raise ValueError("rate outside [0,1]")
    return x

def expected_operating_cash(exp_accrual_income, exp_noncash, open_receivable, collect_rate, open_payable, pay_rate, exp_credit_sales, in_year_collect, exp_credit_purch, in_year_pay):
    """Opening-time expectation. Only opening stocks and plan data enter; every rate is an input (unidentified -> None, or an explicit artificial value)."""
    if min(x for x in (open_receivable, open_payable, exp_credit_sales, exp_credit_purch) if x is not None) < 0: raise ValueError("negative stock")
    rs = [_rate(r) for r in (collect_rate, pay_rate, in_year_collect, in_year_pay)]
    if not _ok(exp_accrual_income, exp_noncash, open_receivable, open_payable, exp_credit_sales, exp_credit_purch) or any(r is None for r in rs): return None
    cr, pr, ic, ip = rs
    return exp_accrual_income + exp_noncash + open_receivable * cr - open_payable * pr - exp_credit_sales * (1 - ic) + exp_credit_purch * (1 - ip)

def staged_funding(*, expected, realised, opening, restricted, floor, commitments, maintenance, expansion, legacy_room, approval):
    """Plan with the expectation; execute only with realised (confirmed) cash. Approval is an external input. No credit is created."""
    kw = dict(opening=opening, restricted=restricted, floor=floor, commitments=commitments, maintenance=maintenance, expansion=expansion, legacy_room=legacy_room, approval=approval)
    p = W.fund_chain(operating_cash=expected, **kw); e = W.fund_chain(operating_cash=realised, **kw)
    if p is None or e is None: return None
    pl = p["planned"]
    return dict(planned=p, executed=e, revision=realised - expected, overcommit=max(0.0, min(pl, p["investment_budget"]) - min(pl, e["investment_budget"])))

def settle_year(opening_cash, receipts, obligations, mode):
    """Annual settlement from realised cash only. PRO_RATA = existing native-style proportional payment; ORDER = list order (diagnostic only, not a new priority)."""
    if mode not in ("PRO_RATA", "ORDER"): raise ValueError("unknown mode")
    if min(opening_cash, receipts) < 0 or any(a < 0 for _, a in obligations): raise ValueError("negative")
    avail = opening_cash + receipts; total = sum(a for _, a in obligations); paid = min(avail, total); by = {}
    if mode == "PRO_RATA":
        for i, a in obligations: by[i] = a * (paid / total) if total > 0 else 0.0
    else:
        left = avail
        for i, a in obligations: by[i] = min(a, left); left -= by[i]
    return dict(opening=opening_cash, receipts=receipts, paid=paid, arrears=total - paid, closing=avail - paid, by_id=by)

def split_change(op_a, op_b, if_a, if_b, gdp_a, gdp_b):
    """Operating cash change between two years = change in accrual-income measure IF (level effect via nominal GDP at the earlier ratio + ratio effect) + change in cash gap."""
    ra, rb = if_a / gdp_a, if_b / gdp_b
    d_if = if_a - if_b; total = op_a - op_b
    return dict(total=total, d_if=d_if, d_gap=total - d_if, if_level=(gdp_a - gdp_b) * ra, if_ratio=(ra - rb) * gdp_b)
