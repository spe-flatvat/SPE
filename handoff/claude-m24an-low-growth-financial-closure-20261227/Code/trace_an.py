"""M24an cause trace for the two M24am failures (negative year-end deposit, negative funding before clearing).
usage: python -I -B trace_an.py <runs dir> <delivery dir>      reads every finished GM base run (switches OFF) with raw CSVs
(may be called several times; a run already in the ledger is replaced)
Writes Ledger/Cause_Trace_Summary.csv (first failing year per run and subject) and Ledger/Cause_Trace_Lines.csv (its transactions)."""
import sys
from pathlib import Path
import pandas as pd

RUNS, OUT = Path(sys.argv[1]), Path(sys.argv[2])
S, L_ = [], []
for d in sorted(RUNS.glob("X_GM_*")):
    t = d.name[2:]
    cond = t.split("_")[2]
    if cond[-2:] in ("V1", "V2") or not (d / "Kernel_ON_Annual.csv").exists():
        continue
    C = pd.read_csv(d / "Cash_Annual.csv").set_index("year")
    J = pd.read_csv(d / "accounting_journal.csv").set_index(["year", "sector"])
    K = pd.read_csv(d / "Credit_Annual.csv").set_index("year")
    L = pd.read_csv(d / "ledger.csv"); R = pd.read_csv(d / "repayments.csv")
    nf = pd.read_csv(d / "negative_funding.csv")
    subjects = []
    neg = C.index[C.dep_FIN < -1e-6]
    if len(neg):
        subjects.append(("FIN", "negative year-end deposit", int(neg[0])))
    for s in nf.sector.unique():
        subjects.append((s, "negative funding before clearing", int(nf[nf.sector == s].year.min())))
    for s, kind, y in subjects:
        j = J.loc[(y, s)]
        row = dict(run=t, subject=s, failure=kind, first_year=y, opening_deposit=C.loc[y - 1, "dep_" + s],
                   current_receipts_due=L[(L.year == y) & (L.payee == s)].accrued.sum(),
                   current_receipts_paid=L[(L.year == y) & (L.payee == s)].paid.sum(),
                   current_payments_due=L[(L.year == y) & (L.payer == s)].accrued.sum(),
                   current_payments_paid=L[(L.year == y) & (L.payer == s)].paid.sum(),
                   old_claims_received=R[(R.year == y) & (R.payee == s)].paid.sum(),
                   old_claims_paid=R[(R.year == y) & (R.payer == s)].paid.sum(),
                   financing_flows=j.financing_net, closing_deposit=C.loc[y, "dep_" + s])
        if s == "NFC":
            k = K.loc[y]
            row.update(funding_before_clearing=nf[(nf.sector == s) & (nf.year == y)].funding.iloc[0],
                       credit_demand=k.demand_nfc, credit_approved=k.approved_nfc, credit_executed=k.executed_nfc,
                       principal_scheduled=k.scheduled_nfc, principal_overdue_open=k.opening_due_nfc, principal_paid=k.principal_nfc,
                       repayment_funds_accrual_ledger=k.repayment_funds_nfc, borrower_limit=k.cap_borrower_nfc, binding=k.binding)
        S.append(row)
        for _, r in L[(L.year == y) & ((L.payer == s) | (L.payee == s))].iterrows():
            L_.append(dict(run=t, subject=s, year=y, stage="current_claim", payer=r.payer, payee=r.payee, item=r["item"], due=r.accrued, paid=r.paid))
        for _, r in R[(R.year == y) & ((R.payer == s) | (R.payee == s))].iterrows():
            L_.append(dict(run=t, subject=s, year=y, stage="old_claim_recovery", payer=r.payer, payee=r.payee, item=r["item"], due=None, paid=r.paid))
def merge(name, new):
    """Add to the ledger written by an earlier call (a batch interrupted by a restart keeps only part of the raw runs)."""
    p = OUT / "Ledger" / name
    new = pd.DataFrame(new)
    if p.exists() and len(new):
        old = pd.read_csv(p)
        new = pd.concat([old[~old.run.isin(new.run)], new], ignore_index=True)
    elif p.exists():
        return
    new.sort_values("run", kind="stable").to_csv(p, index=False, float_format="%.10g")


merge("Cause_Trace_Summary.csv", S)
merge("Cause_Trace_Lines.csv", L_)
print(pd.DataFrame(S).to_string())
