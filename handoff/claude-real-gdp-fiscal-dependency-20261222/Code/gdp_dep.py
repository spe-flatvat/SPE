"""Pure diagnostic functions for real-GDP dependency decomposition.  No model state, no I/O, default = diagnostic only.
None = unidentified (never treated as zero)."""
import math

def implied_labor_index(capacity, k_open, tech, k0, elasticity=.35, y0=580.):
    """Invert capacity = y0*tech*(k/k0)^e*L^(1-e) (damage=0, disruption=1). Returns L (labor index x skill factor) or None."""
    if None in (capacity, k_open, tech, k0) or min(capacity, k_open, tech, k0) <= 0: return None
    return (capacity / (y0 * tech * (k_open / k0) ** elasticity)) ** (1. / (1. - elasticity))

def capacity_value(k_open, tech, labor_index, k0, elasticity=.35, y0=580., damage=0., disruption=1.):
    return y0 * tech * disruption * ((k_open - damage) / k0) ** elasticity * labor_index ** (1. - elasticity)

def log_decomp(ya, ka, la, yb, kb, lb, elasticity=.35):
    """ln(Ya/Yb) = e*ln(Ka/Kb) + (1-e)*ln(La/Lb) + residual (demand/other). Technology common."""
    if None in (ya, ka, la, yb, kb, lb): return None
    d = math.log(ya / yb); c = elasticity * math.log(ka / kb); l = (1. - elasticity) * math.log(la / lb)
    return dict(dlnY=d, capital=c, labor=l, other=d - c - l)

def level_decomp(ya, ca, yb, cb):
    """dY = dC*r_b + C_b*dr + dC*dr with r=Y/C (utilisation). Exact identity."""
    ra, rb = ya / ca, yb / cb; dC = ca - cb; dr = ra - rb
    return dict(dY=ya - yb, supply=dC * rb, demand=cb * dr, interaction=dC * dr)

def capital_roll(k_open, dep_rate, formation, damage=0., repair=0.):
    return k_open - dep_rate * k_open - damage + formation + repair

def k_diff_from_formation(dform, dep_rate, t):
    """Delta K_open[t] = sum_{s<t} (1-dep)^(t-1-s) * dform[s]  (damage/repair common)."""
    return sum(((1. - dep_rate) ** (t - 1 - s)) * dform[s] for s in range(t))

def adverse(diff, higher_is_better, tol):
    """Classify a signed difference (None -> UNID). Direction supplied by caller; |diff|<=tol -> NONE."""
    if diff is None: return "UNID"
    if abs(diff) <= tol: return "NONE"
    good = (diff > 0) == bool(higher_is_better)
    return "FAVOURABLE" if good else "ADVERSE"

def demand_margin(desired_real, capacity):
    """(desired - capacity)/capacity ; >0 means latent demand exceeds capacity (supply-bound). None if desired is not recorded (unidentified, not 0)."""
    if desired_real is None or capacity is None or capacity <= 0: return None
    return (desired_real - capacity) / capacity

def binding_branch(desired_real, capacity):
    """CAPACITY if desired>=capacity, DEMAND if desired<capacity, None if unidentified."""
    if desired_real is None or capacity is None: return None
    return "CAPACITY" if desired_real >= capacity else "DEMAND"
