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


# ---- candidate CR: common credit risk, loan pricing, firm borrowing response -------------------------
# SPE_CR_RISK=ON    persistent credit-risk history (hazard, cure, loss) used by the bank's evaluation
# SPE_CR_PRICE=ON   (needs CR_RISK) bank quotes the new-loan rate; interest of drawn cohorts follows the quote
# SPE_CR_HURDLE=ON  (needs CR_PRICE) the firm declines a quote above its opening-information return on capital
LGD = 0.5
HORIZON = 5.0
NOISE = 1e-9                                   # float jitter (<< the 1e-8 model tolerance) is not a cure or a delinquency
EL_FLOOR = PD_FLOOR * LGD / HORIZON            # 0.0001: existing 'hi' grade expected loss per year
MARGIN = (RATE_NFC - RATE_DEP) - EL_FLOOR      # 0.0004: net margin the booked rate delivers at the floor risk
HIST = {}      # accepted year -> dict(A=NFC arrears at year end, inc=incremental NFC principal at year end)
QUOTE = {}     # drawing year -> accepted quote
OPEN_COHORTS = []   # [(drawing year, outstanding principal at the last accepted year end)]
NOW = RATE_NFC      # quote of the year being solved (scratch; recorded only for an accepted draw)


def cr_flags():
    risk, price, hurdle = (os.getenv(k, "") for k in ("SPE_CR_RISK", "SPE_CR_PRICE", "SPE_CR_HURDLE"))
    for k, v in (("SPE_CR_RISK", risk), ("SPE_CR_PRICE", price), ("SPE_CR_HURDLE", hurdle)):
        if v not in ("", "ON"):
            raise ValueError((k, v))
    if price and not risk or hurdle and not price:
        raise ValueError("SPE_CR_PRICE needs SPE_CR_RISK, SPE_CR_HURDLE needs SPE_CR_PRICE")
    if risk and risk_mode() != "OFF":
        raise ValueError("SPE_CR_RISK and SPE_BANK_RISK are exclusive")
    return bool(risk), bool(price), bool(hurdle)


def record_accepted(year, arrears_close, inc_close, cohorts, os_nfc=None, capital=None):
    """Once per accepted year (history is never rewritten by trials)."""
    if year in HIST:
        raise ValueError(("year recorded twice", year))
    HIST[year] = dict(A=float(arrears_close), inc=float(inc_close), os=os_nfc, K=capital)
    OPEN_COHORTS[:] = [(c["year"], c["principal"] - c["paid"]) for c in cohorts if c["principal"] - c["paid"] > 1e-12]


def record_return(year, os_nfc, capital):
    """Return-on-capital inputs of an accepted year, stored once (written after the credit record of the same year)."""
    if year not in HIST:
        raise ValueError(("credit record missing for", year))
    if HIST[year].get("os") is not None:
        raise ValueError(("return recorded twice", year))
    HIST[year]["os"], HIST[year]["K"] = os_nfc, capital


def record_quote(year, quote, drawn):
    if drawn > 1e-12:
        QUOTE[year] = quote


def cr_estimate(year):
    """Credit-risk terms from accepted years strictly before `year`. Zero-exposure years add nothing to numerator or
    denominator, so history never resets to 'clean' when lending stops."""
    new_cum = cured_cum = expo = 0.0
    prev_a = prev_inc = 0.0
    for y in sorted(k for k in HIST if k < year):
        a, inc = HIST[y]["A"], HIST[y]["inc"]
        expo += prev_inc
        d = a - prev_a
        if d > NOISE:
            new_cum += d                          # net increase of arrears = new delinquency
        elif d < -NOISE:
            cured_cum += -d                       # net decrease = cure/repayment (lower bound; offsetting flows unobservable)
        prev_a, prev_inc = a, inc
    hazard = new_cum / expo if expo > 1e-12 else None
    cure = min(1.0, cured_cum / new_cum) if new_cum > 1e-12 else None
    h = max(0.0, hazard) if hazard is not None else 0.0
    pcum = max(PD_FLOOR, 1.0 - (1.0 - min(h, 1.0)) ** HORIZON)       # cumulative probability over the maturity
    loss_share = 1.0 if cure is None else 1.0 - cure                 # uncured (incl. right-censored) share carries LGD
    el = max(EL_FLOOR, LGD * loss_share * pcum / HORIZON)           # expected loss per year, per unit lent
    status = "NO_ARREARS_OBSERVED" if cure is None else ("CURE_OBSERVED" if cured_cum > 0.0 else "CURE_NOT_YET_OBSERVED")
    return dict(hazard=hazard, cure_share=cure, p_cum=pcum, loss_given=LGD * loss_share, el_annual=el, status=status,
                new_cum=new_cum, cured_cum=cured_cum, exposure_years=expo)


def cr_quote(est, price_on):
    return max(RATE_NFC, RATE_DEP + est["el_annual"] + MARGIN) if price_on else RATE_NFC


def premium_interest():
    """Interest above the booked rate on outstanding principal of cohorts drawn at a quote above it."""
    return sum(p * max(0.0, QUOTE.get(y, RATE_NFC) - RATE_NFC) for y, p in OPEN_COHORTS)


def opening_return(year):
    """Return on capital of the latest accepted year before `year` (None if none recorded)."""
    ys = [y for y in HIST if y < year and HIST[y].get("os") is not None and HIST[y].get("K") is not None]
    if not ys:
        return None
    h = HIST[max(ys)]
    return firm_return(h["os"], h["K"])


def firm_return(os_nfc_prev, capital_prev):
    """Opening-information return on capital used by the firm hurdle (scope of the capital stock is unidentified)."""
    return os_nfc_prev / capital_prev if capital_prev and capital_prev > 0 else None


def firm_accepts(quote, rho):
    if rho is None:
        raise ValueError("firm hurdle needs the opening return on capital (os_nfc, capital_close of the previous accepted year)")
    return rho >= quote - 1e-15
