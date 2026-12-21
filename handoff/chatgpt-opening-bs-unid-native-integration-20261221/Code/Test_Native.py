"""Exercise the native adapter on a released model snapshot, including rejection."""
import csv
from pathlib import Path
from types import SimpleNamespace
import sys

from NativeOpeningAudit import NativeOpeningAudit, snapshot

with Path(sys.argv[1]).open(newline="") as f:
    rows=[r for r in csv.DictReader(f) if r["stage"]=="2026_CLOSE_SETTLED" and r["series"]=="SQ_BS"]
assert len(rows)==45
assets, liabilities = {}, {}
for r in rows:
    assets.setdefault(r["sector"],{})[r["instrument"]]=float(r["model_asset"])
    liabilities.setdefault(r["sector"],{})[r["instrument"]]=float(r["model_liability"])
ledger=SimpleNamespace(A=assets,L=liabilities)
before=snapshot(ledger)
audit=NativeOpeningAudit()
audit.initialise(ledger)
assert audit.session.state==before==snapshot(ledger)
assert audit.session.done and len(audit.snapshots)==90
assert any(row["key"]=="OTHER" and row["value"] is None for row in audit.checks)
try:
    audit.initialise(ledger)
except ValueError as exc:
    assert "already initialised" in str(exc)
else:
    raise AssertionError("initialization should be once only")
ledger.L["FIN"]["DEP"]+=1.
rejected=NativeOpeningAudit()
try:
    rejected.initialise(ledger)
except ValueError:
    assert rejected.session is None
else:
    raise AssertionError("counterparty stock mismatch was accepted")
print("PASS adapter state preservation, one-time initialization, OTHER unknown, and unmatched counterparty rejection")
