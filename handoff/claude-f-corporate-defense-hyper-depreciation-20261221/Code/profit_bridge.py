"""Corporate-sector (NFC+FIN) profit formation bridge. Pure functions, no I/O, trn JPY nominal.
accrued profit -> tax -> after-tax profit -> distribution -> retention -> investable funds.
Accrual and cash are separate. Profit keeps its sign. Non-cash income is never added to cash.
Residuals that the inputs cannot explain are returned as `unattributed_cash_residual`, never as profit."""
from copy import deepcopy
DEFAULT_PARAMS = dict(tax_mode="existing",      # existing | diagnostic
                      tau=0.0,                    # diagnostic effective rate on tax base
                      dist_mode="existing",       # existing | profit_linked
                      payout_cap=1.0,             # dividends declared <= payout_cap * max(0, after-tax profit)
                      lcf=False, lcf_cap=0.5,     # loss carry-forward (assumption), usage cap share of positive base
                      tax_paid_ratio=None)        # None: paid=accrued; else fixed paid share (arrears carried)
def initial_state():
    return dict(loss_cf=0.0, tax_arrears=0.0, div_payable=0.0)
def step(x, p, s):
    """x: dict(os_net, prop_rec, prop_paid_nondiv, div_existing, tax_existing, transfers_net, cfc_cash,
    noncash_in, noncash_out, capex, residual). Returns (out, new_state). Inputs/state are not mutated."""
    p = {**DEFAULT_PARAMS, **p}; s = deepcopy(s)
    for k in ("os_net","prop_rec","prop_paid_nondiv","div_existing","tax_existing","transfers_net","cfc_cash","capex"):
        if k not in x: raise KeyError(k)
    noncash_in = x.get("noncash_in", 0.0); noncash_out = x.get("noncash_out", 0.0); resid = x.get("residual", 0.0)
    if min(x["div_existing"], x["tax_existing"], x["cfc_cash"], x["capex"], noncash_in, noncash_out) < 0:
        raise ValueError("negative flow where a non-negative amount is required")
    entre = x["os_net"] + x["prop_rec"] - x["prop_paid_nondiv"]        # pre-tax, pre-distribution accrued profit (signed)
    base = entre; lcf_use = 0.0
    if p["lcf"]:
        if base < 0: s["loss_cf"] += -base
        else:
            lcf_use = min(s["loss_cf"], p["lcf_cap"] * base); s["loss_cf"] -= lcf_use
    taxable = max(0.0, base - lcf_use)
    tax_diag = p["tau"] * taxable
    tax = x["tax_existing"] if p["tax_mode"] == "existing" else tax_diag
    paid_ratio = 1.0 if p["tax_paid_ratio"] is None else p["tax_paid_ratio"]
    tax_paid_now = tax * paid_ratio; new_arrears = tax - tax_paid_now
    after_tax = entre - tax
    cap = p["payout_cap"] * max(0.0, after_tax)
    div_decl = x["div_existing"] if p["dist_mode"] == "existing" else min(x["div_existing"], cap)
    retention = after_tax - div_decl + x["transfers_net"]               # accrual net saving (signed)
    gross_saving_cash = retention + x["cfc_cash"] - noncash_in + noncash_out   # non-cash income removed from cash
    room = gross_saving_cash + new_arrears + div_decl                    # cash before settling old tax arrears and dividends
    tax_repay = min(s["tax_arrears"], max(0.0, room)); room -= tax_repay  # tax settled before dividends
    div_paid = min(div_decl + s["div_payable"], max(0.0, room)); room -= div_paid
    s["tax_arrears"] += new_arrears - tax_repay
    prev_payable = s["div_payable"]; s["div_payable"] = div_decl + prev_payable - div_paid
    investable = room                                                      # = gross_saving_cash + new_arrears + div_decl - tax_repay - div_paid
    tax_paid = tax_paid_now + tax_repay
    out = dict(entrepreneurial_profit=entre, tax_base=base, taxable_after_lcf=taxable, lcf_use=lcf_use, loss_cf_close=s["loss_cf"],
               tax_existing=x["tax_existing"], tax_diagnostic=tax_diag, tax_accrued=tax, tax_paid=tax_paid, tax_new_arrears=new_arrears, tax_repaid=tax_repay, tax_arrears_close=s["tax_arrears"],
               after_tax_profit=after_tax, dividends_existing=x["div_existing"], dividends_declared=div_decl, dividends_paid=div_paid,
               dividends_payable_close=s["div_payable"], retention_accrual=retention, noncash_income=noncash_in,
               gross_saving_cash=gross_saving_cash, investable_funds=investable, capex=x["capex"],
               funding_gap=investable - x["capex"], unattributed_cash_residual=resid,
               net_lending_reproduced=retention + x["cfc_cash"] - x["capex"] + resid)
    return out, s
def compare(base, alt):
    """Fixed-input difference between two step outputs (alt - base) and the return conditions to other modules."""
    d = {k: alt[k] - base[k] for k in ("tax_accrued","tax_paid","after_tax_profit","dividends_declared","dividends_paid","retention_accrual","investable_funds")}
    d["to_fiscal_delta_tax_paid"] = d["tax_paid"]
    d["to_settlement_delta_dividends_paid_unallocated_holders"] = d["dividends_paid"]
    d["to_investment_delta_investable_funds"] = d["investable_funds"]
    return d
class Session:
    """trial / commit / discard with annual iteration; duplicate commit of a year is rejected."""
    def __init__(self, params): self.p = params; self.s = initial_state(); self.hist = {}; self._trial = None
    def trial(self, year, x):
        if year in self.hist: raise RuntimeError("duplicate commit year %s" % year)
        out, s2 = step(x, self.p, self.s); self._trial = (year, out, s2); return out
    def commit(self):
        if self._trial is None: raise RuntimeError("nothing to commit")
        y, out, s2 = self._trial
        if y in self.hist: raise RuntimeError("duplicate commit year %s" % y)
        self.hist[y] = out; self.s = s2; self._trial = None; return out
    def discard(self): self._trial = None
