"""Common external financial account: double-entry sector balance sheets, stock-flow roll, BOP sign convention,
holder-type split and purchase funding. Default OFF; no input mutated; None = unidentified."""
TOL = 1e-9

def stock_flow_roll(opening, transactions, valuation, other):
    """close = open + transactions + valuation + other. Valuation and other are never cash."""
    if None in (opening, transactions, valuation, other): return None
    return opening + transactions + valuation + other

def financial_account_net(asset_transactions, liability_transactions):
    """Resident view: net acquisition of financial assets = asset transactions - liability transactions (positive = net lending)."""
    if asset_transactions is None or liability_transactions is None: return None
    return asset_transactions - liability_transactions

def bop_discrepancy(current_account, capital_account, financial_account):
    """Net errors and omissions as displayed residual = financial_account - (current + capital). Never used to fill funds."""
    if None in (current_account, capital_account, financial_account): return None
    return financial_account - (current_account + capital_account)

class Books:
    """Sector balance sheets with double entry. Each transaction must leave every sector's net worth unchanged and total assets = total liabilities
    across sectors (financial transactions). Valuation changes are posted separately and may change net worth, never cash."""
    def __init__(self): self.A = {}; self.L = {}; self.ids = set(); self.val = {}
    def open(self, sector, side, item, amount):
        if amount < 0: raise ValueError("negative opening")
        (self.A if side == "A" else self.L)[(sector, item)] = (self.A if side == "A" else self.L).get((sector, item), 0.0) + amount
    def bal(self, sector, side, item): return (self.A if side == "A" else self.L).get((sector, item), 0.0)
    def post(self, txn_id, legs):
        """legs: (sector, 'A'|'L', item, delta). Rejects duplicate ids, unbalanced sectors, and negative resulting balances."""
        if txn_id in self.ids: raise ValueError("duplicate transaction id")
        net = {}
        for s, side, item, d in legs: net[s] = net.get(s, 0.0) + (d if side == "A" else -d)
        if any(abs(v) > TOL for v in net.values()): raise ValueError("sector net worth would change")
        totA = sum(d for s, side, i, d in legs if side == "A"); totL = sum(d for s, side, i, d in legs if side == "L")
        if abs(totA - totL) > TOL: raise ValueError("assets and liabilities do not match")
        for s, side, item, d in legs:
            if self.bal(s, side, item) + d < -TOL: raise ValueError("negative balance " + str((s, side, item)))
        for s, side, item, d in legs:
            dct = self.A if side == "A" else self.L; dct[(s, item)] = dct.get((s, item), 0.0) + d
        self.ids.add(txn_id)
    def revalue(self, txn_id, sector, item, delta):
        """Valuation of an asset item: changes balance and net worth, recorded separately, not a transaction."""
        if txn_id in self.ids: raise ValueError("duplicate transaction id")
        if self.bal(sector, "A", item) + delta < -TOL: raise ValueError("negative balance")
        self.A[(sector, item)] = self.bal(sector, "A", item) + delta; self.ids.add(txn_id); self.val[sector] = self.val.get(sector, 0.0) + delta
    def networth(self, sector):
        return sum(v for (s, i), v in self.A.items() if s == sector) - sum(v for (s, i), v in self.L.items() if s == sector)

def purchase_existing_funds(books, txn_id, buyer, seller, claim_item, amount):
    """Buyer pays with an existing deposit; claim moves from seller to buyer at par. No deposit is created."""
    books.post(txn_id, [(buyer, "A", "deposit", -amount), (buyer, "A", claim_item, amount), (seller, "A", "deposit", amount), (seller, "A", claim_item, -amount)])
    # deposits are liabilities of banks: moving between holders leaves bank liabilities unchanged (not modelled per holder here)

def purchase_bank_credit(books, txn_id, bank, seller, claim_item, amount, free_liquidity, liq_cost):
    """Bank buys the claim by crediting the seller's deposit: bank asset (claim) and bank liability (deposit) both rise; limited by liquidity capacity."""
    if liq_cost is None or liq_cost <= 0 or free_liquidity is None: raise ValueError("invalid capacity input")
    if amount > max(0.0, free_liquidity) / liq_cost + TOL: raise ValueError("exceeds bank liquidity capacity")
    books.post(txn_id, [(bank, "A", claim_item, amount), (bank, "L", "deposit_" + seller, amount), (seller, "A", "deposit", amount), (seller, "A", claim_item, -amount)])
    return liq_cost * amount

def split_by_shares(amount, shares):
    """Split an amount over holder types by shares that sum to 1; shares must be non-negative; result sums exactly to amount."""
    if amount < 0 or any(s < 0 for s in shares.values()) or abs(sum(shares.values()) - 1.0) > 1e-9: raise ValueError("invalid shares")
    keys = sorted(shares); out = {k: amount * shares[k] for k in keys}; out[keys[-1]] += amount - sum(out.values()); return out

def sector_share(values):
    """Shares of holder types from observed stocks; None if total non-positive."""
    t = sum(values.values())
    if t <= 0: return None
    return {k: v / t for k, v in values.items()}
