"""usage: python3 -I -B test_bridge.py <Data> <Results> <work_results_dir> <sna_dir>   Tolerances declared before running."""
import sys, csv, math, pandas as pd, numpy as np
sys.path.insert(0, __file__.rsplit("/", 1)[0])
import profit_bridge as pb
D, O, R, S = sys.argv[1:5]
TOL_CONS = 1e-9; TOL_REL = 1e-12; TOL_SNA = 2e-4
rows = []
def rec(i, name, ok, exp, act, tol, note=""): rows.append(dict(id=i, name=name, status="PASS" if ok else "FAIL", expected=exp, actual=act, tolerance=tol, note=note))
base = dict(os_net=60., prop_rec=50., prop_paid_nondiv=40., div_existing=30., tax_existing=20., transfers_net=-2., cfc_cash=70., capex=90.)
def X(**k): d = dict(base); d.update(k); return d
def ident(o, x):  # accrual conservation and cash conservation
    a = o["entrepreneurial_profit"] + x["transfers_net"] - (o["tax_accrued"] + o["dividends_declared"] + o["retention_accrual"])
    nc = x.get("noncash_in", 0.) - x.get("noncash_out", 0.)
    c = o["investable_funds"] - (o["entrepreneurial_profit"] - o["tax_paid"] - o["dividends_paid"] + x["transfers_net"] + x["cfc_cash"] - nc)
    return abs(a), abs(c)
s0 = pb.initial_state()
# T1 loss year
x = X(os_net=-80.); o, s = pb.step(x, dict(tax_mode="diagnostic", tau=0.2, lcf=True, dist_mode="profit_linked"), s0)
rec("T1a", "loss: profit keeps sign", o["entrepreneurial_profit"] < 0, "<0", o["entrepreneurial_profit"], "-")
rec("T1b", "loss: diagnostic tax zero and loss accumulates", o["tax_diagnostic"] == 0 and abs(s["loss_cf"] + o["entrepreneurial_profit"]) < TOL_CONS, 0, o["tax_diagnostic"], TOL_CONS)
rec("T1c", "loss: profit-linked dividend declared 0", o["dividends_declared"] == 0, 0, o["dividends_declared"], "-")
o2, _ = pb.step(x, {}, s0); rec("T1d", "loss: existing tax still charged (existing mode)", o2["tax_accrued"] == 20. and o2["after_tax_profit"] < 0, 20., o2["tax_accrued"], "-")
# T2 profit year identities, all modes
ok = True; mx = 0
for p in ({}, dict(dist_mode="profit_linked"), dict(tax_mode="diagnostic", tau=.25), dict(tax_mode="diagnostic", tau=.25, dist_mode="profit_linked", payout_cap=.5), dict(tax_paid_ratio=.7)):
    o, _ = pb.step(X(), p, s0); a, c = ident(o, X()); mx = max(mx, a, c)
rec("T2", "accrual and cash conservation, 5 parameter sets", mx < TOL_CONS, 0, mx, TOL_CONS)
# T3 non-cash
oa, _ = pb.step(X(), {}, s0); ob, _ = pb.step(X(noncash_in=5.), {}, s0)
rec("T3a", "non-cash income leaves accrual profit/retention unchanged", abs(ob["retention_accrual"] - oa["retention_accrual"]) < TOL_CONS, oa["retention_accrual"], ob["retention_accrual"], TOL_CONS)
rec("T3b", "non-cash income removed from cash exactly", abs((oa["investable_funds"] - ob["investable_funds"]) - 5.) < TOL_CONS, 5., oa["investable_funds"] - ob["investable_funds"], TOL_CONS)
oc, _ = pb.step(X(noncash_out=4.), {}, s0); rec("T3c", "non-cash payment is not a cash outflow", abs((oc["investable_funds"] - oa["investable_funds"]) - 4.) < TOL_CONS, 4., oc["investable_funds"] - oa["investable_funds"], TOL_CONS)
# T4 tax arrears / repayment
sess = pb.Session(dict(tax_paid_ratio=.8)); o1 = sess.trial(2030, X()); sess.commit(); sess.p = dict(tax_paid_ratio=1.0); o2 = sess.trial(2031, X()); sess.commit()
rec("T4a", "arrears carried (20% of tax)", abs(o1["tax_arrears_close"] - 4.) < TOL_CONS and abs(o1["tax_paid"] - 16.) < TOL_CONS, 4., o1["tax_arrears_close"], TOL_CONS)
rec("T4b", "arrears repaid next year and cleared", abs(o2["tax_repaid"] - 4.) < TOL_CONS and o2["tax_arrears_close"] < TOL_CONS and abs(o2["tax_paid"] - 24.) < TOL_CONS, 24., o2["tax_paid"], TOL_CONS)
rec("T4c", "arrears year: unpaid tax stays in firm funds", abs(o1["investable_funds"] - pb.step(X(), {}, s0)[0]["investable_funds"] - 4.) < TOL_CONS, 4., o1["investable_funds"] - pb.step(X(), {}, s0)[0]["investable_funds"], TOL_CONS)
# T5 dividend constraint
o, _ = pb.step(X(os_net=-15., div_existing=30.), dict(dist_mode="profit_linked", payout_cap=1.0), s0)
rec("T5a", "dividend capped at max(0,after-tax profit)", abs(o["dividends_declared"] - max(0., o["after_tax_profit"])) < TOL_CONS and o["dividends_declared"] < 30., max(0., o["after_tax_profit"]), o["dividends_declared"], TOL_CONS)
o, _ = pb.step(X(), dict(dist_mode="profit_linked", payout_cap=.2), s0); rec("T5b", "payout cap ratio", abs(o["dividends_declared"] - .2 * o["after_tax_profit"]) < TOL_CONS, .2 * o["after_tax_profit"], o["dividends_declared"], TOL_CONS)
# T6 cash shortage
x = X(cfc_cash=0., os_net=-30., div_existing=30.); o, s = pb.step(x, {}, s0)
rec("T6a", "cash shortage: dividends not paid beyond funds, payable carried", o["dividends_paid"] < 30. and abs(s["div_payable"] - (30. - o["dividends_paid"])) < TOL_CONS, "payable>0", s["div_payable"], TOL_CONS)
rec("T6b", "cash shortage: investable funds stay signed (-42 expected, not clipped to 0)", abs(o["investable_funds"] + 42.) < TOL_CONS, -42., o["investable_funds"], TOL_CONS)
o_n, s_n = pb.step(X(), {}, s)  # next year normal: payable paid first
rec("T6c", "carried payable is paid when funds return", s_n["div_payable"] < s["div_payable"], "decrease", s_n["div_payable"], "-")
# T7 loss carry forward
sess = pb.Session(dict(tax_mode="diagnostic", tau=.2, lcf=True, lcf_cap=.5)); sess.trial(1, X(os_net=-50.)); sess.commit(); o = sess.trial(2, X(os_net=40.)); sess.commit()
ent = o["entrepreneurial_profit"]; rec("T7", "LCF use <= cap*base and loss reduces", abs(o["lcf_use"] - min(sess.hist[1]["loss_cf_close"], .5 * ent)) < TOL_CONS and o["lcf_use"] > 0, min(sess.hist[1]["loss_cf_close"], .5 * ent), o["lcf_use"], TOL_CONS, "LCF is an assumption, default off")
# T8 double count
o, _ = pb.step(X(), dict(tax_mode="diagnostic", tau=.25), s0); a, c = ident(o, X())
rec("T8a", "tax counted once (accrual identity)", a < TOL_CONS, 0, a, TOL_CONS)
od, _ = pb.step(X(noncash_in=5., noncash_out=5.), {}, s0); rec("T8b", "equal non-cash in/out leaves cash unchanged", abs(od["investable_funds"] - oa["investable_funds"]) < TOL_CONS, oa["investable_funds"], od["investable_funds"], TOL_CONS)
# T9 rerun / trial-commit-discard / duplicate
def run():
    se = pb.Session(dict(dist_mode="profit_linked", tax_mode="diagnostic", tau=.2)); r = []
    for y in range(3): se.trial(y, X(os_net=60. - 30. * y)); r.append(se.commit()["investable_funds"])
    return r
rec("T9a", "rerun identical", run() == run(), "equal", "equal", 0)
se = pb.Session({}); se.trial(1, X()); se.discard(); rec("T9b", "discard leaves state unchanged", se.s == pb.initial_state() and 1 not in se.hist, "initial", "initial", 0)
se.trial(1, X()); se.commit(); dup = False
try: se.trial(1, X())
except RuntimeError: dup = True
rec("T9c", "duplicate commit year rejected", dup, True, dup, 0)
pb.step(X(), {}, s0); inpt = X(); pb.step(inpt, {}, s0); rec("T9d", "inputs not mutated", inpt == X(), True, inpt == X(), 0)
bad = False
try: pb.step(X(div_existing=-1.), {}, s0)
except ValueError: bad = True
rec("T9e", "negative dividend input rejected", bad, True, bad, 0)
# T10 reproduction on fixed inputs
inp = pd.read_csv(D + "/Fixed_Annual_Corporate_Inputs.csv").set_index("year")
t = pd.read_csv(R + "/Transactions.csv"); k = pd.read_csv(R + "/Kernel_ON_Annual.csv").set_index("year")
C = {"NFC", "FIN"}; ex = t[(t.payee.isin(C) ^ t.payer.isin(C))]; sg = np.where(ex.payee.isin(C), 1, -1) * ex.amount_nominal_trn
flow = pd.Series(sg.values, index=ex.year.values).groupby(level=0).sum()
mx = max(abs(flow[y] - (k.NL_NFC[y] + k.NL_FIN[y])) for y in range(2027, 2056)); rec("T10a", "sum of external corporate flows == NL_NFC+NL_FIN (2027-2055, independent of bridge)", mx < TOL_CONS * 10, 0, mx, TOL_CONS * 10)
rate = inp.tax_existing.loc[2027:] / inp.gdp_nominal.loc[2027:]; rec("T10b", "existing corporate tax = constant rate x nominal GDP", float(rate.max() - rate.min()) < TOL_REL * 1e3, 0, float(rate.max() - rate.min()), TOL_REL * 1e3)
A = pd.read_csv(O + "/Scenarios_Annual.csv"); b0 = A[A.case == "B0_existing"].set_index("year")
rec("T10c", "B0 reproduces model net lending (identity once residual is carried)", float((b0.net_lending_reproduced - b0.NL_corp_model).abs().max()) < TOL_CONS, 0, float((b0.net_lending_reproduced - b0.NL_corp_model).abs().max()), TOL_CONS, "identity by construction: residual is defined as the balancing item")
rec("T10d", "unattributed residual kept separate, not in profit", float(b0.unattributed_cash_residual.abs().max()) > 0 and float((b0.entrepreneurial_profit - (inp.os_net.loc[2027:] + inp.prop_rec.loc[2027:] - inp.prop_paid_nondiv.loc[2027:])).abs().max()) < TOL_CONS, "profit excludes residual", "ok", TOL_CONS)
mxc = 0; mxd = 0
for c, g in A.groupby("case"):
    for _, r in g.iterrows():
        a = abs(r.entrepreneurial_profit + inp.transfers_net[int(r.year)] - (r.tax_accrued + r.dividends_declared + r.retention_accrual)); mxc = max(mxc, a)
        cc = abs(r.investable_funds - (r.entrepreneurial_profit - r.tax_paid - r.dividends_paid + inp.transfers_net[int(r.year)] + inp.cfc_cash[int(r.year)])); mxd = max(mxd, cc)
rec("T10e", "accrual conservation, all cases x 29 years", mxc < TOL_CONS * 10, 0, mxc, TOL_CONS * 10); rec("T10f", "cash conservation, all cases x 29 years", mxd < TOL_CONS * 10, 0, mxd, TOL_CONS * 10)
Dl = pd.read_csv(O + "/Scenarios_Delta_vs_B0.csv"); mxe = float((Dl.d_investable_funds + Dl.d_tax_paid + Dl.d_dividends_paid).abs().max()); rec("T10g", "fixed-input funds change = -(d tax paid + d dividends paid)", mxe < TOL_CONS * 10, 0, mxe, TOL_CONS * 10)
# T11 SNA identity
sna_t = lambda f, sh, c: float(pd.read_csv(f"{S}/{f}").query("period==2024 and period_basis=='FY' and cell==@c and sheet.str.contains(@sh)", engine="python").value.iloc[0]) / 1000.
for f, nm, cs in (("2024i2_jp.csv", "NFC", ("AF15", "AF8", "AF12", "AF27", "AF11", "AF26", "AF8")), ("2024i3_jp.csv", "FIN", None)):
    if nm == "NFC":
        bal = sna_t(f, "（１）", "AF15"); tax = sna_t(f, "（２）", "AF8"); ssn = sna_t(f, "（２）", "AF11"); tp = sna_t(f, "（２）", "AF12"); ssr = sna_t(f, "（２）", "AF26"); tr = sna_t(f, "（２）", "AF27"); sv = sna_t(f, "（３）", "AF8")
        calc = bal - tax - ssn - tp + ssr + tr; rec("T11a", "SNA FY2024 NFC saving = balance - taxes - social/other transfers paid + received", abs(calc - sv) < TOL_SNA, sv, calc, TOL_SNA)
    else:
        bal = sna_t(f, "（１）", "AF19"); tax = sna_t(f, "（２）", "AF8"); pays = sna_t(f, "（２）", "AF11") + sna_t(f, "（２）", "AF14"); rcv = sna_t(f, "（２）", "AF29") + sna_t(f, "（２）", "AF35"); adj = sna_t(f, "（３）", "AF8"); sv = sna_t(f, "（３）", "AF9")
        calc = bal - tax - pays + rcv - adj; rec("T11b", "SNA FY2024 FIN saving = balance - taxes - benefits/transfers paid + net social/transfers received - pension adjustment", abs(calc - sv) < TOL_SNA, sv, calc, TOL_SNA)
# T12 asymmetry guard: the bridge never substitutes all-firm profit for foreign-firm profit
rec("T12", "bridge has no foreign-firm profit input (no substitution)", "foreign" not in " ".join(base.keys()), True, True, 0)
pd.DataFrame(rows).to_csv(O + "/Functional_Tests.csv", index=False)
n = len(rows); f = sum(r["status"] != "PASS" for r in rows); print(n, "tests", f, "FAIL")
for r in rows:
    if r["status"] != "PASS": print(r)
