"""Time-tagged information, expectation, ordered settlement and local-map diagnostics. Default OFF; inputs never mutated; None = unidentified (never zero-filled)."""
STAGES = ("OPENING", "EXPECT", "SCREEN", "DELIVERY", "SETTLE", "CLOSE")
class FutureInformation(Exception): pass

class InfoSet:
    """Each variable is stored with the stage at which it becomes known; reading it at an earlier stage is rejected (no look-ahead)."""
    def __init__(self): self._v = {}
    def put(self, name, value, stage):
        if stage not in STAGES: raise ValueError("unknown stage " + str(stage))
        if name in self._v: raise ValueError("duplicate variable " + name)
        self._v[name] = (value, stage)
    def read(self, name, at):
        if at not in STAGES: raise ValueError("unknown stage " + str(at))
        value, stage = self._v[name]
        if STAGES.index(stage) > STAGES.index(at): raise FutureInformation(f"{name} known at {stage}, read at {at}")
        return value

def gdp_expectation(prev_output, prev_growth):
    """Existing proxy (behavior_run F_Yexp_real): previous real GDP x (1 + previous growth). None if either is None."""
    if prev_output is None or prev_growth is None: return None
    return prev_output * (1.0 + prev_growth)

def scale_by_expectation(prev_value, expected_output, prev_output):
    """ASSUMPTION A1 (proportional persistence): previous-year quantity scaled by expected/previous output. None if prev_value or expected is None."""
    if prev_output is None or prev_output <= 0: raise ValueError("previous output must be positive")
    if prev_value is None or expected_output is None: return None
    return prev_value * expected_output / prev_output

def liq_min_from_cells(boj_deposits_at_boj, bank_deposit_liabilities, factor):
    """Model parameter decomposition: factor x BOJ current accounts / bank deposit liabilities (factor is unidentified)."""
    if bank_deposit_liabilities <= 0: raise ValueError("deposits must be positive")
    return factor * boj_deposits_at_boj / bank_deposit_liabilities

def carry_leftover(free_screen, approved, cost):
    """Free liquidity left after approvals: free - cost x approved (None-propagating)."""
    if free_screen is None or approved is None: return None
    return free_screen - cost * approved

def ordered_settlement(funds, principal_due, orders_due, order):
    """Single explicit ordering of principal and investment-order payments out of one pool of realised funds (no re-use).
    PRINCIPAL_FIRST | ORDERS_FIRST | PRO_RATA. Unpaid principal stays as overdue claim; unpaid orders are cancelled (no delivery, no trade credit)."""
    for v in (funds, principal_due, orders_due):
        if v is None or v < 0: raise ValueError("invalid input")
    if order == "PRINCIPAL_FIRST": p = min(principal_due, funds); o = min(orders_due, funds - p)
    elif order == "ORDERS_FIRST": o = min(orders_due, funds); p = min(principal_due, funds - o)
    elif order == "PRO_RATA":
        tot = principal_due + orders_due
        if tot <= funds: p, o = principal_due, orders_due
        else: p, o = funds * principal_due / tot, funds * orders_due / tot
    else: raise ValueError("unknown order " + str(order))
    return dict(principal_paid=p, orders_paid=o, principal_overdue=principal_due - p, orders_cancelled=orders_due - o, leftover=funds - p - o)

def ordering_bounds(funds, principal_due, orders_due):
    """Range of outcomes across the three orderings (bounds, not a selection)."""
    r = [ordered_settlement(funds, principal_due, orders_due, k) for k in ("PRINCIPAL_FIRST", "ORDERS_FIRST", "PRO_RATA")]
    return dict(principal_paid_min=min(x["principal_paid"] for x in r), principal_paid_max=max(x["principal_paid"] for x in r), orders_paid_min=min(x["orders_paid"] for x in r), orders_paid_max=max(x["orders_paid"] for x in r))

def jacobian_columns(map_deltas, shifts, rows):
    """map_deltas[j] = T(x+shift_j e_j) - T(x) (full vector); returns J[r][c] over given coordinate list (rows == cols), slope = delta/shift. None if shift == 0."""
    n = len(rows); J = [[0.0] * n for _ in range(n)]
    for c, j in enumerate(rows):
        s = shifts[j]
        if s == 0: raise ValueError("zero shift")
        for r, i in enumerate(rows): J[r][c] = map_deltas[j][i] / s
    return J

def iteration_matrix(J, damping):
    n = len(J); return [[(1.0 - damping if i == j else 0.0) + damping * J[i][j] for j in range(n)] for i in range(n)]

def spectral_radius(M):
    import numpy as np
    return float(max(abs(np.linalg.eigvals(np.array(M, dtype=float)))))
