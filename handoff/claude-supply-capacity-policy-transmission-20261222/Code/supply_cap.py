"""Pure diagnostic functions for supply-capacity transmission.  Default OFF, no model state.  None = unidentified (never 0)."""
import math

def employed_by_band(pop, rates):
    if len(pop) != len(rates) or any(r is None for r in rates) or any(p is None for p in pop): return None
    return sum(p * r for p, r in zip(pop, rates))

def raise_rates_to_reference(rates, target_idx, ref_idx):
    """Upper-bound scenario: raise listed bands to the observed rate of a reference band; never lowers a rate."""
    out = list(rates)
    for i in target_idx: out[i] = max(out[i], rates[ref_idx])
    return out

def labor_log_effect(new, base):
    if new is None or base is None or new <= 0 or base <= 0: return None
    return math.log(new / base)

def capacity_log_effect(dln_labor, dln_capital, elasticity=.35):
    if dln_labor is None or dln_capital is None: return None
    return (1. - elasticity) * dln_labor + elasticity * dln_capital

def formation_split(gross, dep):
    """(replacement, expansion, shortfall): replacement=min(gross,dep); expansion=max(gross-dep,0); shortfall=max(dep-gross,0)."""
    return [min(gross, dep), max(gross - dep, 0.), max(dep - gross, 0.)]

def capital_path(k0, dep_rate, flows, excluded=None):
    """K[t+1]=K[t]*(1-dep)+flow[t]-excluded[t].  Fixed-input re-derivation (not an endogenous re-run)."""
    ks = [k0]
    for i, f in enumerate(flows):
        x = excluded[i] if excluded is not None else 0.
        ks.append(ks[-1] * (1. - dep_rate) + f - x)
    return ks

def pension_exposure(pop_by_age, lo, hi):
    """Population with lo <= age < hi (exposure to a start-age change; NOT an employment effect)."""
    return sum(v for a, v in pop_by_age.items() if lo <= a < hi)

def window_status(year, start, end):
    return "BEFORE" if year < start else ("AFTER" if year > end else "DURING")

def demand_excess(desired, capacity):
    if desired is None or capacity is None: return None
    return max(desired - capacity, 0.)

class AssetLedger:
    """trial -> commit/discard; one asset id can be committed/trialled once (double-count guard). enabled=False -> no effect."""
    def __init__(self, enabled=False):
        self.enabled = enabled; self._trial = {}; self._done = {}
    def trial(self, asset_id, year, amount):
        if not self.enabled: return
        if asset_id in self._done or asset_id in self._trial: raise ValueError(f"duplicate asset {asset_id}")
        self._trial[asset_id] = (year, amount)
    def commit(self, asset_id, year):
        if not self.enabled or asset_id not in self._trial: return 0.
        y, a = self._trial.pop(asset_id); self._done[asset_id] = (year, a); return a
    def discard(self, asset_id): self._trial.pop(asset_id, None)
    def total(self): return sum(a for _, a in self._done.values())
