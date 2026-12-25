"""M24i static tests on SYNTHETIC data (not model results).  static_tests.py STAGE   (run from the delivery root)."""
import sys
import pandas as pd
sys.path.insert(0, sys.argv[1])
import ImportTax as it, VolumeMeasure as vm
out = []
def ok(i, d, b, v=""): out.append([i, d, "PASS" if b else "FAIL", v]); print(out[-1][2], i, d, v)
m, d, Q, other, fs, held = 0.1928, 1.2, 300.0, 350.0, 0.25, 1.0
rows = []
for sep in (False, True):
    for f in (1.0, 0.958904, 1.09589):
        C = Q * d * f                                   # fixed quantity, only the domestic rate moves
        foreign = m * C / f if sep else m * C
        vat = it.basket_rate(f, fs) / (1 + it.basket_rate(f, fs)) * C + held
        t, cr, dom, ref = it.split(vat, m * C / f, it.basket_rate(f, fs)) if sep else (0.0, 0.0, vat, 0.0)
        g = other + C - foreign
        real = vm.measure(g, C, m, f, d, sep)[1]
        rows.append(dict(separated=int(sep), factor=f, household_pays=C, foreign_payment=foreign, domestic_supplier_receives=C - foreign, import_tax=t, credit=cr,
                         domestic_net=dom, refund=ref, tax_total=t + dom - ref, nominal_gdp=g, real_constant_price=real))
S = pd.DataFrame(rows); S.to_csv("Data/Import_Static_Test_M24i.csv", index=False, float_format="%.12g")
a, b = S[S.separated == 0], S[S.separated == 1]
sp = lambda x, c: float(x[c].max() - x[c].min())
ok("S1", "current booking: the foreign payment moves with the domestic rate at fixed quantity", sp(a, "foreign_payment") > 1, f"spread {sp(a,'foreign_payment'):.3f}")
ok("S2", "separated: foreign payment does not move", sp(b, "foreign_payment") < 1e-9, f"spread {sp(b,'foreign_payment'):.1e}")
ok("S3", "total consumption tax is the same with and without separation", float((a.tax_total.values - b.tax_total.values).__abs__().max()) < 1e-9)
ok("S4", "household pays the same; the domestic supplier receives the difference", float((a.household_pays.values - b.household_pays.values).__abs__().max()) == 0 and float(((b.domestic_supplier_receives.values - a.domestic_supplier_receives.values) - (a.foreign_payment.values - b.foreign_payment.values)).__abs__().max()) < 1e-9)
ok("S5", "credit <= import tax and <= total tax; no refund here", bool(((b.credit <= b.import_tax + 1e-12) & (b.credit <= b.tax_total + 1e-12) & (b.refund == 0)).all()))
t, cr, dom, ref = it.split(2.0, 100.0, 0.095)
ok("S6", "refund case: import tax above sales tax returns the excess once", abs(t - 9.5) < 1e-12 and cr == 2.0 and dom == 0.0 and abs(ref - 7.5) < 1e-12 and abs(t + dom - ref - 2.0) < 1e-12)
t, cr, dom, ref = it.split(2.0, 0.0, 0.095); ok("S7", "no imports: no import tax, no credit, no refund", t == cr == ref == 0 and dom == 2.0)
ok("S8", "constant-price real GDP invariant at fixed quantity once imports are booked ex tax", sp(b, "real_constant_price") < 1e-9, f"spread {sp(b,'real_constant_price'):.1e}")
pd.DataFrame(out, columns=["id", "check", "status", "value"]).to_csv("Results/Static_Tests.csv", index=False)
print("TOTAL", sum(r[2] == "PASS" for r in out), "/", len(out))
