"""Test vectors; expected values hand-computed (arithmetic shown in comments), not produced by fin_credit."""
import json
P = dict(lev_hh=2.0, lev_nfc=6.0, k_min=0.05, liq_min=0.1, leak=0.1, maturity=5.0, loss_given_arrears=0.5, rate_hh=0.01, rate_nfc=0.02, rate_dep=0.01)
def S(**k):
    s = dict(equity=100., reserves=50., deposits=400., loans_hh=100., loans_nfc=200., bonds=100., inc_hh=0., inc_nfc=0., arrears_hh=0., arrears_nfc=0., provision=0., div_payable=0.); s.update(k); return s
X = dict(d_loans_hh_exist=0., d_loans_nfc_exist=0., d_bonds_exist=0., d_deposits_exist=0., cash_net_fin=0., retention_fin=10., div_declared_fin=4., demand_hh=0., demand_nfc=30., hh_income=100., nfc_base=50., hh_funds=100., nfc_funds=100.)
def XX(**k): x = dict(X); x.update(k); return x
V = [
 # V1: capital cap 100/0.05-450=1550; liq cap (50-0.1*400)/0.1=100; borrower cap 6*50-200=100 -> approve 30; deposits 430; loans_nfc 230; reserves 50-3=47;
 #     net interest .02*30-.01*30=.3; pre-equity 100+10+4+.3=114.3; assets 100+230+100+47=477; headroom 114.3-23.85>4 -> div paid 4; equity 110.3
 dict(name="V1_nonbinding_approval", state=S(), input=XX(), params=P, expected=dict(approved_total=30., deposits_close=430., loans_nfc_close=230., reserves_close=47., dividends_paid=4., equity_close=110.3), binding="none"),
 # V2: reserves 12 -> free liquidity max(0,12-40)=0 -> approve 0; equity 100+10+4=114; assets 412; headroom 114-20.6; div 4; equity 110
 dict(name="V2_liquidity_binding", state=S(reserves=12.), input=XX(), params=P, expected=dict(approved_total=0., deposits_close=400., loans_nfc_close=200., reserves_close=12., dividends_paid=4., equity_close=110.), binding="liquidity"),
 # V3: equity 24 -> capital cap 24/0.05-450=30; demand 40, borrower cap 100, liq cap 100 -> approve 30; net int .3; pre-equity 24+10+4+.3=38.3; assets 477; headroom 38.3-23.85=14.45>=4; equity 34.3
 dict(name="V3_capital_binding", state=S(equity=24.), input=XX(demand_nfc=40.), params=P, expected=dict(approved_total=30., deposits_close=430., loans_nfc_close=230., reserves_close=47., dividends_paid=4., equity_close=34.3), binding="capital"),
 # V4: equity 20, no retention, no demand: pre-equity 20+0+4=24; assets 450; headroom 24-22.5=1.5 -> pay 1.5, payable 2.5, equity 22.5
 dict(name="V4_dividend_capital_constraint", state=S(equity=20.), input=XX(demand_nfc=0., retention_fin=0.), params=P, expected=dict(approved_total=0., dividends_paid=1.5, dividends_payable_close=2.5, equity_close=22.5), binding="none"),
 # V5: inc_nfc 50, borrower funds 4: due 50/5=10, paid 4 -> arrears 6, principal 4: loans_nfc 196, deposits 396; provision .5*6=3; interest .02*46-.01*46=.46; pre-equity 100+10+4+.46-3=111.46; equity 107.46
 dict(name="V5_arrears_provision_claim_kept", state=S(inc_nfc=50.), input=XX(demand_nfc=0., nfc_funds=4.), params=P, expected=dict(approved_total=0., loans_nfc_close=196., deposits_close=396., arrears_close=6., provision=3., equity_close=107.46), binding="none")]
json.dump(V, open("Data/FIN_Credit_Test_Vectors.json", "w"), ensure_ascii=False, indent=1)
