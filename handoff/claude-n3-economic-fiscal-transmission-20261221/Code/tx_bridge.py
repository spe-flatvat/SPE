"""Pure functions for the transmission diagnostic.  Static accounting identities on fixed outputs only; no model is re-run.
None = not identifiable (never replaced by zero or a residual)."""
from math import log, isnan
def _ok(*v): return all(x is not None and x == x for x in v)
def deflator(nominal, real):
    if not _ok(nominal, real) or real <= 0: return None
    return nominal / real
def price_volume(n0, y0, n1, y1):
    """Exact split of a nominal change: dN = P0*dY (volume) + Y0*dP (price) + dP*dY (cross); P = N/Y."""
    if not _ok(n0, y0, n1, y1) or y0 <= 0 or y1 <= 0: return None
    p0, p1 = n0 / y0, n1 / y1
    vol, pri, cross = p0 * (y1 - y0), y0 * (p1 - p0), (p1 - p0) * (y1 - y0)
    return dict(volume=vol, price=pri, cross=cross, total=n1 - n0)
def real_proxy(nominal_flow, deflator_):
    """Real-volume proxy of a nominal flow by the GDP deflator (a proxy: the consumption deflator is not in the fixed outputs)."""
    if not _ok(nominal_flow, deflator_) or deflator_ <= 0: return None
    return nominal_flow / deflator_
def implied_elasticity(y0, y1, k0, k1):
    """d ln Y / d ln K between two series at the same date; exists only if both log-changes are defined and K differs."""
    if not _ok(y0, y1, k0, k1) or min(y0, y1, k0, k1) <= 0: return None
    dk = log(k1 / k0)
    return None if abs(dk) < 1e-12 else log(y1 / y0) / dk
def branch(real, capacity, tol=1e-9):
    if not _ok(real, capacity): return None
    return "CAPACITY" if abs(real - capacity) <= tol else ("DEMAND" if real < capacity else "INVALID_REAL_ABOVE_CAPACITY")
def financing_residual(d_debt, pb, uncovered):
    """X = dDebt + PB + UncoveredNeed.  Unexplained by the fixed columns (interest, issuance, redemption, stock-flow are not separated)."""
    return d_debt + pb + uncovered if _ok(d_debt, pb, uncovered) else None
def pb_nontax_residual(d_pb, d_tax_total):
    """Part of the PB change not explained by total tax accrual change (expenditure, interest, social security, other): unidentified composition."""
    return d_pb - d_tax_total if _ok(d_pb, d_tax_total) else None
def other_tax_residual(total, income, corporate, consumption):
    return total - income - corporate - consumption if _ok(total, income, corporate, consumption) else None
def ratio(a, b):
    return a / b if _ok(a, b) and b != 0 else None
def log_ratio(a, b):
    """ln(a/b); None if undefined."""
    return log(a / b) if _ok(a, b) and a > 0 and b > 0 else None
def static_yield(base_wage, base_fin, r_wage=0.30, r_fin=0.20):
    """N3 income-tax accrual on GIVEN (unchanged) bases; used to separate a static yield from the yield after base feedback."""
    return r_wage * base_wage + r_fin * base_fin if _ok(base_wage, base_fin) else None
def feedback_effect(actual_delta, static_delta):
    """Part of the realised tax change that is due to the bases having moved: actual - static (sign kept)."""
    return actual_delta - static_delta if _ok(actual_delta, static_delta) else None
