from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from NativeUnderwriting import Audit
from fin_underwriting import entries_for

audit=Audit(dict(liq_min=.15,leak=.05,k_min=.0371))
trace=[dict(id="NFC",screened=5.,approved=5.,liq_used=1.,cap_used=.1855),
       dict(id="GOV",screened=10.,approved=5.,liq_used=1.,cap_used=.1855)]
choice=dict(trace=trace,meta=dict(liquidity_before=2.,capital_before=1.,
                                 liquidity_after=0.,capital_after=.629))
market=dict(fin_actual=5.,above_frame=2.,unabsorbed=5.,unraised=7.,
            reserves_added=0.,boj_underwriting=0.,settled=5.)
try:
    audit.accept(2027,choice,market,entries_for("FIN",4.))
except ValueError:
    assert not audit.book.committed and not audit.candidate_rows
else:
    raise AssertionError("bad posting accepted")
audit.accept(2027,choice,market,entries_for("FIN",5.))
assert audit.candidate_rows[-1]["liquidity_margin"]==-1.
assert len(audit.market_rows)==1 and list(audit.book.committed)==[2027]
for year,bad in ((2027,market),(2028,dict(market,boj_underwriting=1.))):
    try:
        audit.accept(year,choice,bad,entries_for("FIN",5.))
    except ValueError:
        assert list(audit.book.committed)==[2027] and len(audit.market_rows)==1
    else:
        raise AssertionError("duplicate or automatic underwriting accepted")
print("PASS failed-settlement rollback, margin, duplicate year and automatic placement rejection")
