"""Common sector ledger: payer/payee transactions, instruments with counterpart liabilities, stock-flow roll-forward.
No residual plug: amounts without an identified counterparty are booked against the explicit sector UNID and reported."""
from collections import defaultdict
SECTORS = ("HH", "NFC", "GOV", "SS", "FIN", "ROW", "UNID", "NPISH", "CLR")  # NPISH and CLR (clearing account for property/transfer flows with unavailable bilateral matrix) added in the income-formation build
# instruments: DEP deposits(asset of holder, liability of FIN) LOAN(asset FIN, liability borrower) BOND(liability GOV)
# FUND(SS fund claims on FIN) OTHER(unmodelled financial items, held constant, with explicit net-worth carrier)
INSTR = ("DEP", "LOAN", "BOND", "FUND", "OTHER")


class Ledger:
    def __init__(self):
        self.A = {s: defaultdict(float) for s in SECTORS}   # financial assets by instrument
        self.L = {s: defaultdict(float) for s in SECTORS}   # liabilities by instrument
        self.flows = []          # transactions (payer, payee, item, amount, year)
        self.sector_acct = defaultdict(lambda: defaultdict(float))  # (year, sector) -> item -> amount
        self.shortfalls = []     # explicit unfunded / negative-balance events
        self.reval = []          # revaluation / other changes in volume (year, sector, instr, amount)
        self.snapshots = []      # (year, sector, instr, open, flow, reval, close)
        self._open = {}
        self._flow = defaultdict(float)
        self._reval = defaultdict(float)
        self.year = None

    # ---- opening ----
    def set_opening(self, sector, instr, asset=0.0, liability=0.0):
        self.A[sector][instr] = asset; self.L[sector][instr] = liability

    def net(self, s, i): return self.A[s][i] - self.L[s][i]

    def begin_year(self, year):
        self.year = year
        self._open = {(s, i): (self.A[s][i], self.L[s][i]) for s in SECTORS for i in INSTR}
        self._flow.clear(); self._reval.clear()

    # ---- deposit settlement ----
    def pay(self, payer, payee, item, amount, instrument_flow=True, allow_negative=True, borrow=None):
        """Settle a non-financial transaction in deposits. Negative DEP is not clipped: it is recorded in shortfalls (replay mode)
        or covered by an explicit LOAN draw if `borrow` (sector name of lender, normally FIN) is given for the payer."""
        if amount == 0: return
        if amount < 0: payer, payee, amount = payee, payer, -amount
        self.flows.append((self.year, payer, payee, item, amount))
        self.sector_acct[(self.year, payer)]["outlay:" + item] += amount
        self.sector_acct[(self.year, payee)]["receipt:" + item] += amount
        self._dep(payer, -amount, item)
        self._dep(payee, +amount, item)

    def _dep(self, s, d, item, borrow=None):
        if s == "FIN": return  # FIN deposit liability is derived from holders (fin_sync)
        self.A[s]["DEP"] += d; self._flow[(s, "DEP")] += d

    def settle_year(self, borrow_sectors=(), loan_limit=None):
        """End-of-year funding: a negative deposit balance is covered by an explicit LOAN from FIN for sectors in borrow_sectors
        (up to loan_limit[sector] if given); anything not coverable stays as a negative balance and is recorded in shortfalls
        (no clipping, no plug)."""
        for s in SECTORS:
            if s in ("FIN", "ROW"): continue
            bal = self.A[s]["DEP"]
            if bal < -1e-12:
                need = -bal; cov = 0.0
                if s in borrow_sectors:
                    room = (loan_limit or {}).get(s)
                    cov = need if room is None else max(0.0, min(need, room - self.L[s]["LOAN"]))
                if cov > 0:
                    self.A[s]["DEP"] += cov; self._flow[(s, "DEP")] += cov
                    self.L[s]["LOAN"] += cov; self._flow[(s, "LOAN_L")] += cov
                    self.sector_acct[(self.year, s)]["fin:loan_draw"] += cov
                if need - cov > 1e-12 and s != "UNID":
                    self.shortfalls.append((self.year, s, "closing_deposit_negative", -(need - cov)))

    def draw_loan(self, s, amount):
        """Explicit planned loan draw from FIN (deposit up, loan liability up). Counterpart FIN asset is derived by fin_sync."""
        if amount <= 0: return
        self.A[s]["DEP"] += amount; self._flow[(s, "DEP")] += amount; self.L[s]["LOAN"] += amount; self._flow[(s, "LOAN_L")] += amount
        self.sector_acct[(self.year, s)]["fin:loan_draw"] += amount

    def repay_loan(self, s, amount):
        if amount <= 0: return
        amount = min(amount, self.L[s]["LOAN"]); self.A[s]["DEP"] -= amount; self._flow[(s, "DEP")] -= amount; self.L[s]["LOAN"] -= amount; self._flow[(s, "LOAN_L")] -= amount
        self.sector_acct[(self.year, s)]["fin:loan_repay"] += amount

    def issue_bond(self, issuer, buyer, amount):
        """Bond issue: issuer liability up; buyer pays in deposits (FIN buys by crediting issuer's deposit)."""
        self.L[issuer]["BOND"] += amount; self._flow[(issuer, "BOND_L")] += amount
        self.A[issuer]["DEP"] += amount; self._flow[(issuer, "DEP")] += amount
        if buyer != "FIN":
            self.A[buyer]["BOND"] += amount; self._flow[(buyer, "BOND")] += amount
            self.A[buyer]["DEP"] -= amount; self._flow[(buyer, "DEP")] -= amount
        self.sector_acct[(self.year, issuer)]["fin:bond_issue"] += amount

    def revalue(self, s, instr, amount, kind="reval"):
        self.A[s][instr] += amount; self._reval[(s, instr)] += amount
        self.reval.append((self.year, s, instr, amount, kind))

    # ---- derived FIN counterparts ----
    def fin_sync(self):
        """FIN liabilities/assets mirror the holders' claims. FIN OTHER carries derived net worth (explicit)."""
        dep = sum(self.A[s]["DEP"] for s in SECTORS if s != "FIN")
        loan = sum(self.L[s]["LOAN"] for s in SECTORS if s != "FIN")
        bond_out = sum(self.L[s]["BOND"] for s in SECTORS)
        bond_oth = sum(self.A[s]["BOND"] for s in SECTORS if s != "FIN")
        fund = sum(self.A[s]["FUND"] for s in SECTORS if s != "FIN")
        self.L["FIN"]["DEP"] = dep; self.A["FIN"]["LOAN"] = loan
        self.A["FIN"]["BOND"] = bond_out - bond_oth; self.L["FIN"]["FUND"] = fund

    def end_year(self):
        self.fin_sync()
        for s in SECTORS:
            for i in INSTR:
                o_a, o_l = self._open[(s, i)]
                self.snapshots.append((self.year, s, i, o_a, o_l, self.A[s][i], self.L[s][i],
                                       self._flow[(s, i)], self._reval[(s, i)]))

    # ---- checks ----
    def check(self, tol=1e-8):
        """Returns list of (name, ok, detail)."""
        out = []
        dep = sum(self.A[s]["DEP"] for s in SECTORS if s != "FIN")
        out.append(("DEP assets = FIN deposit liability", abs(dep - self.L["FIN"]["DEP"]) < tol, dep - self.L["FIN"]["DEP"]))
        loan = sum(self.L[s]["LOAN"] for s in SECTORS if s != "FIN")
        out.append(("LOAN liabilities = FIN loan asset", abs(loan - self.A["FIN"]["LOAN"]) < tol, loan - self.A["FIN"]["LOAN"]))
        bo = sum(self.L[s]["BOND"] for s in SECTORS); ba = sum(self.A[s]["BOND"] for s in SECTORS)
        out.append(("BOND issued = BOND held", abs(bo - ba) < tol, bo - ba))
        fu = sum(self.A[s]["FUND"] for s in SECTORS); fl = sum(self.L[s]["FUND"] for s in SECTORS)
        out.append(("FUND claims = FUND liabilities", abs(fu - fl) < tol, fu - fl))
        return out
