"""Independent native adapter test using a synthetic completed settlement."""
from types import SimpleNamespace
import os

from Enterprise import SCHEMA
from NativeCredit import evaluate
from fin_credit import Session, initial_state


def payload(close_cash, new_draw):
    state = initial_state(200.,200.,500.,0.,100.,0.)
    state.update(inc_nfc=100.,cohorts_nfc={"cohorts":[dict(year=2026,principal=100.,paid=0.,due_cum=0.)]})
    session=Session(dict(k_min=.05,liq_min=.15),state)
    profits=[]
    for sector in ("FIN","NFC"):
        d=dict.fromkeys(SCHEMA.split(),0.)
        d.update(year=2027,sector=sector,entrepreneurial_profit=100.)
        profits.append(tuple(d[k] for k in SCHEMA.split()))
    ledger=SimpleNamespace(
        A={"FIN":{"BOND":0.},"HH":{"DEP":0.},"NFC":{"DEP":close_cash}},
        L={"FIN":{"DEP":500.+new_draw,"LOAN":0.},"HH":{"LOAN":0.},"NFC":{"LOAN":100.+new_draw}},
        sector_acct={(2027,k):{"fin:loan_draw":new_draw if k=="NFC" else 0.} for k in ("HH","NFC")})
    row=dict(HH_disposable=100.,credit_funds_hh=0.,credit_funds_nfc=0.,
             credit_request_hh=0.,credit_request_nfc=0.,
             credit_draw_hh=0.,credit_draw_nfc=0.,credit_paid_hh=0.,credit_paid_nfc=0.)
    trial=SimpleNamespace(led=ledger,rows=[row],cash_result=dict(enterprise_profit=profits,
                                   accounting_journal=[(2027,"FIN",0.,0.,0.,0.)]))
    return session,trial


os.environ["SPE_REPAYMENT"]="R2"
for closing,draw,expected in [(15.,0.,15.),(15.,15.,0.),(40.,15.,20.)]:
    session,trial=payload(closing,draw)
    result,target=evaluate(session,trial,2027)
    assert result["scheduled_nfc"]==20.
    assert result["principal_nfc"]==expected==target[3]
    assert result["deposits_destroyed"]==expected
    assert result["arrears_nfc_close"]==20.-expected
    assert result["normal_nfc_close"]==80.
    session.discard()
    assert session.s["inc_nfc"]==100.
print("PASS settled cash reaches service; same-year gross draw excluded; equal contractual principal; normal/overdue; principal/deposit symmetry; discard")
