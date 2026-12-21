from copy import deepcopy
from pathlib import Path
import sys

stage = Path(sys.argv[1]).resolve()
sys.path.insert(0,str(stage))
import NativeGovernmentCapital as native

trace = dict(public_imputed_held=.23375826541106864,foreign_or_unmapped_supplies_held=4.7455691784300456,
             public_domestic_supplies=19.864709097569953)
claims = [(*native.GOV_OUT,63.555835963941334),(*native.DEM,188.59696317984117),
          ("GOV","NFC","gov_supplies_via_producer_aggregate",trace["public_domestic_supplies"])]
pristine=deepcopy(claims)
for mode in ("C12","C123"):
    native.MODE=mode
    rows, tx, audit=native.prepare(claims,trace)
    assert claims == pristine and not tx.committed
    assert len(rows)==len({r[:3] for r in rows})
    expected=25.05789863055417 if mode=="C123" else 0.
    assert abs(audit["capital_proxy"]-expected)<1e-12
    assert abs(audit["demand_after_capital"]-(188.59696317984117-(20.226015379020705 if expected else 0.)))<1e-12
    tx.discard()
    assert not tx.committed and not tx.keys
    try:
        native.prepare(rows,trace)
    except ValueError:
        pass
    else:
        raise AssertionError("duplicate formation accepted")
    rows, tx, audit=native.prepare(claims,trace)
    mock=dict(noncash=[(2026,*native.IMPUTED,audit["imputed_noncash"])],ledger=[],repayments=[])
    native.accept(tx,audit,dict(dep=dict(GOV=1.)),dict(dep=dict(GOV=1.)),mock,dict(GOV=0.))
    assert list(tx.committed)==[2026]
    try:
        tx.trial(2026)
    except ValueError:
        pass
    else:
        raise AssertionError("duplicate year accepted")
print("PASS C12/C123 formation, rollback, native noncash receipt, duplicate key and year")
