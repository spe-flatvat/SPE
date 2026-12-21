"""Pure functions: opening balance sheet by sector and instrument.  Unit: caller's single unit.  State = {(sector, instrument): (asset, liability[, free_use])}.
None = unidentified: propagated, never replaced by 0 or a residual.  Default OFF: the existing opening values are kept.  No free-use funds are created."""
SECTORS = {"HH", "NFC", "FIN", "GOV", "SS", "ROW", "NPISH", "UNID", "GG", "BOJ"}

def _a(v): return v[0]
def _l(v): return v[1]

def counterpart_gap(bs, instrument):
    """sum(asset) - sum(liability) across sectors for one instrument; None if any side is unidentified."""
    a = l = 0.0
    for (s, i), v in bs.items():
        if i != instrument: continue
        if v[0] is None or v[1] is None: return None
        a += v[0]; l += v[1]
    return a - l

def sector_net(bs):
    """Financial net position (asset - liability) per sector; None if any instrument of that sector is unidentified.  Not net worth (real assets excluded)."""
    out = {}; bad = set()
    for (s, i), v in bs.items():
        if v[0] is None or v[1] is None: bad.add(s); continue
        out[s] = out.get(s, 0.0) + v[0] - v[1]
    for s in bad: out[s] = None
    return out

def difference(observed, model):
    return None if observed is None or model is None else observed - model

def fixed_rate_interest(balance, rate):
    """Arithmetic only (fixed rate x balance); not an endogenous effect."""
    return None if balance is None else balance * rate

def _copy(bs): return {k: tuple(v) for k, v in bs.items()}

def reclassify(bs, instrument, holder_from, holder_to, amount):
    """Move an existing asset between holders; total, issuer liability and net sum are unchanged."""
    if holder_from == holder_to or amount < 0: raise ValueError("invalid move")
    f = bs.get((holder_from, instrument))
    if f is None or f[0] is None or f[0] < amount - 1e-12: raise ValueError("holder balance insufficient or unidentified")
    r = _copy(bs); t = r.get((holder_to, instrument), (0.0, 0.0))
    if t[0] is None: raise ValueError("target unidentified")
    r[(holder_from, instrument)] = (f[0] - amount, f[1]) + tuple(f[2:])
    r[(holder_to, instrument)] = (t[0] + amount, t[1]) + tuple(t[2:])
    if abs(counterpart_gap(r, instrument) - counterpart_gap(bs, instrument)) > 1e-9: raise RuntimeError("total not conserved")
    return r

def _check_evidence(ev, target_period, model_boundary):
    if not ev or not ev.get("source") or not ev.get("key"): raise ValueError("evidence missing")
    if target_period is not None and ev.get("period") != target_period and ev.get("bridge") is None: raise ValueError("period mismatch without observed bridge")
    if model_boundary is not None and ev.get("boundary") != model_boundary: raise ValueError("boundary mismatch")

def replace_pair(bs, items, instrument, ev, target_period=None, model_boundary=None):
    """Limited replacement by an identified observed pair: items = [(sector, instrument, 'asset'|'liability', value)].  Both a holder side and an issuer side are required."""
    _check_evidence(ev, target_period, model_boundary)
    sides = {x[2] for x in items}
    if sides != {"asset", "liability"}: raise ValueError("one-sided replacement")
    r = _copy(bs)
    for s, i, side, val in items:
        if s not in SECTORS or s == "UNKNOWN" or i != instrument or (s, i) not in r: raise ValueError("unknown counterparty or instrument")
        if val is None or val < 0: raise ValueError("value")
        a, l = r[(s, i)][0], r[(s, i)][1]
        r[(s, i)] = (val, l) + tuple(r[(s, i)][2:]) if side == "asset" else (a, val) + tuple(r[(s, i)][2:])
    g = counterpart_gap(r, instrument)
    if g is None or abs(g) > 1e-9: raise ValueError("counterpart gap after replacement")
    return r

def add_unrecorded(bs, holder, instrument, amount, issuer, ev):
    """Add an observed stock missing in the model: both sides required; never usable as free funds."""
    if issuer is None or ev is None or not ev.get("source"): raise ValueError("counter-liability or evidence missing")
    if holder not in SECTORS or issuer not in SECTORS or amount < 0: raise ValueError("invalid")
    r = _copy(bs); h = r.get((holder, instrument), (0.0, 0.0)); i_ = r.get((issuer, instrument), (0.0, 0.0))
    r[(holder, instrument)] = (h[0] + amount, h[1], False); r[(issuer, instrument)] = (i_[0], i_[1] + amount) + tuple(i_[2:])
    if abs(counterpart_gap(r, instrument) - counterpart_gap(bs, instrument)) > 1e-9: raise RuntimeError("not balanced")
    return r

class OpeningBS:
    """Once-only initialisation with trial/commit/discard.  enabled=False (OFF): commit keeps the original opening."""
    def __init__(self, opening, enabled=False):
        self.original = _copy(opening); self.state = _copy(opening); self.enabled = enabled; self.keys = set(); self.done = False
    def trial(self): return _Trial(self)
class _Trial:
    def __init__(self, o): self.o = o; self.s = _copy(o.state); self.k = set(); self.open = True
    def replace_pair(self, items, instrument, ev, **kw):
        if ev.get("key") in self.o.keys or ev.get("key") in self.k: raise ValueError("duplicate evidence")
        self.s = replace_pair(self.s, items, instrument, ev, **kw); self.k.add(ev["key"])
    def reclassify(self, *a): self.s = reclassify(self.s, *a)
    def discard(self): self.open = False
    def commit(self):
        if not self.open: raise RuntimeError("closed")
        if self.o.done: raise ValueError("opening already initialised")
        self.open = False; self.o.done = True
        if self.o.enabled: self.o.state = self.s; self.o.keys |= self.k
        return _copy(self.o.state)
