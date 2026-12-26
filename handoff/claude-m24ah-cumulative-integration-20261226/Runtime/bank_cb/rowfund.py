"""ROW funding / domestic foreign-asset acquisition: independent request and bid formation, matching, issuance, in-kind exchange,
debt service waterfall, currency swap. Default OFF (never called by native). Pure functions; None = unidentified."""
import extacct as X
TOL = 1e-9

def form_request(info_open, need, limit, offer_rate, currency="JPY", maturity=5):
    """Issuer side. Uses opening information only: info_open is a dict of values known at year start; need = funding need known at opening.
    qty = min(need, limit) floored at 0; None if need/limit unidentified."""
    if need is None or limit is None or offer_rate is None: return None
    return {"qty": max(0.0, min(need, limit)), "rate": offer_rate, "currency": currency, "maturity": maturity}

def form_bid(funds, exposure_cap, required_yield, currency="JPY", maturity=5):
    """Buyer side, formed independently of the issuer. funds = deposits available at opening; exposure_cap = max amount for this asset."""
    if funds is None or exposure_cap is None or required_yield is None: return None
    return {"qty": max(0.0, min(funds, exposure_cap)), "req_yield": required_yield, "currency": currency, "maturity": maturity}

def match(request, bid):
    """Only agreed quantity/price/currency/maturity executes. Price is par; the contract rate is the issuer's offered rate (explicit rule, not a coefficient).
    Returns (executed_qty, reason)."""
    if request is None or bid is None: return 0.0, "UNIDENTIFIED"
    if request["currency"] != bid["currency"]: return 0.0, "CURRENCY_MISMATCH"
    if request["maturity"] != bid["maturity"]: return 0.0, "MATURITY_MISMATCH"
    if request["rate"] + TOL < bid["req_yield"]: return 0.0, "PRICE_NOT_AGREED"
    q = min(request["qty"], bid["qty"])
    return (q, "EXECUTED") if q > 0 else (0.0, "NO_QUANTITY")

def issue_bond(books, txn_id, issuer, holder, face, cur="JPY"):
    """New issuance for cash: holder deposit -> issuer deposit; holder gets bond asset, issuer bond liability. Rejects unfunded purchase."""
    books.post(txn_id, [(holder, "A", "deposit_" + cur, -face), (holder, "A", "bond_" + cur, face), (issuer, "A", "deposit_" + cur, face), (issuer, "L", "bond_" + cur, face)])

def exchange_in_kind(books, txn_id, holder, issuer, claim_item, face, cur="JPY"):
    """Existing receivable exchanged for a bond: no cash moves; holder's cash does not change."""
    books.post(txn_id, [(holder, "A", claim_item, -face), (holder, "A", "bond_" + cur, face), (issuer, "L", claim_item, -face), (issuer, "L", "bond_" + cur, face)])

def settle_claim(books, txn_id, payer, payee, claim_item, amount, cur="JPY"):
    """Cash settlement of an existing receivable from the payer's deposit."""
    books.post(txn_id, [(payer, "A", "deposit_" + cur, -amount), (payee, "A", "deposit_" + cur, amount), (payee, "A", claim_item, -amount), (payer, "L", claim_item, -amount)])

def service_waterfall(pool, coupon_due, redemption_due):
    """Contract-first order (explicit, flagged): coupon, then redemption, remainder to others. Unpaid parts are kept as overdue, never erased."""
    if None in (pool, coupon_due, redemption_due) or min(pool, coupon_due, redemption_due) < 0: return None
    c = min(pool, coupon_due); r = min(pool - c, redemption_due)
    return {"coupon_paid": c, "redemption_paid": r, "remainder": pool - c - r, "coupon_overdue": coupon_due - c, "redemption_overdue": redemption_due - r}

def coupon_due(face_outstanding, rate):
    if face_outstanding is None or rate is None or face_outstanding < 0 or rate < 0: return None
    return face_outstanding * rate

def fx_swap(bal, a, b, cur_a, amt_a, cur_b, amt_b):
    """a gives amt_a of cur_a and receives amt_b of cur_b from b. Both legs required; each party must hold the currency; per-currency totals conserved.
    bal: dict[(sector, currency)] -> deposit. Returns new dict; input untouched."""
    if cur_a == cur_b or amt_a <= 0 or amt_b <= 0: raise ValueError("invalid swap")
    n = dict(bal)
    for key, d in (((a, cur_a), -amt_a), ((b, cur_a), amt_a), ((b, cur_b), -amt_b), ((a, cur_b), amt_b)):
        n[key] = n.get(key, 0.0) + d
        if n[key] < -TOL: raise ValueError("insufficient currency balance " + str(key))
    return n

def currency_totals(bal):
    t = {}
    for (s, c), v in bal.items(): t[c] = t.get(c, 0.0) + v
    return t

def revalue_bond(books, txn_id, holder, delta, cur="JPY"):
    """Valuation of a held bond: separate from cash and from principal."""
    books.revalue(txn_id, holder, "bond_" + cur, delta)

def redeem_bond(books, txn_id, issuer, holder, face, cur="JPY"):
    """Principal redemption paid from the issuer's deposit; issuer cannot redeem more than it holds in cash."""
    books.post(txn_id, [(issuer, "A", "deposit_" + cur, -face), (issuer, "L", "bond_" + cur, -face), (holder, "A", "bond_" + cur, -face), (holder, "A", "deposit_" + cur, face)])
