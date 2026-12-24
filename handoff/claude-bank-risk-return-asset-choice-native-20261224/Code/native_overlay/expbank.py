"""Default-OFF candidates: (E) opening-only expectation form for the corporate funding plan,
(A) bank capacity split between loans and securities pro rata instead of strict score order.

Pure functions. Nothing here creates funds, raises a limit or posts a ledger entry.
SPE_EXPECT_FORM  : unset/LAST (existing) | MEAN3 | LAST_GROWTH is not used (needs GDP history)
SPE_BANK_ALLOC   : unset/SCORE (existing sequential order) | PRORATA
"""
import os

TOL = 1e-12
FORMS = ("LAST", "MEAN3")


def expect_form():
    f = os.getenv("SPE_EXPECT_FORM", "") or "LAST"
    if f not in FORMS:
        raise ValueError(("unknown SPE_EXPECT_FORM", f))
    return f


def alloc_mode():
    m = os.getenv("SPE_BANK_ALLOC", "") or "SCORE"
    if m not in ("SCORE", "PRORATA"):
        raise ValueError(("unknown SPE_BANK_ALLOC", m))
    return m


def prior_history(cash_rows, form):
    """Realised operating cash of PRIOR accepted years only (oldest first). LAST keeps one element."""
    vals = [r for r in cash_rows]
    if form == "LAST":
        return vals[-1:]
    if form == "MEAN3":
        ok = [v for v in vals if v == v and abs(v) != float("inf")][-3:]
        return ok if ok else vals[-1:]
    raise ValueError(form)


def prorata(requests, order, liquidity, liq_coef, cap_vol):
    """Pro rata to requests over the ids in `order` under the same two budgets as the
    existing sequential allocator (liquidity/liq_coef and capital volume).
    approved_k = request_k * min(1, budget / sum(requests)); every id is capped at its own
    request by construction, so no redistribution is needed. Nothing is added to any budget.
    Returns the same dict shape as bank_credit.allocate."""
    liq_budget = max(0.0, liquidity) / liq_coef if liq_coef > 0 else float("inf")
    budget = min(liq_budget, max(0.0, cap_vol))
    req = {k: max(0.0, requests.get(k, 0.0)) for k in order}
    tot = sum(req.values())
    f = 1.0 if tot <= budget + TOL else budget / tot
    out = {k: req[k] * f for k in order}
    reasons = {}
    for k in order:
        r = requests.get(k, 0.0)
        reasons[k] = "APPROVED" if out[k] >= r - 1e-12 else ("REJECT_LIQUIDITY" if out[k] <= 1e-12 else "PARTIAL_LIQUIDITY")
    for k in requests:
        if k not in out:
            out[k] = 0.0
            reasons[k] = "EXCLUDED"
    used = sum(out.values())
    return dict(approved=out, liquidity_left=max(0.0, liquidity - used * liq_coef),
                unmet={k: requests[k] - out[k] for k in requests}, reasons=reasons)


# ---- candidate B: bank's own risk-return asset choice (SPE_BANK_RISK) -------------------------
RATE_NFC = 0.0061   # booked NFC loan rate (Bank_Interest_Invoices, every year 2027-2055)
RATE_DEP = 0.0056   # booked deposit rate paid by the bank (same file); funding cost of any deposit-creating asset
PD_FLOOR = 0.001    # existing LOAN grade 'hi' default probability (credit_choice grid)
PD_LO = 0.02        # existing LOAN grade 'lo' default probability


def risk_mode():
    m = os.getenv("SPE_BANK_RISK", "") or "OFF"
    if m not in ("OFF", "BOOKED"):
        raise ValueError(("unknown SPE_BANK_RISK", m))
    return m


def pd_mode():
    m = os.getenv("SPE_BANK_RISK_PD", "") or "ARREARS"
    if m not in ("ARREARS", "FLOOR"):
        raise ValueError(("unknown SPE_BANK_RISK_PD", m))
    return m


def nfc_pd(arrears_open, incremental_open):
    """Default probability of the new NFC loan: the share of incremental NFC credit that was in arrears at the
    PREVIOUS accepted year-end (opening information), floored at the existing 'hi' grade. FLOOR mode ignores arrears."""
    if pd_mode() == "FLOOR" or incremental_open is None or incremental_open <= 1e-12:
        return PD_FLOOR
    share = max(0.0, arrears_open or 0.0) / incremental_open
    return min(1.0, max(PD_FLOOR, share))
