"""Hand-vector tests.  Expected values were derived BY HAND and written before corp_f.py was first executed."""
import sys, os, csv
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import corp_f as K, profit_bridge as PB, tax_policy as T
res = []
def ok(name, cond, detail=""): res.append((name, bool(cond), detail))
def near(a, b, t=1e-9): return abs(a - b) <= t
def raises(f, *a, **k):
    try: f(*a, **k)
    except (ValueError, RuntimeError, KeyError): return True
    return False
# V1 surcharge base: tax-amount base vs income base vs unknown
ok("V1a TAX base: 0.1 x 37 = 3.7", near(K.surcharge("TAX", 37.0, 150.0, .1), 3.7))
ok("V1b INCOME base: 0.01 x 150 = 1.5", near(K.surcharge("INCOME", 37.0, 150.0, .01), 1.5))
ok("V1c INCOME base with loss -> 0 (no negative surcharge)", near(K.surcharge("INCOME", 37.0, -20.0, .01), 0.0))
ok("V1d undecided base kind -> None (not zero)", K.surcharge(None, 37.0, 150.0, .1) is None)
ok("V1e negative rate rejected", raises(K.surcharge, "TAX", 37.0, 150.0, -.1))
ok("V1f increment over existing surcharge rate: (0.08-0.04)x100 = 4; existing unidentified -> None", near(K.surcharge_increment(100.0, .08, .04), 4.0) and K.surcharge_increment(100.0, .08, None) is None)
ok("V1g applying a surcharge on a tax that already includes it is rejected", raises(K.surcharge, "TAX", 37.0, 150.0, .1, tax_includes_surcharge=True))
# V2 depreciation schedules (sum to 1) and cohort deductions
ok("V2a SL life 4 = .25 x4", near(K.schedule("SL", 4)[0], .25) and len(K.schedule("SL", 4)) == 4 and near(sum(K.schedule("SL", 4)), 1))
ok("V2b ACC life 2 a=.5: [.75,.25]", near(K.schedule("ACC", 2, .5)[0], .75) and near(K.schedule("ACC", 2, .5)[1], .25) and near(sum(K.schedule("ACC", 2, .5)), 1))
ok("V2c ACC life 4 a=1: [1,0,0,0] (full expensing)", near(K.schedule("ACC", 4, 1.0)[0], 1.0) and near(sum(K.schedule("ACC", 4, 1.0)), 1))
ok("V2d bad inputs rejected", raises(K.schedule, "SL", 0) and raises(K.schedule, "ACC", 3, 1.2) and raises(K.schedule, "XX", 3))
# V3 cohort timing difference (acceleration is timing, not a permanent cut)
c = {2027: 100.0}
d = [K.hyper_delta(c, y, 2, .5) for y in (2027, 2028, 2029)]
ok("V3a delta +25, -25, 0", near(d[0], 25) and near(d[1], -25) and near(d[2], 0) and near(sum(d), 0))
c2 = {2027: 100.0, 2028: 60.0}
ok("V3b two cohorts (L2,a.5): 2028 delta = -25 + 60*.25 = -10", near(K.hyper_delta(c2, 2028, 2, .5), -25 + 15))
ok("V3c remaining balances: SL after 2027 = 50, ACC = 25", near(K.balance(c, 2027, 2, "SL"), 50) and near(K.balance(c, 2027, 2, "ACC", .5), 25))
# V4 applying an extra deduction to taxable income (cap, carry-forward, loss year, add-back, no negative tax)
r = K.apply_deduction(100.0, 30.0, 0.0, None, True); ok("V4a ded 30 on 100 -> taxable 70 used 30 carry 0", near(r["taxable"], 70) and near(r["used"], 30) and near(r["carry_out"], 0))
r = K.apply_deduction(100.0, 150.0, 0.0, None, True); ok("V4b ded 150 on 100 -> taxable 0 used 100 carry 50", near(r["taxable"], 0) and near(r["used"], 100) and near(r["carry_out"], 50))
r = K.apply_deduction(100.0, 150.0, 0.0, 0.5, True); ok("V4c cap 50% -> used 50 carry 100", near(r["used"], 50) and near(r["carry_out"], 100) and near(r["taxable"], 50))
r = K.apply_deduction(100.0, 150.0, 0.0, 0.5, False); ok("V4d no carry: lost 100 flagged", near(r["lost"], 100) and near(r["carry_out"], 0))
r = K.apply_deduction(-10.0, 30.0, 0.0, None, True); ok("V4e loss year: taxable 0, used 0, carry 30, no refund", near(r["taxable"], 0) and near(r["used"], 0) and near(r["carry_out"], 30))
r = K.apply_deduction(100.0, -20.0, 0.0, None, True); ok("V4f add-back (later-year acceleration reversal): taxable 120", near(r["taxable"], 120) and near(r["used"], -20))
r = K.apply_deduction(100.0, 10.0, 25.0, None, True); ok("V4g carry-in 25 + new 10 -> used 35, taxable 65", near(r["used"], 35) and near(r["taxable"], 65) and near(r["carry_out"], 0))
# V5 tax effect and interaction of both measures
ok("V5a hyper tax change = -0.23 x used deduction 30 = -6.9", near(K.hyper_tax_change(30.0, .23), -6.9))
ok("V5b TAX-base surcharge on tax after hyper: 0.1*(100-10)=9 (single 10)", near(K.surcharge("TAX", 100.0, 400.0, .1), 10.0) and near(K.surcharge("TAX", 100.0 - 10.0, 400.0, .1), 9.0))
ok("V5c INCOME-base surcharge on income after deduction: 0.1*(400-30)=37 (single 40)", near(K.surcharge("INCOME", 100.0, 400.0, .1), 40.0) and near(K.surcharge("INCOME", 100.0, 400.0 - 30.0, .1), 37.0))
# V6 year composition: OFF / surcharge only / hyper only / both  (tax_existing 100, income 400, rate .23, cohort: eligible 200 L=2 a=1 -> year0 ded 200, SL 100)
K0 = dict(tax_existing=100.0, income=400.0, rate=.23, cohorts={2030: 200.0}, year=2030, life=2, acc=1.0, base_kind="TAX", s=.1, cap=None, carry_in=0.0)
o = K.corporate_year(**K0, surcharge_on=False, hyper_on=False); ok("V6a OFF: zero change, tax 100", near(o["delta_accrued"], 0) and near(o["tax_total"], 100))
o = K.corporate_year(**K0, surcharge_on=True, hyper_on=False); ok("V6b surcharge only: +10", near(o["surcharge"], 10) and near(o["delta_accrued"], 10) and near(o["hyper_tax_change"], 0))
o = K.corporate_year(**K0, surcharge_on=False, hyper_on=True); ok("V6c hyper only: extra ded 200-100=100, used 100, tax change -23", near(o["extra_deduction"], 100) and near(o["used"], 100) and near(o["hyper_tax_change"], -23) and near(o["delta_accrued"], -23))
o = K.corporate_year(**K0, surcharge_on=True, hyper_on=True); ok("V6d both (TAX base): surcharge 0.1*(100-23)=7.7, net -15.3", near(o["surcharge"], 7.7) and near(o["delta_accrued"], 7.7 - 23))
o = K.corporate_year(**{**K0, "base_kind": "INCOME", "s": .1}, surcharge_on=True, hyper_on=True); ok("V6e both (INCOME base): 0.1*(400-100)=30, net 30-23=7", near(o["surcharge"], 30) and near(o["delta_accrued"], 7))
o = K.corporate_year(**{**K0, "income": 50.0}, surcharge_on=False, hyper_on=True); ok("V6f small income 50: used 50, carry 50, tax change -11.5, carry shown", near(o["used"], 50) and near(o["carry_out"], 50) and near(o["hyper_tax_change"], -11.5))
o = K.corporate_year(**{**K0, "income": -30.0, "base_kind": "INCOME"}, surcharge_on=True, hyper_on=True); ok("V6g loss year (INCOME base -30): surcharge INCOME 0, no hyper saving, carry 100", near(o["hyper_tax_change"], 0) and near(o["carry_out"], 100))
o = K.corporate_year(**{**K0, "tax_existing": 10.0}, surcharge_on=False, hyper_on=True); ok("V6h tax floor: saving 23 cannot exceed tax 10 -> total 0, no refund", near(o["tax_total"], 0) and near(o["delta_accrued"], -10) and near(o["unabsorbed_saving"], 13))
o = K.corporate_year(**{**K0, "base_kind": None}, surcharge_on=True, hyper_on=False); ok("V6i undecided base: surcharge None, delta None (not zero)", o["surcharge"] is None and o["delta_accrued"] is None)
# V7 cash settlement: accrual / paid / unpaid / old arrears / cash shortage
s = K.settle(10.0, .8, 5.0, 100.0); ok("V7a accrued +10 paid 80%: new paid 8, arrears new 2, repay old 5 -> paid 13, arrears close 2", near(s["paid_total"], 13) and near(s["arrears_close"], 2) and near(s["new_arrears"], 2))
s = K.settle(10.0, 1.0, 5.0, 6.0); ok("V7b cash room 6: old arrears repaid 0 first? new paid limited -> paid 6, arrears close 9", near(s["paid_total"], 6) and near(s["arrears_close"], 9))
s = K.settle(-4.0, .8, 0.0, 100.0); ok("V7c saving -4 reduces tax paid by 4, no refund beyond tax", near(s["paid_total"], -4))
ok("V7d old-arrears repayment is not new income or accrual", near(K.settle(0.0, 1.0, 5.0, 100.0)["new_accrual"], 0) and near(K.settle(0.0, 1.0, 5.0, 100.0)["paid_total"], 5))
# V8 funds link and conservation, no automatic investment
f = K.funds_link(7.0); ok("V8a investable funds change = -tax paid change; GOV +7; investment response not computed", near(f["investable_funds_delta"], -7) and near(f["gov_cash_delta"], 7) and f["investment_response"] is None and near(f["investable_funds_delta"] + f["gov_cash_delta"], 0))
ok("V8b VAT rebate pool excludes corporate tax", near(K.vat_pool(5.0, 3.0, 99.0), 2.0))
# V9 trial / commit / discard, duplicates
S = K.CorpSession(); st0 = dict(S.state)
S.trial(2030, dict(carry=40.0, arrears=3.0)); S.discard(); ok("V9a discard restores state", S.state == st0)
S.trial(2030, dict(carry=40.0, arrears=3.0)); S.commit(); ok("V9b commit keeps state", S.state["carry"] == 40.0)
S.trial(2031, dict(carry=1.0, arrears=0.0)); ok("V9c duplicate commit of year 2030 rejected", raises(lambda: (S.trial(2030, dict(carry=0.0, arrears=0.0)))))
# V10 profit_bridge connection: investable funds change equals minus paid change (tax_existing replaced by tax_total)
x = dict(os_net=100.0, prop_rec=20.0, prop_paid_nondiv=30.0, div_existing=10.0, tax_existing=20.0, transfers_net=0.0, cfc_cash=40.0, capex=50.0)
a, _ = PB.step(x, {}, PB.initial_state()); b, _ = PB.step({**x, "tax_existing": 27.0}, {}, PB.initial_state())
ok("V10 +7 tax -> investable funds -7 in profit_bridge", near(b["investable_funds"] - a["investable_funds"], -7.0))
if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else None
    npass = sum(1 for _, c, _ in res if c)
    for n, c, d in res: print(("PASS " if c else "FAIL ") + n + ((" | " + d) if d else ""))
    print(f"{npass}/{len(res)} PASS")
    if out:
        with open(out, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f, lineterminator="\n"); w.writerow(["test", "result", "detail"]); [w.writerow([n, "PASS" if c else "FAIL", d]) for n, c, d in res]
    sys.exit(0 if npass == len(res) else 1)
