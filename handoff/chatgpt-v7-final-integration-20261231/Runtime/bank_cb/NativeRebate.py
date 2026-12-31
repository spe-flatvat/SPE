"""F-specific social-insurance-premium rebate benefit (F text 8.2: 50% of the allocation-eligible increase -> additional-debt repayment, 50% -> middle-class rebate).

Default OFF (SPE_F_REBATE unset).  Active only for policy F.  One-year lag: the pool of source year y-1 is fixed from CONFIRMED y-1 cash and paid in year y.
The comparison basis of the 'increase' is NOT fixed by the formal text ('to be clarified'); it is an explicit candidate parameter:
  SQ_CONS   : consumption tax of this F run vs the SQ-rule consumption tax on the identical household base (same remittance ratio), computed in-run
  TAX4_REF  : cash income+corporate+consumption+other production tax of this run vs the same series of a named reference (SQ) run (csv of Tax_Sources)
  BROAD_DIRECT (M24b candidate): the identified broadening tax itself (F medical output tax net of input credit, cash-paid base only; EDU/LAND/RENT are unidentified and add nothing),
              i.e. the increase attributable to broadening is separated from rate changes and from the cycle by construction (no comparison run needed)
  TEST_POOL : prescribed pool path (mechanism verification only; NOT a policy value)
Only the cash-benefit leg is a flow to households; the repayment leg is the retained part of the same revenue (it lowers net issuance one-for-one through the
unchanged fiscal balance) and is reported, not paid.  No external additions, no GDP correction, no offset against any other benefit.
"""
import os
from collections import namedtuple
from math import isfinite
import tax_policy as tp

Txn = namedtuple("Txn", "payer payee item amount")
BASES = ("SQ_CONS", "TAX4_REF", "TEST_POOL", "BROAD_DIRECT")


class Adapter:
    """Engine adapter (existing extra_transfers hook): GOV -> HH cash benefit, booked in the ledger and in HH disposable income."""
    def __init__(self): self.amt = {}
    def extra_transfers(self, year, ctx):
        a = self.amt.get(year, 0.0)
        return [Txn("GOV", "HH", "f_rebate_cash_benefit", a)] if a > 0.0 else []
    def rebate_total(self, year): return self.amt.get(year, 0.0)


def enabled(): return os.getenv("SPE_F_REBATE") == "ON"


class Rebate:
    def __init__(self, policy):
        if os.getenv("SPE_F_REBATE") not in (None, "", "ON"): raise ValueError("SPE_F_REBATE must be ON or unset")
        self.policy = policy
        self.basis = os.getenv("SPE_F_REBATE_BASIS", "")
        # SPE_F_REBATE_TEST_ANY_POLICY=ON (verification only, TEST_POOL only): the same prescribed GOV->HH transfer for SQ/N3 to test the COMMON income/cash/claim path
        self.any_policy = os.getenv("SPE_F_REBATE_TEST_ANY_POLICY") == "ON"
        if self.any_policy and self.basis != "TEST_POOL": raise ValueError("TEST_ANY_POLICY requires basis TEST_POOL")
        self.active = policy == "F" or self.any_policy
        if self.basis not in BASES: raise ValueError("SPE_F_REBATE_BASIS must be one of " + ",".join(BASES))
        self.start = int(os.getenv("SPE_F_REBATE_START", "2036"))
        if self.start != 2036: raise ValueError("start year is a formal parameter (2036); other values are not authorised here")
        self.gate = os.getenv("SPE_F_REBATE_CASH_GATE", "ON")
        if self.gate not in ("ON", "OFF"): raise ValueError("SPE_F_REBATE_CASH_GATE must be ON or OFF (OFF = verification only)")
        self.ledger = tp.RebateLedger()
        self.src = {}                 # source year -> (f_cash, ref_cash, overlap)
        self.rows = []
        self.test_pool = 0.0
        # M24q (default OFF, diagnostic): pay the repayment leg from the cash left after the existing rebate (rebate priority unchanged).
        self.repay_mode = os.getenv("SPE_F_REPAY", "")
        if self.repay_mode not in ("", "ON"): raise ValueError("SPE_F_REPAY must be ON or unset")
        self.repay_due = 0.0
        # M24ak (default OFF, diagnostic): formal 8.2 allocation.  CASH = pay only from free government cash; ACCRUAL = the rebate half is booked
        # as a government obligation even without cash (unpaid part becomes a claim).  The repayment half always needs cash (maturing bonds not refunded).
        self.alloc = os.getenv("SPE_F_ALLOC", "")
        self.suspend = os.getenv("SPE_F_ALLOC_SUSPEND", "")
        if self.alloc not in ("", "CASH", "ACCRUAL", "DEFER"): raise ValueError("SPE_F_ALLOC must be CASH, ACCRUAL, DEFER or unset")
        # M24am (default OFF): DEFER = CASH rules plus carry-forward of what cash did not allow (memo ledger only: no debt, no household claim).
        # The execution order is an unsettled diagnostic condition.
        self.order = os.getenv("SPE_F_ALLOC_ORDER", "")
        if self.order not in ("", "BACKLOG_FIRST"): raise ValueError("SPE_F_ALLOC_ORDER must be BACKLOG_FIRST or unset")
        if self.order and self.alloc != "DEFER": raise ValueError("SPE_F_ALLOC_ORDER needs SPE_F_ALLOC=DEFER")
        self.defer = {}        # source year -> dict(cause, planned_rebate, planned_repay, rebate, repay) ; rebate/repay = still unexecuted
        self.defer_rows = []   # one row per (year, source year) with any movement
        if self.suspend not in ("", "BACKLOG_OPEN"): raise ValueError("SPE_F_ALLOC_SUSPEND must be BACKLOG_OPEN or unset")
        if self.suspend and not self.alloc: raise ValueError("SPE_F_ALLOC_SUSPEND needs SPE_F_ALLOC")
        if self.alloc:
            if self.basis not in ("BROAD_DIRECT", "TEST_POOL"): raise ValueError("SPE_F_ALLOC needs the BROAD_DIRECT pool (TEST_POOL: mechanism check only)")
            if os.getenv("SPE_F_REPAY") or os.getenv("SPE_F_REBATE_CASH_GATE"): raise ValueError("SPE_F_ALLOC defines its own repayment and cash rules")
        self.queue = []   # suspended allocations [(source year, rebate, repay)], oldest first; neither cancelled nor paid while suspended
        self.ref = {}
        if self.basis == "TEST_POOL":
            self.test_pool = float(os.getenv("SPE_F_REBATE_TEST_POOL", "nan"))
            if not isfinite(self.test_pool) or self.test_pool < 0: raise ValueError("TEST_POOL needs a non-negative SPE_F_REBATE_TEST_POOL")
        if self.basis == "TAX4_REF":
            import pandas as pd
            d = pd.read_csv(os.environ["SPE_F_REBATE_REF_CSV"])
            d = d[d.source.isin(TAX4)]
            self.ref = d.groupby("year").cash.sum().to_dict()

    def amount(self, year, available_cash=0.0):
        """Rebate paid in `year` out of the pool fixed from year-1 confirmed cash.  Pure function of previously committed values.
        Cash gate (default ON): payment is limited to the government cash actually unallocated at the end of year-1 (CENTRAL+LOCAL pooled, positive part);
        the unpaid remainder is reported as deferred_for_cash and is neither carried nor created as a claim (carry-over is an Owner decision)."""
        self.repay_due = 0.0
        if not self.active or year < self.start: return 0.0
        if self.basis == "TEST_POOL": f, r, o = self.test_pool, 0.0, 0.0
        else:
            if year - 1 not in self.src: raise ValueError(f"no confirmed source-year values for {year-1}")
            f, r, o = self.src[year - 1]
        plan = self.ledger.plan(str(year - 1), year, f, r, o, False, {2: 1, 3: 1, 4: 1}, start_year=self.start)
        entitled = plan["rebate"]
        paid = entitled if self.gate == "OFF" else min(entitled, max(0.0, available_cash))
        self.rows.append(dict(year=year, basis=self.basis, gate=self.gate, source_year=year - 1, f_cash_source=f, ref_cash_source=r, overlap_excess=o,
                              pool=plan["pool"], rebate_entitled=entitled, available_cash=available_cash, rebate_paid=paid,
                              deferred_for_cash=entitled - paid, repayment_leg=plan["repay"], status="ACTIVE"))
        if self.repay_mode == "ON":
            # same cash is never used twice: only what the rebate leg did not take; nothing is forced or carried
            self.repay_due = min(plan["repay"], max(0.0, available_cash - paid))
            self.rows[-1].update(repayment_cash_limit=self.repay_due, repayment_paid=0.0)
        return paid

    def amount_formal(self, year, available_cash, maturing, suspended):
        """M24ak: (rebate booked, repayment scheduled) for `year`.  Source = confirmed cash of year-1, once per source year.
        While suspended the whole allocation of the year is queued.  On resumption the current year's allocation is due plus at most ONE queued
        source year (no lump-sum catch-up).  Feasible maturity redemption takes free cash first; the rebate takes the rest (CASH) or is booked in full
        (ACCRUAL).  Amounts due but not executed for lack of cash are recorded and not carried."""
        self.repay_due = 0.0
        if not self.active or year < self.start: return 0.0
        if self.basis == "TEST_POOL": f, r, o = self.test_pool, 0.0, 0.0
        else:
            if year - 1 not in self.src: raise ValueError(f"no confirmed source-year values for {year-1}")
            f, r, o = self.src[year - 1]
        plan = self.ledger.plan(str(year - 1), year, f, r, o, False, {2: 1, 3: 1, 4: 1}, start_year=self.start)
        rebate, repay = plan["rebate"], plan["repay"]
        if self.alloc == "DEFER":
            return self._amount_defer(year, plan, rebate, repay, available_cash, maturing, suspended)
        added = released = 0.0
        if suspended:
            self.queue.append((year - 1, rebate, repay))
            added, due_reb, due_rep, src_released = rebate + repay, 0.0, 0.0, 0
        else:
            due_reb, due_rep, src_released = rebate, repay, 0
            if self.queue:
                src_released, q_reb, q_rep = self.queue.pop(0)
                due_reb += q_reb; due_rep += q_rep; released = q_reb + q_rep
        avail = max(0.0, available_cash)
        self.repay_due = min(due_rep, avail, max(0.0, maturing))
        booked = due_reb if self.alloc == "ACCRUAL" else min(due_reb, avail - self.repay_due)
        self.rows.append(dict(year=year, basis=self.basis, mode=self.alloc, suspended=bool(suspended), source_year=year - 1, pool=plan["pool"],
                              planned_rebate=rebate, planned_repayment=repay, deferred_added=added, deferred_released=released,
                              released_source_year=src_released, deferred_balance=sum(a + b for _, a, b in self.queue),
                              rebate_due=due_reb, repayment_due=due_rep, free_cash=avail, maturing=maturing, rebate_booked=booked,
                              repayment_scheduled=self.repay_due, repayment_paid=0.0, rebate_cash_paid=0.0, rebate_old_arrears_paid=0.0,
                              rebate_arrears_close=0.0, status="ACTIVE"))
        return booked

    def _amount_defer(self, year, plan, rebate, repay, available_cash, maturing, suspended):
        """M24am: each source-year allocation lives in exactly one place (executed or unexecuted), so it is executed at most once.
        Order (default): current year's repayment then rebate, then unexecuted source years oldest first (repayment then rebate).
        Allocations deferred because of a crisis suspension keep the M24ak pace (at most one such source year per year)."""
        source = year - 1
        if source in self.defer: raise ValueError(f"source year {source} allocated twice")
        avail, room = max(0.0, available_cash), max(0.0, maturing)
        item = dict(cause="SUSPENDED" if suspended else "CASH", planned_rebate=rebate, planned_repay=repay, rebate=rebate, repay=repay)
        self.defer[source] = item
        done = {}
        if not suspended:
            old = [y for y in sorted(self.defer) if y != source and (self.defer[y]["rebate"] > 0 or self.defer[y]["repay"] > 0)]
            held = [y for y in old if self.defer[y]["cause"] == "SUSPENDED"]
            old = [y for y in old if y not in held[1:]]
            for y in (old + [source] if self.order == "BACKLOG_FIRST" else [source] + old):
                e = self.defer[y]
                paid_rep = min(e["repay"], avail, room)
                avail -= paid_rep; room -= paid_rep
                paid_reb = min(e["rebate"], avail)
                avail -= paid_reb
                e["repay"] -= paid_rep; e["rebate"] -= paid_reb
                done[y] = (paid_rep, paid_reb)
        rep_now = sum(v[0] for v in done.values()); reb_now = sum(v[1] for v in done.values())
        self.repay_due = rep_now
        for y, e in sorted(self.defer.items()):
            paid_rep, paid_reb = done.get(y, (0.0, 0.0))
            if y == source or paid_rep or paid_reb:
                self.defer_rows.append(dict(year=year, source_year=y, cause=e["cause"], planned_repayment=e["planned_repay"],
                                            planned_rebate=e["planned_rebate"], executed_repayment=paid_rep, executed_rebate=paid_reb,
                                            unexecuted_repayment=e["repay"], unexecuted_rebate=e["rebate"]))
        now = self.defer[source]
        cur_rep, cur_reb = done.get(source, (0.0, 0.0))
        bal_rep = sum(e["repay"] for e in self.defer.values()); bal_reb = sum(e["rebate"] for e in self.defer.values())
        self.rows.append(dict(year=year, basis=self.basis, mode=self.alloc, suspended=bool(suspended), source_year=source, pool=plan["pool"],
                              planned_rebate=rebate, planned_repayment=repay, deferred_added=now["rebate"] + now["repay"],
                              deferred_released=(rep_now - cur_rep) + (reb_now - cur_reb), deferred_balance=bal_rep + bal_reb,
                              deferred_repayment_balance=bal_rep, deferred_rebate_balance=bal_reb,
                              rebate_due=reb_now, repayment_due=rep_now, free_cash=max(0.0, available_cash), maturing=maturing,
                              rebate_booked=reb_now, repayment_scheduled=rep_now, repayment_paid=0.0, rebate_cash_paid=0.0,
                              rebate_old_arrears_paid=0.0, rebate_arrears_close=0.0, status="ACTIVE"))
        return reb_now

    def record(self, year, f_cash, ref_cash, overlap=0.0):
        self.src[year] = (max(0.0, float(f_cash)), max(0.0, float(ref_cash)), max(0.0, float(overlap)))


TAX4 = ("consumption_tax", "import_consumption_tax", "corporate_tax", "income_tax", "other_production_tax")
