"""External settlement and financial-account routes.  Pure functions, trn JPY unless stated.

Design rules (all enforced in code, not only documented)
 * every route states: funding source, counter-account, upper bound, and returns the entries it books;
 * entries are double-entry: sum(assets "A:") - sum(liabilities "L:") is unchanged by every transaction route;
 * an unpaid remainder is returned as `unpaid` (preserved claim); nothing is cancelled, forced into cash or created;
 * customer deposits of a bank ("L:DEP") and the bank's own settlement assets ("A:RESERVE") are separate accounts;
 * valuation changes are separate entries (kind="valuation"), never cash, income or GDP;
 * reinvested earnings are non-cash (equity position only);
 * a BOP residual is reported, never filled (no automatic financing, no reserve asset, no central-bank top-up);
 * Session.trial / commit / discard; a second commit for the same (year, key) is rejected; routes=() is a strict no-op.
"""
from copy import deepcopy
import hashlib, json
INF = float("inf")
EPS = 1e-12

def _need(cond, msg):
    if not cond:
        raise ValueError(msg)

def _entry(holder, inst, delta, route, kind="transaction", claim=""):
    return dict(holder=holder, inst=inst, delta=delta, route=route, kind=kind, claim=claim)

def _result(route, due, paid, entries, source, counter, cap, cap_used, **extra):
    _need(-1e-9 <= paid <= due + 1e-9, "paid outside [0, due]")
    paid = min(max(paid, 0.0), due)
    return dict(route=route, due=due, paid=paid, unpaid=due - paid, entries=entries, source=source, counter=counter,
                cap=cap, cap_used=cap_used, **extra)

def _claim_entries(payee, payer_side_liab, q, route, claim):
    # extinguish the payee's claim on the non-resident payer and the matching liability of the payer
    return [_entry(payee, "A:CLAIM_ROW", -q, route, claim=claim), (_entry("ROW", payer_side_liab, -q, route, claim=claim))]

# ---------------------------------------------------------------- A. yen deposit settlement (book transfer inside the deposit-taking sector)
def settle_deposit(due, payer_dep, cap=INF, payee="NFC", payer="ROW", claim=""):
    """Payer pays from its own JPY deposit; payee deposit +q; the bank's customer-deposit liability only changes holder."""
    _need(due >= 0 and payer_dep >= -EPS and cap >= 0, "negative input")
    q = min(due, max(payer_dep, 0.0), cap)
    e = [_entry(payer, "A:DEP_JPY", -q, "YEN_DEPOSIT", claim=claim), _entry(payee, "A:DEP_JPY", q, "YEN_DEPOSIT", claim=claim),
         _entry(payee, "A:CLAIM_ROW", -q, "YEN_DEPOSIT", claim=claim), _entry("ROW", "L:CLAIM_ROW", -q, "YEN_DEPOSIT", claim=claim)]
    return _result("YEN_DEPOSIT", due, q, e, "payer_jpy_deposit", "payee_jpy_deposit", cap, q)

# ---------------------------------------------------------------- B. foreign-currency asset settlement (units kept in the currency)
def settle_fx(due_jpy, rate, payer_units, cap_jpy=INF, payee="NFC", claim=""):
    """Payer pays in currency units from its own FX holding at the transaction-date rate; payee receives FX units (no conversion)."""
    _need(due_jpy >= 0 and rate > 0 and payer_units >= -EPS, "invalid input")
    units = min(due_jpy / rate, max(payer_units, 0.0), cap_jpy / rate if cap_jpy < INF else INF)
    q = units * rate
    e = [_entry("ROW", "A:FX_UNITS", -units, "FX_ASSET", claim=claim), _entry(payee, "A:FX_UNITS", units, "FX_ASSET", claim=claim),
         _entry(payee, "A:CLAIM_ROW", -q, "FX_ASSET", claim=claim), _entry("ROW", "L:CLAIM_ROW", -q, "FX_ASSET", claim=claim)]
    return _result("FX_ASSET", due_jpy, q, e, "payer_fx_holding", "payee_fx_holding", cap_jpy, q, units=units, rate=rate)

def revalue(units, rate0, rate1):
    """Valuation only: no cash, no income, no GDP.  Returns valuation in JPY and the new JPY carrying value."""
    _need(rate0 > 0 and rate1 > 0, "invalid rate")
    v = units * (rate1 - rate0)
    return dict(kind="valuation", valuation_jpy=v, cash=0.0, income=0.0, gdp=0.0, carrying_jpy=units * rate1)

# ---------------------------------------------------------------- C. bank purchase of the claim (diagnostic route; constrained by FIN capital and liquidity)
def settle_bank_purchase(due, fin, params, cap=INF, claim=""):
    """The deposit-taker buys the payee's claim on ROW and credits the payee's deposit.  Uses the same diagnostic limits as fixed fin_credit:
    capital/assets >= k_min and reserves/deposits >= liq_min after the leak share.  fin: dict(equity, reserves, deposits, assets)."""
    p = dict(k_min=0.0371, liq_min=0.15, leak=0.05); p.update(params or {})
    for k in ("equity", "reserves", "deposits", "assets"):
        _need(k in fin, "missing " + k)
    cap_cap = max(0.0, fin["equity"] / p["k_min"] - fin["assets"]) if p["k_min"] > 0 else INF
    free = max(0.0, fin["reserves"] - p["liq_min"] * fin["deposits"])
    cap_liq = free / (p["leak"] + p["liq_min"]) if (p["leak"] + p["liq_min"]) > 0 else INF
    q = min(due, cap, cap_cap, cap_liq)
    e = [_entry("FIN", "A:CLAIM_ROW_BANK", q, "BANK_PURCHASE", claim=claim), _entry("NFC", "A:DEP_JPY", q, "BANK_PURCHASE", claim=claim), _entry("FIN", "L:DEP", q, "BANK_PURCHASE", claim=claim),
         _entry("NFC", "A:CLAIM_ROW", -q, "BANK_PURCHASE", claim=claim), _entry("ROW", "L:CLAIM_ROW", -q, "BANK_PURCHASE", claim=claim), _entry("ROW", "L:CLAIM_BANK", q, "BANK_PURCHASE", claim=claim)]
    leak_memo = p["leak"] * q
    bind = "capital" if q == cap_cap and cap_cap <= cap_liq and q < due else ("liquidity" if q == cap_liq and q < due else ("cap" if q == cap and q < due else "none"))
    return _result("BANK_PURCHASE", due, q, e, "fin_balance_sheet_headroom", "fin_claim_on_row", min(cap, cap_cap, cap_liq), q, leak_memo=leak_memo,
                   cap_capital=cap_cap, cap_liquidity=cap_liq, binding=bind, diagnostic=True)

# ---------------------------------------------------------------- D. investor-funded financial-account route (diagnostic route; funded by existing domestic deposits)
def settle_investor_funded(due, investor_dep, cap=INF, floor=0.0, investor="HH", claim=""):
    """A domestic investor pays the payee with its existing JPY deposit and takes over the payee's claim as a claim on ROW
    (portfolio/other investment).  Domestic net claim on ROW is unchanged; only its holder and the payee's cash change."""
    _need(due >= 0 and investor_dep >= -EPS and cap >= 0 and floor >= 0, "negative input")
    q = min(due, cap, max(0.0, investor_dep - floor))
    e = [_entry(investor, "A:DEP_JPY", -q, "INVESTOR_FUNDED", claim=claim), _entry("NFC", "A:DEP_JPY", q, "INVESTOR_FUNDED", claim=claim),
         _entry("NFC", "A:CLAIM_ROW", -q, "INVESTOR_FUNDED", claim=claim), _entry(investor, "A:CLAIM_ROW_INV", q, "INVESTOR_FUNDED", claim=claim),
         _entry("ROW", "L:CLAIM_ROW", -q, "INVESTOR_FUNDED", claim=claim), _entry("ROW", "L:CLAIM_INV", q, "INVESTOR_FUNDED", claim=claim)]
    return _result("INVESTOR_FUNDED", due, q, e, "investor_existing_jpy_deposit", "investor_claim_on_row", cap, q, diagnostic=True)

# ---------------------------------------------------------------- E. offset (same counterparty, same currency, same agreement); no cash
def offset(a_due, b_due, same_counterparty, same_currency, agreed):
    if not (same_counterparty and same_currency and agreed):
        return dict(route="OFFSET", amount=0.0, a_after=a_due, b_after=b_due, source="none", counter="none", cash=0.0)
    q = min(a_due, b_due)
    return dict(route="OFFSET", amount=q, a_after=a_due - q, b_after=b_due - q, source="mutual_claims", counter="mutual_claims", cash=0.0)

# ---------------------------------------------------------------- F. old-claim recovery only from funds left after current dues
def recover_old(old_claims, funds_left):
    """FIFO recovery of old claims; never from the current-year dues funds; returns recovered per origin year and the remaining funds."""
    _need(funds_left >= -EPS, "negative funds")
    rec, rem = {}, max(funds_left, 0.0)
    for y in sorted(old_claims):
        q = min(old_claims[y], rem); rec[y] = q; rem -= q
    return dict(route="OLD_RECOVERY", recovered=rec, total=sum(rec.values()), funds_left=rem, remaining_claims={y: old_claims[y] - rec[y] for y in old_claims})

# ---------------------------------------------------------------- G. explicit trade credit envelope (classification only)
def classify_trade_credit(unpaid, envelope):
    """Unpaid amount up to an evidenced trade-credit envelope is 'TRADE_CREDIT'; the rest is 'ARREARS'.  No cash, no cancellation."""
    _need(unpaid >= 0 and envelope >= 0, "negative input")
    tc = min(unpaid, envelope)
    return dict(route="TRADE_CREDIT", trade_credit=tc, arrears=unpaid - tc, cash=0.0)

# ---------------------------------------------------------------- H. non-cash reinvested earnings
def reinvest_noncash(accrued_reinvest, receiver="NFC"):
    """Equity position +x on the resident side and on the non-resident side; no deposit, no claim, no cash."""
    e = [_entry(receiver, "A:EQUITY_ABROAD", accrued_reinvest, "REINVEST_NONCASH"), _entry("ROW", "L:EQUITY_DOMESTIC_REINV", accrued_reinvest, "REINVEST_NONCASH")]
    return dict(route="REINVEST_NONCASH", entries=e, cash=0.0, claim_change=0.0)

# ---------------------------------------------------------------- I. BOP reconciliation: residual is reported, never filled
def bop_reconcile(ca, ka, fa_net_acq, eo_reported=None):
    """Sign convention (resident view): CA, KA = net receipts (+ surplus); FA = net acquisition of external financial assets (+ outflow).
    Identity: CA + KA = FA + EO  =>  residual_identified = CA + KA - FA.  EO is the reported error/omission (not computed by filling)."""
    res = ca + ka - fa_net_acq
    out = dict(ca=ca, ka=ka, fa=fa_net_acq, residual=res, filled=False)
    if eo_reported is not None:
        out["eo_reported"] = eo_reported; out["unexplained_after_eo"] = res - eo_reported
    return out

# ---------------------------------------------------------------- accounting helpers
def book(accounts, entries, tag=None):
    """Apply entries to a copy of the accounts; return (new_accounts, invariant_change).  Invariant: sum(A) - sum(L)."""
    acc = deepcopy(accounts); a0 = _net(acc)
    for e in entries:
        if e["kind"] == "memo":
            continue
        k = (e["holder"], e["inst"]); acc[k] = acc.get(k, 0.0) + e["delta"]
    return acc, _net(acc) - a0

def _net(acc):
    s = 0.0
    for (h, i), v in acc.items():
        s += v if i.startswith("A:") else (-v if i.startswith("L:") else 0.0)
    return s

def roll_identity(opening, entries, closing, tol=1e-9):
    """opening + sum(entries) == closing for every account; returns max abs error."""
    keys = set(opening) | set(closing) | {(e["holder"], e["inst"]) for e in entries if e["kind"] != "memo"}
    err = 0.0
    for k in keys:
        d = sum(e["delta"] for e in entries if e["kind"] != "memo" and (e["holder"], e["inst"]) == k)
        err = max(err, abs(opening.get(k, 0.0) + d - closing.get(k, 0.0)))
    return err

# ---------------------------------------------------------------- yearly orchestration with trial / commit / discard
ORDER = ("OFFSET", "YEN_DEPOSIT", "FX_ASSET", "BANK_PURCHASE", "INVESTOR_FUNDED")

def settle_year(accounts, claims, routes=(), params=None):
    """claims: list of dict(id, payee, payer='ROW', due_jpy). routes: subset of ORDER.  routes=() is a strict no-op
    (all claims unpaid, accounts returned unchanged).  Returns dict(accounts, entries, lines, unpaid_total)."""
    p = dict(params or {}); acc = deepcopy(accounts); entries, lines = [], []
    for r in routes:
        _need(r in ORDER, "unknown route " + str(r))
    for c in claims:
        _need(c["due_jpy"] >= 0, "negative claim")
        rem = c["due_jpy"]
        for r in [x for x in ORDER if x in routes]:
            if rem <= EPS:
                break
            if r == "YEN_DEPOSIT":
                res = settle_deposit(rem, acc.get(("ROW", "A:DEP_JPY"), 0.0), p.get("cap_yen", INF), payee=c["payee"], claim=c["id"])
            elif r == "FX_ASSET":
                res = settle_fx(rem, p.get("fx_rate", 1.0), acc.get(("ROW", "A:FX_UNITS"), 0.0), p.get("cap_fx", INF), payee=c["payee"], claim=c["id"])
            elif r == "BANK_PURCHASE":
                fin = dict(equity=acc.get(("FIN", "A:EQUITY"), 0.0), reserves=acc.get(("FIN", "A:RESERVE"), 0.0), deposits=acc.get(("FIN", "L:DEP"), 0.0), assets=p.get("fin_assets", 0.0))
                res = settle_bank_purchase(rem, fin, p.get("fin_params"), p.get("cap_bank", INF), claim=c["id"])
            elif r == "INVESTOR_FUNDED":
                res = settle_investor_funded(rem, acc.get(("HH", "A:DEP_JPY"), 0.0), p.get("cap_investor", INF), p.get("investor_floor", 0.0), claim=c["id"])
            elif r == "OFFSET":
                continue
            if res["paid"] > 0:
                acc, d = book(acc, res["entries"]); _need(abs(d) < 1e-9, "route broke A-L invariant: " + r)
                entries += res["entries"]
            lines.append(dict(claim=c["id"], route=r, due=rem, paid=res["paid"], source=res["source"], counter=res["counter"], cap=res["cap"]))
            rem -= res["paid"]
        c["unpaid_after"] = rem
    return dict(accounts=acc, entries=entries, lines=lines, unpaid_total=sum(c.get("unpaid_after", c["due_jpy"]) for c in claims))

class Session:
    """trial -> commit | discard.  A trial never changes the session; commit is idempotent-safe: duplicate (year,key) is rejected."""
    def __init__(self, accounts):
        self.accounts = deepcopy(accounts); self.committed = {}
    def trial(self, year, claims, routes=(), params=None):
        cl = deepcopy(claims); r = settle_year(self.accounts, cl, routes, params)
        r["year"] = year; r["key"] = hashlib.sha256(json.dumps([year, cl, list(routes)], sort_keys=True, default=str).encode()).hexdigest()[:16]
        return r
    def commit(self, trial):
        k = (trial["year"], trial["key"])
        if any(y == trial["year"] for (y, _) in self.committed):
            raise RuntimeError("duplicate commit for year %s" % trial["year"])
        self.committed[k] = trial; self.accounts = deepcopy(trial["accounts"]); return self.accounts
    def discard(self, trial):
        return None
