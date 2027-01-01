"""FCE: Funds-Circulation Engine (Claude, 2026-12-20).
Limited re-derivation on FIXED annual accrual claims of the M21 agent-ON SQ C-0.5 peacetime path (Work bfa7394a).
No feedback of cash outcomes into GDP/demand/income is made here (partial re-derivation, NOT native bidirectional).
Double entry: every payment moves a deposit from payer to payee; FIN deposit = -sum(others) (issuer convention of Work).
"""
import collections, copy
import numpy as np

TOL = 1e-10          # clearing tolerance (same as Work Settlement.settle)
CASH_SECTORS_BASE = ("HH", "NFC", "GOV", "SS", "NPISH", "CLR", "ROW", "UNID")
CLOSURE = ("CLR", "ROW", "UNID")
SS_SCHEMES = ("SS_PEN", "SS_MED", "SS_LTC", "SS_OTH")
FUN = {"PEN": "SS_PEN", "MED": "SS_MED", "LTC": "SS_LTC", "OTH": "SS_OTH"}

class Opts(dict):
    """flags: row_fin clr_memo unid_memo noncash unid_ident ss_scheme repay ss_reserve_draw ; floor_frac"""
    DEFAULTS = dict(row_fin=False, clr_memo=False, unid_memo=False, noncash=False, unid_ident=False,
                    ss_scheme=False, repay=False, ss_reserve_draw=False, floor_frac=0.0)
    def __init__(self, **k):
        super().__init__(self.DEFAULTS); self.update(k)
    def __getattr__(self, n): return self[n]

def clear(claims, funding, cash_sectors, fixed_full=(), tol=TOL, maxit=20000):
    """Proportional gross clearing per payer (Work algorithm) with optional payers forced to pay in full (BOP conduit)."""
    out = collections.defaultdict(float)
    for p, q, i, a in claims: out[p] += a
    frac = collections.defaultdict(lambda: 1.0)
    for it in range(maxit):
        inc = collections.defaultdict(float)
        for p, q, i, a in claims: inc[q] += frac[p] * a
        mx = 0.0; new = {}
        for s in cash_sectors:
            if not out[s] or s in fixed_full: continue
            g = max(0.0, min(1.0, (funding.get(s, 0.0) + inc[s]) / out[s]))
            mx = max(mx, out[s] * abs(frac[s] - g)); new[s] = g
        frac.update(new)
        if mx <= tol: break
    else:
        raise RuntimeError("clearing did not converge")
    return frac, it

class Engine:
    def __init__(self, claims_by_year, fin_flow, opening_dep, opts, shares=None, noncash_items=(), unid_ident_fn=None,
                 pension_reserve0=0.0, arrears0=None, ext0=0.0):
        self.cy, self.fin, self.o, self.sh = claims_by_year, fin_flow, opts, shares
        self.dep = collections.defaultdict(float, opening_dep)
        self.noncash_items, self.unid_ident_fn = set(noncash_items), unid_ident_fn
        self.arrears = [dict(l) for l in (arrears0 or [])]           # open payables: dict(year,payer,payee,item,amount,outstanding)
        self.memo = []              # closure residual lines (not payable): (year,account,payer,payee,item,amount,kind)
        self.rows = []              # annual summary
        self.lines = []             # per year new unpaid lines (payables created)
        self.repay_lines = []       # repayments of earlier payables
        self.noncash = []           # non-cash memo ledger
        self.ext = ext0              # net foreign claims accumulated through BOP conduit (FIN)
        self.reserve = {"SS_PEN": pension_reserve0}
        self.reserve_draw = []      # own-scheme reserve drawdowns (scenario)
        self.asset_sale_fin = 0.0
        self.negdep = []
        self.ledger = []            # (year,payer,payee,item,accrual,paid)
        self.start_dep = dict(opening_dep)

    # ---- helpers
    def _split_ss(self, claims):
        sh = self.sh; res = []
        for p, q, item, a in claims:
            if p != "SS" and q != "SS": res.append((p, q, item, a)); continue
            if q == "SS" and item in ("employer_contribution", "household_contribution", "imputed_contribution_unclassified_payer"): col = "contrib_share"
            elif q == "SS" and item == "gov_to_ss_transfer": col = "public_share"
            elif q == "SS" and item == "gg_interest_received": col = "capital_share"
            elif p == "SS" and item == "ss_cash_benefits": col = "cash_benefit_share"
            elif p == "SS" and item.startswith("ss_inkind_market"): col = "inkind_market_share"
            elif p == "SS" and item.startswith("ss_inkind_nonmarket"): col = "inkind_nonmarket_share"
            elif p == "SS" and item == "gg_interest_paid": col = "contrib_share"
            else: raise KeyError(f"SS item without scheme rule: {p}->{q} {item}")
            for f, name in FUN.items():
                w = sh.loc[f, col]
                if w: res.append((name if p == "SS" else p, name if q == "SS" else q, item, a * w))
        return res

    def _transform(self, y, claims, record=False):
        o = self.o
        res = [(p, q, i, a) for p, q, i, a in claims if p != q]
        if o.noncash:
            keep = []
            for p, q, i, a in res:
                if i in self.noncash_items:
                    if record: self.noncash.append((y, p, q, i, a))
                else: keep.append((p, q, i, a))
            res = keep
        if o.unid_ident and self.unid_ident_fn:
            new = []
            for p, q, i, a in res:
                if p == "GOV" and q == "UNID" and (i.startswith("gov_other_outlay") or i.startswith("gov_expenditure_unclassified")):
                    parts = self.unid_ident_fn(y, a)          # list of (payee, item, amount)
                    for pe, it, am in parts: new.append(("GOV", pe, it, am))
                    new.append((p, q, i, a - sum(x[2] for x in parts)))
                else: new.append((p, q, i, a))
            res = new
        if o.ss_scheme: res = self._split_ss(res)
        return res

    def _dep_move(self, payer, payee, amt):
        self.dep[payer] -= amt; self.dep[payee] += amt

    # ---- one year
    def step(self, y):
        o = self.o
        claims = self._transform(y, self.cy[y], record=True)
        sectors = set(self.dep) | {p for p, q, i, a in claims} | {q for p, q, i, a in claims}
        sectors.discard("FIN")
        funding = {s: self.dep[s] + self.fin[y].get(s, 0.0) for s in sectors}
        # financing flows (bond issuance, loan repayment) are fixed fiscal/financial-kernel flows of the base path
        for s in sectors: self.dep[s] += self.fin[y].get(s, 0.0)
        neg = [(y, s, funding[s]) for s in sectors if funding[s] < -TOL]
        self.negdep += neg
        full = ("ROW",) if o.row_fin else ()
        frac, nit = clear(claims, funding, sorted(sectors), fixed_full=full)
        out_by = collections.defaultdict(float); inc_by = collections.defaultdict(float)
        new_unpaid = 0.0; unpaid_by_debtor = collections.defaultdict(float); memo_y = collections.defaultdict(float)
        for p, q, i, a in claims:
            paid = frac[p] * a; self._dep_move(p, q, paid); self.ledger.append((y, p, q, i, a, paid))
            out_by[p] += paid; inc_by[q] += paid
            un = a - paid
            if un > 1e-12:
                if (p == "CLR" and o.clr_memo) or (p == "UNID" and o.unid_memo):
                    self.memo.append((y, p, p, q, i, un, "closure_residual_not_payable")); memo_y[p] += un
                else:
                    self.arrears.append(dict(year=y, payer=p, payee=q, item=i, amount=un, out=un))
                    self.lines.append((y, p, q, i, a, un)); unpaid_by_debtor[p] += un; new_unpaid += un
        ca = 0.0
        if o.row_fin:                 # ROW paid in full: its net outflow is financed by FIN against a foreign claim (BOP financial account)
            ca = out_by["ROW"] - inc_by["ROW"]
            self.ext += ca
            # ROW deposit stays 0: the deposit is created in domestic hands by the payment itself (dep[ROW] balance below)
            self.dep["ROW"] += ca            # ROW overdraft (-ca) is converted to a foreign claim of FIN; deposits created in domestic hands = ca
        # optional repayment of earlier payables from payer's own deposit above floor (FIFO, uncalibrated)
        rep_y = 0.0
        if o.repay:
            outgo = out_by
            for it in range(100):
                moved = 0.0
                for ln in sorted((l for l in self.arrears if l["out"] > 1e-12 and l["year"] < y),
                                 key=lambda l: (l["year"], l["payer"], l["payee"], l["item"])):
                    d = ln["payer"]
                    if d in CLOSURE and (d != "UNID"): continue    # closure accounts have no own cash to repay with
                    avail = self.dep[d] - o.floor_frac * max(outgo.get(d, 0.0), 0.0)
                    r = min(max(avail, 0.0), ln["out"])
                    if r > 1e-12:
                        ln["out"] -= r; self._dep_move(d, ln["payee"], r); moved += r
                        self.repay_lines.append((y, d, ln["payee"], ln["item"], ln["year"], r))
                rep_y += moved
                if moved <= 1e-12: break
        # scenario: own-scheme reserve drawdown to settle that scheme's own open payables (pension only; legal basis unconfirmed)
        draw_y = 0.0
        if o.ss_reserve_draw:
            for sch, bal in list(self.reserve.items()):
                owed = sum(l["out"] for l in self.arrears if l["payer"] == sch and l["out"] > 1e-12)
                x = min(bal, owed)
                if x > 1e-12:
                    self.reserve[sch] -= x; self.dep[sch] += x          # assets sold to FIN against deposit creation
                    self.asset_sale_fin += x; draw_y += x
                    self.reserve_draw.append((y, sch, x))
                    left = x
                    for ln in sorted((l for l in self.arrears if l["payer"] == sch and l["out"] > 1e-12), key=lambda l: (l["year"], l["payee"], l["item"])):
                        r = min(left, ln["out"])
                        if r > 1e-12:
                            ln["out"] -= r; self._dep_move(sch, ln["payee"], r); left -= r
                            self.repay_lines.append((y, sch, ln["payee"], ln["item"], ln["year"], r))
                            rep_y += r
        stock = sum(l["out"] for l in self.arrears)
        rec = dict(year=y, claims_total=sum(a for _, _, _, a in claims), new_unpaid=new_unpaid, repaid=rep_y, reserve_drawn=draw_y,
                   payables_close=stock, memo_closure_residual=sum(memo_y.values()), bop_ca_financed=ca, ext_claims_close=self.ext,
                   iterations=nit, negative_funding_cases=len(neg))
        for s in sorted(unpaid_by_debtor): rec[f"unpaid_{s}"] = unpaid_by_debtor[s]
        for s in sorted(inc_by): rec[f"cash_in_{s}"] = inc_by[s]
        for s in sorted(out_by): rec[f"cash_out_{s}"] = out_by[s]
        for s in sorted(self.dep): rec[f"dep_{s}"] = self.dep[s]
        for s, v in self.payables().items(): rec[f"pay_{s}"] = v
        for s, v in self.receivables().items(): rec[f"recv_{s}"] = v
        self.rows.append(rec)

    def run(self, years):
        for y in years: self.step(y)
        return self

    def receivables(self):
        r = collections.defaultdict(float)
        for l in self.arrears: r[l["payee"]] += l["out"]
        return r
    def payables(self):
        r = collections.defaultdict(float)
        for l in self.arrears: r[l["payer"]] += l["out"]
        return r


    # ---- trial / commit support (no persistent update in a trial)
    def snapshot(self):
        return dict(dep=dict(self.dep), arrears=[dict(l) for l in self.arrears], ext=self.ext, reserve=dict(self.reserve),
                    asset_sale_fin=self.asset_sale_fin,
                    n=dict(memo=len(self.memo), rows=len(self.rows), lines=len(self.lines), repay=len(self.repay_lines), nc=len(self.noncash),
                           draw=len(self.reserve_draw), neg=len(self.negdep), ledger=len(self.ledger)))
    def restore(self, s):
        self.dep = collections.defaultdict(float, s["dep"]); self.arrears = [dict(l) for l in s["arrears"]]
        self.ext, self.reserve, self.asset_sale_fin = s["ext"], dict(s["reserve"]), s["asset_sale_fin"]
        for k, a in (("memo", "memo"), ("rows", "rows"), ("lines", "lines"), ("repay", "repay_lines"), ("nc", "noncash"), ("draw", "reserve_draw"), ("neg", "negdep"), ("ledger", "ledger")):
            del getattr(self, a)[s["n"][k]:]

class DuplicateCommit(Exception): pass

class Session:
    """Same-opening trial (any number, no persistent update) / commit once / discard / rollover."""
    def __init__(self, engine): self.e = engine; self.committed = []
    def trial(self, y, claims=None, fin=None):
        snap = self.e.snapshot(); old = (self.e.cy.get(y), self.e.fin.get(y))
        try:
            if claims is not None: self.e.cy[y] = claims
            if fin is not None: self.e.fin[y] = fin
            self.e.step(y); res = dict(self.e.rows[-1]); res["dep_after"] = dict(self.e.dep)
        finally:
            self.e.restore(snap); self.e.cy[y], self.e.fin[y] = old
        return res
    def commit(self, y, claims=None, fin=None):
        if y in self.committed: raise DuplicateCommit(f"year {y} already committed")
        if self.committed and y != self.committed[-1] + 1: raise ValueError("rollover must be consecutive")
        if claims is not None: self.e.cy[y] = claims
        if fin is not None: self.e.fin[y] = fin
        self.e.step(y); self.committed.append(y); return self.e.rows[-1]
    def discard(self, y): return None   # a trial leaves no state; discard is explicit no-op
