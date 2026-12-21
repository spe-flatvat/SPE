"""Evidence-based formation of government non-market / capital / import-content transactions.
Pure functions + a trial/commit/discard ledger.  None = unidentified (kept as UNID).  Default OFF.
Units: trillion JPY.  A transaction is a dict {payer, payee, nature, accrued, cash, key}.
Natures: CASH_PAYMENT, NONCASH_IMPUTED, NONCASH_CFC (cash must be 0)."""
import math
TOL = 1e-9
NONCASH = {"NONCASH_IMPUTED", "NONCASH_CFC"}
class FormationError(ValueError): pass

def _chk(x, name):
    if x is None or isinstance(x, bool) or not isinstance(x, (int, float)) or math.isnan(x) or x < 0: raise FormationError(f"{name} invalid: {x!r}")

def producer_aggregate_split(accrued, cash, import_share):
    """Regular-year rule 'via producer aggregate': domestic part -> NFC, import content -> ROW.  import_share None -> not identified (None)."""
    if import_share is None: return None
    _chk(accrued, "accrued"); _chk(cash, "cash")
    if not 0 <= import_share <= 1: raise FormationError("import_share outside [0,1]")
    if cash > accrued + TOL: raise FormationError("cash exceeds accrued")
    return {"NFC": (accrued * (1 - import_share), cash * (1 - import_share)), "ROW": (accrued * import_share, cash * import_share)}

def capex_split(gross, import_share): return producer_aggregate_split(gross, gross, import_share)

def remove_noncash(txn):
    """A non-cash nature (imputed, CFC) must carry no cash: return the txn with cash 0 and the cash removed from BOTH sides."""
    removed = txn["cash"]; out = dict(txn, cash=0.0, nature=txn["nature"]);  return out, removed

def split_txn(txn, parts, existing_keys=(), removed_cash=0.0):
    """Split one UNID-payee (or UNID-payer) transaction into identified parts + residual UNID.
    parts: list of dict(party, nature, accrued, cash, key).  Accrued is conserved; cash is conserved except an explicit
    removed_cash (non-cash content), which leaves BOTH sides of the transaction."""
    side = "payee" if txn["payee"] == "UNID" else ("payer" if txn["payer"] == "UNID" else None)
    if side is None: raise FormationError("transaction has no UNID side")
    seen = set(existing_keys)
    for p in parts:
        for k in ("party", "accrued", "cash", "key", "nature"):
            if k not in p: raise FormationError(f"part missing {k}")
        if p["party"] in (None, "UNID"): raise FormationError("identified part needs an identified party")
        _chk(p["accrued"], "part accrued"); _chk(p["cash"], "part cash")
        if p["nature"] in NONCASH and p["cash"] > TOL: raise FormationError("non-cash nature with cash")
        if p["cash"] > p["accrued"] + TOL: raise FormationError("part cash exceeds accrued")
        if p["key"] in seen or not p["key"]: raise FormationError("duplicate or empty evidence key")
        seen.add(p["key"])
    _chk(removed_cash, "removed_cash")
    ra = txn["accrued"] - sum(p["accrued"] for p in parts)
    rc = txn["cash"] - sum(p["cash"] for p in parts) - removed_cash
    if ra < -TOL or rc < -TOL: raise FormationError("parts exceed original")
    res = dict(txn, accrued=max(ra, 0.0), cash=max(rc, 0.0), nature="UNIDENTIFIED", key=txn["key"] + ":residual")
    out = [dict(txn, **{side: p["party"]}, accrued=p["accrued"], cash=p["cash"], nature=p["nature"], key=p["key"]) for p in parts]
    return out + [res]

def deposit_effects(orig, pieces, removed_cash=0.0):
    """Deposit change by holder relative to the booked original (cash only).  The side holding UNID is the receiving
    side if UNID is payee (gains cash) and the paying side otherwise.  The other side's counterparty (GOV, SS ...) gains
    removed_cash when it is the payer of removed cash (its outlay disappears); the sum over holders is 0 only when removed_cash = 0."""
    recv = orig["payee"] == "UNID"; sign = 1 if recv else -1; ukey = "payee" if recv else "payer"; okey = "payer" if recv else "payee"
    eff = {}
    for p in pieces: eff[p[ukey]] = eff.get(p[ukey], 0.0) + sign * p["cash"]
    eff["UNID"] = eff.get("UNID", 0.0) - sign * orig["cash"]
    if removed_cash: eff[orig[okey]] = eff.get(orig[okey], 0.0) + (removed_cash if recv else -removed_cash)
    return eff

def demand_remainder_after(remainder, connected_domestic):
    _chk(remainder, "remainder"); _chk(connected_domestic, "connected")
    if connected_domestic > remainder + TOL: raise FormationError("connected demand exceeds remainder")
    return remainder - connected_domestic

def unpaid(txn): return txn["accrued"] - txn["cash"]

def carry_forward(open_payable, txns):
    """Next-year opening payable = previous payable + new unpaid (never netted against other counterparties)."""
    out = dict(open_payable)
    for t in txns:
        u = unpaid(t)
        if u > TOL: out[(t["payer"], t["payee"])] = out.get((t["payer"], t["payee"]), 0.0) + u
    return out

def gov_cash_effect(removed_cash_by_gov):
    """Removing a non-cash item from the government's cash outlay raises GOV cash (and lowers needed financing) one-for-one.  Recorded, not applied."""
    _chk(removed_cash_by_gov, "removed"); return {"GOV_cash_delta": removed_cash_by_gov, "GOV_financing_need_delta": -removed_cash_by_gov}

def gap_decomposition(debt_a, debt_b, pb_a, pb_b, unc_a, unc_b):
    """Annual decomposition of the debt gap A-B (lists by year, first element = base year with equal debt).
    need_t = d(debt)_t + uncovered_t ;  gap_t - gap_{t-1} = d(need) - d(uncovered)."""
    rows, gap = [], debt_a[0] - debt_b[0]
    for t in range(1, len(debt_a)):
        na = debt_a[t] - debt_a[t-1] + unc_a[t]; nb = debt_b[t] - debt_b[t-1] + unc_b[t]
        dn, du = na - nb, unc_a[t] - unc_b[t]; gap += dn - du
        rows.append(dict(t=t, d_need=dn, d_unc=du, d_pb=pb_a[t] - pb_b[t], gap=gap))
    return rows

class FormationLedger:
    """Annual trial/commit/discard.  Default OFF: commit returns the original transactions unchanged."""
    def __init__(self, enabled=False): self.enabled = enabled; self.committed = {}; self.keys = set(); self._trial = None
    def trial(self, year):
        if year in self.committed: raise FormationError("year already committed")
        self._trial = dict(year=year, adds=[]); return self
    def add_split(self, orig, parts, removed_cash=0.0):
        if self._trial is None: raise FormationError("no trial")
        pieces = split_txn(orig, parts, self.keys | {k for _, ps in self._trial["adds"] for k in [p["key"] for p in ps]}, removed_cash)
        self._trial["adds"].append((orig, pieces)); return pieces
    def commit(self):
        if self._trial is None: raise FormationError("no trial")
        y = self._trial["year"]
        if not self.enabled:
            self._trial = None; return [o for o, _ in []]
        if y in self.committed: raise FormationError("year already committed")
        for _, ps in self._trial["adds"]:
            for p in ps: self.keys.add(p["key"])
        self.committed[y] = self._trial["adds"]; self._trial = None; return self.committed[y]
    def discard(self): self._trial = None
