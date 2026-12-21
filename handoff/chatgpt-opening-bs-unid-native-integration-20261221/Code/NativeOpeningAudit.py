"""Once-only opening BS validation and accepted-year UNID cash lineage."""
import math
import os

from opening_bs import OpeningBS, counterpart_gap, sector_net

ENABLED = os.getenv("SPE_OPENING_AUDIT","") == "ON"
INSTRUMENTS = ("DEP","LOAN","BOND","FUND","OTHER")
TOL = 1e-8


def snapshot(ledger):
    return {(s,i):(ledger.A[s].get(i,0.),ledger.L[s].get(i,0.))
            for s in ledger.A for i in INSTRUMENTS}


def check_amount(a,b,label):
    if not math.isclose(a,b,rel_tol=0.,abs_tol=TOL):
        raise ValueError((label,a,b))


class NativeOpeningAudit:
    def __init__(self):
        self.session = None
        self.snapshots = []
        self.checks = []
        self.unid = []
        self.events = []

    def capture(self, phase, balances):
        for (sector,instrument),(asset,liability) in balances.items():
            self.snapshots.append(dict(stage=phase,sector=sector,instrument=instrument,
                model_asset=asset,model_liability=liability,
                attributed_liability=liability if instrument!="OTHER" else None,
                observation_added=0.))
        # OTHER is a modeled asset carrier; its economic counter-liability is unidentified.
        covered = {k:(v if k[1]!="OTHER" or v[0]==0. else (v[0],None)) for k,v in balances.items()}
        net = sector_net(covered)
        for instrument in INSTRUMENTS:
            gap = counterpart_gap(covered,instrument)
            if instrument!="OTHER":
                check_amount(gap,0.,(phase,instrument))
            self.checks.append(dict(stage=phase,type="INSTRUMENT",key=instrument,value=gap,
                                    status="UNIDENTIFIED" if gap is None else "MATCH"))
        for sector, amount in net.items():
            self.checks.append(dict(stage=phase,type="ATTRIBUTED_NET_FINANCIAL_POSITION",key=sector,
                                    value=amount,status="UNIDENTIFIED" if amount is None else "BOOK_VALUE"))

    def initialise(self, ledger):
        if self.session is not None:
            raise ValueError("opening already initialised")
        opening = snapshot(ledger)
        self.capture("2026_CLOSE_SETTLED",opening)
        session = OpeningBS(opening,enabled=True)
        accepted = session.trial().commit()
        if accepted != opening:
            raise ValueError("No signed scope and period matched reclassification evidence")
        self.session = session
        self.capture("2027_OPENING_COMMITTED",accepted)

    def accept(self, year, ledger, settlement):
        before=ledger._open[("UNID","DEP")][0]
        after=ledger.A["UNID"]["DEP"]
        journal=next(row for row in settlement["accounting_journal"] if row[1]=="UNID")
        _,_,accrued,transformed,net,old,fin,noncash,memo=journal
        signed=lambda payer,payee: (payee=="UNID")-(payer=="UNID")
        calc=math.fsum(signed(p,q)*paid for _,p,q,_,_,paid in settlement["ledger"])
        check_amount(calc,net,("UNID cash detail",year))
        check_amount(after-before,net+old+fin,("UNID cash roll",year))
        self.unid.append(dict(year=year,deposit_open=before,deposit_close=after,cash_net=net,
            cash_old=old,financing_net=fin,accrual_original_net=accrued,accrual_cash_basis_net=transformed,
            noncash_removed_net=noncash,closure_memo_net=memo,residual=after-before-net-old-fin))
        if year==2027:
            for key, value in self.session.state.items():
                for actual, expected in zip(ledger._open[key],value,strict=True):
                    check_amount(actual,expected,("2027 opening consumed",key))
        if year==2026:
            for source, values in [("NATIVE_ACCRUAL",ledger.flows),("FCE_CASH",settlement["ledger"]),
                                   ("FCE_NONCASH",settlement["noncash"]),("FCE_OLD_CASH",settlement["repayments"])]:
                for rowid, row in enumerate(values,1):
                    _, payer, payee, item, amount,*rest = row
                    if "UNID" in (payer,payee) or item in ("gov_social_assistance_cash_identified","gov_current_transfer_abroad_identified"):
                        self.events.append(dict(year=year,stage=source,transaction_id=f"{source}:{year}:{rowid}",
                            payer=payer,payee=payee,item=item,amount=amount,
                            cash=rest[-1] if source in ("FCE_CASH","FCE_OLD_CASH") else None))
