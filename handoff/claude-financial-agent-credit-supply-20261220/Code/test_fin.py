"""usage: test_fin.py <Data> <Results> <prior_ON_results> ; tolerances declared before running: TOL=1e-9 (conservation), TOL_STAT=1e-6 (ledger relations)"""
import sys, pandas as pd, numpy as np
sys.path.insert(0, __file__.rsplit("/", 1)[0])
import fin_credit as fc
D, O, P = sys.argv[1:4]; TOL = 1e-9; TS = 1e-6; rows = []
def rec(i, n, ok, e, a, t, note=""): rows.append(dict(id=i, name=n, status="PASS" if ok else "FAIL", expected=e, actual=a, tolerance=t, note=note))
Pm = dict(lev_hh=2., lev_nfc=6., k_min=.05, liq_min=.1, leak=.1, maturity=5., loss_given_arrears=.5, rate_hh=.01, rate_nfc=.02, rate_dep=.01)
def S(**k):
    s = dict(equity=100., reserves=50., deposits=400., loans_hh=100., loans_nfc=200., bonds=100., inc_hh=0., inc_nfc=0., arrears_hh=0., arrears_nfc=0., provision=0., div_payable=0.); s.update(k); return s
def X(**k):
    x = dict(d_loans_hh_exist=0., d_loans_nfc_exist=0., d_bonds_exist=0., d_deposits_exist=0., cash_net_fin=0., retention_fin=10., div_declared_fin=4., demand_hh=0., demand_nfc=30., hh_income=100., nfc_base=50., hh_funds=100., nfc_funds=100.); x.update(k); return x
# A1 loan execution creates matching deposit
o, s = fc.step(X(), Pm, S()); rec("A1", "execution: loan and deposit created equally", abs((s["loans_nfc"] - 200) - (s["deposits"] - 400)) < TOL and o["approved_total"] == 30., 30., s["deposits"] - 400, TOL)
rec("A1b", "execution: incremental loan tracked, interest on new stock only", abs(s["inc_nfc"] - 30) < TOL and abs(o["net_interest_new"] - .3) < TOL and o["fisim_margin_not_added"] == 0, .3, o["net_interest_new"], TOL)
# A2 repayment destroys deposit and loan equally
o2, s2 = fc.step(X(demand_nfc=0.), Pm, S(inc_nfc=50., loans_nfc=200.)); rec("A2", "repayment: principal destroys loan and deposit equally", abs(o2["principal_repaid"] - 10.) < TOL and abs((200 - s2["loans_nfc"]) - (400 - s2["deposits"])) < TOL, 10., o2["principal_repaid"], TOL)
# A3 liquidity shortage
o3, s3 = fc.step(X(), Pm, S(reserves=5.)); rec("A3", "liquidity shortage: no approval, no central-bank top-up", o3["approved_total"] == 0 and o3["binding"] == "liquidity" and s3["reserves"] == 5. and o3["rejected"] == 30., "liquidity", o3["binding"], TOL)
# A4 capital shortage
o4, _ = fc.step(X(demand_nfc=40.), Pm, S(equity=24.)); rec("A4", "capital shortage: pro-rata scale to capital capacity", abs(o4["approved_total"] - 30.) < TOL and o4["binding"] == "capital", 30., o4["approved_total"], TOL)
# A5 borrower capacity
o5, _ = fc.step(X(demand_nfc=500., nfc_base=50.), dict(Pm, k_min=0., liq_min=0.), S()); rec("A5", "borrower capacity limit applies (6x base - existing loans = 100)", abs(o5["approved_nfc"] - 100.) < TOL and o5["binding"] == "borrower", 100., o5["approved_nfc"], TOL)
o5b, _ = fc.step(X(demand_nfc=10., nfc_base=-5.), dict(Pm, k_min=0., liq_min=0.), S()); rec("A5b", "negative borrower earnings base gives zero capacity (not clipped upward)", o5b["approved_nfc"] == 0, 0, o5b["approved_nfc"], TOL)
# A6 arrears, loss, claim kept
o6, s6 = fc.step(X(demand_nfc=0., nfc_funds=0.), Pm, S(inc_nfc=50.)); rec("A6a", "default: arrears carried and claim kept (loans not reduced)", abs(o6["arrears_close"] - 10.) < TOL and abs(s6["loans_nfc"] - 200.) < TOL, 10., o6["arrears_close"], TOL)
rec("A6b", "default: provision reduces equity (loss recognised, no deletion)", abs(o6["provision"] - 5.) < TOL and abs(s6["equity"] - (100 + 10 + 4 + .02 * 50 - .01 * 50 - 5 - 4)) < TOL + 0.0, 5., o6["provision"], TOL)
o6b, s6b = fc.step(X(demand_nfc=0., nfc_funds=100.), Pm, s6); rec("A6c", "arrears served later from borrower funds", s6b["arrears_nfc"] < s6["arrears_nfc"] and o6b["principal_repaid"] > 0, "decrease", s6b["arrears_nfc"], TOL)
# A7 dividend constraint & later payment
o7, s7 = fc.step(X(demand_nfc=0., retention_fin=0.), Pm, S(equity=20.)); rec("A7a", "dividend capped by capital headroom, payable carried", abs(o7["dividends_paid"] - 1.5) < TOL and abs(s7["div_payable"] - 2.5) < TOL, 1.5, o7["dividends_paid"], TOL)
o7b, s7b = fc.step(X(demand_nfc=0., retention_fin=30., div_declared_fin=0.), Pm, s7); rec("A7b", "carried dividend paid when headroom returns", o7b["dividends_paid"] > 0 and s7b["div_payable"] < s7["div_payable"], "decrease", s7b["div_payable"], TOL)
# A9 double count / existing path OFF preserved
oa, sa = fc.step(X(), dict(Pm, existing_credit_frame_on=True), S()); rec("A9", "existing credit frame on: no new credit (no double count)", oa["approved_total"] == 0 and sa["loans_nfc"] == 200. and oa["binding"] == "existing_frame", 0, oa["approved_total"], TOL)
# A10 mechanics
sess = fc.Session(Pm, S()); sess.trial(1, X()); sess.discard(); rec("A10a", "discard leaves state unchanged", sess.s == S() and 1 not in sess.hist, "initial", "initial", 0)
sess.trial(1, X()); sess.commit(); dup = False
try: sess.trial(1, X())
except RuntimeError: dup = True
rec("A10b", "duplicate commit year rejected", dup, True, dup, 0)
x0 = X(); s0 = S(); fc.step(x0, Pm, s0); rec("A10c", "inputs and state not mutated", x0 == X() and s0 == S(), True, True, 0)
def run():
    se = fc.Session(Pm, S()); r = []
    for y in range(4): se.trial(y, X(demand_nfc=10. * y)); r.append(se.commit()["equity_close"])
    return r
rec("A10d", "rerun identical", run() == run(), "equal", "equal", 0)
bad = False
try: fc.step(X(demand_nfc=-1.), Pm, S())
except ValueError: bad = True
rec("A10e", "negative demand rejected", bad, True, bad, 0)
miss = False
try: fc.step({}, Pm, S())
except KeyError: miss = True
rec("A10f", "missing input rejected", miss, True, miss, 0)
# A12 attribution
sna = pd.read_csv(D + "/SNA_FIN_Income_FY2024.csv").set_index("item").value_trn
cls = dict(interest=sna.interest_paid, dividends=sna.dividends_paid + sna.quasi_withdrawals_paid, fdi_reinvested=sna.fdi_reinvested_paid, invest_income_policyholders=sna.invest_inc_policyholders, invest_income_pension=sna.invest_inc_pension, invest_income_fund=sna.invest_inc_fund_investors, rent=sna.rent_paid)
at = fc.attribute(100., cls, {"invest_income_policyholders": {"HH": 1.}, "invest_income_pension": {"HH": 1.}, "fdi_reinvested": {"ROW": 1.}})
rec("A12a", "attribution conserves total", abs(sum(at.values()) - 100.) < TOL, 100., sum(at.values()), TOL)
rec("A12b", "unlabelled classes stay UNATTRIBUTED (interest, dividends, fund investors, rent)", all(at[(c, "UNATTRIBUTED")] > 0 for c in ("interest", "dividends", "invest_income_fund", "rent")) and abs(at[("invest_income_policyholders", "UNATTRIBUTED")]) < TOL, True, True, TOL)
# existing path reproduction on fixed data
d = pd.read_csv(D + "/FIN_Annual_Inputs.csv").set_index("year"); A = pd.read_csv(O + "/FIN_Credit_Scenarios_Annual.csv"); f0 = A[A.case == "F0_existing_frame"].set_index("year")
mx = max(float((f0.loans_hh_close - d.loans_hh.loc[2027:]).abs().max()), float((f0.loans_nfc_close - d.loans_nfc.loc[2027:]).abs().max()), float((f0.bonds_close - d.bonds_fin.loc[2027:]).abs().max()), float((f0.deposits_close - d.deposits_fin.loc[2027:]).abs().max()))
rec("B1", "F0 reproduces existing FIN loans/bonds/deposits stocks (2027-2055)", mx < TOL * 10, 0, mx, TOL * 10)
bs = pd.read_csv(P + "/Balance_Sheets.csv"); mx2 = 0
for ins in ("DEP", "LOAN", "BOND", "FUND"):
    g = bs[bs.instrument == ins].groupby("year")[["close_asset", "close_liability"]].sum(); mx2 = max(mx2, float((g.close_asset - g.close_liability).abs().max()))
rec("B2", "counterparty identity: sum of assets == sum of liabilities for DEP/LOAN/BOND/FUND (30 years)", mx2 < TOL * 10, 0, mx2, TOL * 10)
dep = bs[(bs.instrument == "DEP") & (bs.sector != "FIN")]; e3 = float((dep.open_asset + dep.flow + dep.revaluation - dep.close_asset).abs().max()); rec("B3a", "holder deposits: opening + flow + revaluation = closing (all non-FIN holders, 30 years)", e3 < TOL * 10, 0, e3, TOL * 10)
lb = bs[bs.instrument.isin(["LOAN", "BOND"]) & bs.sector.isin(["FIN", "HH", "NFC", "GOV"])]; unrec = float(((lb.close_asset - lb.open_asset) - (lb.close_liability - lb.open_liability)).abs().max()); fl = float(lb.flow.abs().max())
rows.append(dict(id="B3b", name="loans/bonds: opening + flow + revaluation = closing", status="INFO", expected="n/a", actual=f"flow column max abs {fl}; stocks change with flow=0", tolerance="-", note="loan and bond flow/revaluation are not populated in the delivered Balance_Sheets: identity not testable (未検証); B4 stock continuity and counterparty identity B2 used"))
cont = max(float((d.loans_fin_open.loc[2027:] - d.loans_fin_asset.shift(1).loc[2027:]).abs().max()), float((d.deposits_fin_open.loc[2027:] - d.deposits_fin.shift(1).loc[2027:]).abs().max()))
rec("B4", "FIN opening equals previous closing (loans, deposits)", cont < TOL * 10, 0, cont, TOL * 10)
rec("B5", "FIN loans = HH + NFC + other borrowers loan liabilities", float((d.loans_fin_asset - d.loans_hh - d.loans_nfc - d.loans_other_borrowers).abs().max()) < TOL, 0, 0, TOL)
dc = float((d.deposits_fin - d.deposits_counterparty_sum).abs().max()); rec("B6", "FIN deposit liability = sum of holder deposit assets", dc < TOL * 10, 0, dc, TOL * 10)
# JOINT FIN accrual identity from the Work table
ai = float((d.FIN_entrepreneurial_profit.loc[2027:] - d.FIN_tax_accrued.loc[2027:] - d.FIN_after_tax_profit.loc[2027:]).abs().max()); rec("B7", "FIN entrepreneurial profit - tax = after-tax profit (Work JOINT)", ai < TS, 0, ai, TS)
cash_gap = (d.FINL_accrual_net - d.FINL_cash_net).loc[2027:]; expl = d.FINL_closure_memo_net.loc[2027:] + d.FINL_AR.diff().loc[2027:] + d.FINL_AP.diff().loc[2027:]
gap = float((cash_gap - expl).abs().max()); rec("B8", "FIN accrual-cash gap = closure memo + change in receivables/payables (Work ledger)", gap < 0.05, 0, gap, 0.05, "tolerance 0.05 trn declared; residual reported, not filled")
# credit-conservation across scenarios
for c, g in A.groupby("case"):
    g = g.set_index("year"); inc = g.incremental_loans_close.diff().fillna(g.incremental_loans_close.iloc[0]); e = float((inc - (g.approved_total - g.principal_repaid)).abs().max()); rec("C1_" + c, "incremental loans = approvals - principal repaid (" + c + ")", e < TOL * 10, 0, e, TOL * 10)
    dd = float(((g.deposits_close - f0.deposits_close) - (g.incremental_loans_close)).abs().max()); rec("C2_" + c, "deposit difference to F0 = incremental loans outstanding (" + c + ")", dd < TOL * 10, 0, dd, TOL * 10)
ck = pd.read_csv(O + "/FIN_Income_Attribution_Check.csv"); rec("C3", "attribution conserves FIN property income paid (29 years)", float((ck.paid - ck.sum_attributed).abs().max()) < TOL * 10, 0, float((ck.paid - ck.sum_attributed).abs().max()), TOL * 10)
pd.DataFrame(rows).to_csv(O + "/Functional_Tests.csv", index=False)
print(len(rows), "tests", sum(r["status"] != "PASS" for r in rows), "FAIL")
for r in rows:
    if r["status"] != "PASS": print(r)
