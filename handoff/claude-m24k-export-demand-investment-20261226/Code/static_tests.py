"""M24k static tests on SYNTHETIC data (not model results).  static_tests.py STAGE ENGINE_BEHAVIOUR_SOURCE  (from the delivery root)."""
import inspect, os, sys
from pathlib import Path
import pandas as pd
sys.path.insert(0, sys.argv[1])
import ExportDemand as xd
src = Path(sys.argv[2]).read_text(encoding="utf-8")
out = []
def ok(i, d, b, v=""): out.append([i, d, "PASS" if b else "FAIL", v]); print(out[-1][2], i, d, v)
for i, line in (("T1", "X = self.x_ratio * gdp"), ("T2", "i_np = self.npish_i_ratio * gdp"), ("T3", "hh_c_r, i_hh_r, firm_r = hh_c_ok * s, i_hh_ok * s, firm_ok * s")):
    ok(i, "fixed engine statement present: " + line, src.count(line) == 1)

# domestic tax rate only: ex-tax price, overseas demand and quantities fixed
x_ratio, q_np, d, quote, ex_tax_gdp, c_ex = 0.22, 2.46, 1.10, 1.12, 640.0, 250.0
gdp = lambda f: ex_tax_gdp + c_ex * (f - 1)          # nominal GDP includes the consumption-tax wedge
rows = []
for f in (1.0, 0.958904, 1.045662):
    rows.append(dict(factor=f, export_order_current=x_ratio * gdp(f), export_order_candidate=xd.BASE_REAL_GDP * x_ratio * d,
                     npish_investment_current=q_np / xd.BASE_REAL_GDP * gdp(f), npish_investment_candidate=q_np * quote))
t = pd.DataFrame(rows); t.to_csv("Data/Static_Tax_Rate_Only_M24k.csv", index=False, float_format="%.10g")
ok("S1", "current rule: export orders and NPISH investment move with the domestic rate alone", t.export_order_current.nunique() == 3 and t.npish_investment_current.nunique() == 3,
   f"export range {t.export_order_current.max() - t.export_order_current.min():.3f}")
ok("S2", "candidates do not move", t.export_order_candidate.nunique() == 1 and t.npish_investment_candidate.nunique() == 1)

os.environ["SPE_EXPORT_DEMAND"] = "VOLUME"
ok("S3", "volume orders use only the year and the base ratio (no model outcome, no future input)", list(inspect.signature(xd.real_orders).parameters) == ["year", "base_ratio"]
   and xd.real_orders(2027, x_ratio) == xd.real_orders(2055, x_ratio) == x_ratio * 580.0)
os.environ["SPE_EXPORT_GROWTH"] = "0.01"
ok("S4", "diagnostic growth compounds from 2026", abs(xd.real_orders(2036, x_ratio) - x_ratio * 580.0 * 1.01 ** 10) < 1e-9)
del os.environ["SPE_EXPORT_GROWTH"]
s, D, X = 0.85, 420.0, 140.0; s2 = xd.share(s, D, X)
ok("S5", "shared fill: same ratio for both, total filled orders unchanged", abs(s2 * (D + X) - (s * D + X)) < 1e-9 and s < s2 < 1, f"private-only {s} -> common {s2:.6f}")
ok("S6", "no capacity shortage -> ratio 1 and no export shortfall", xd.share(1.0, D, X) == 1.0)
ok("S7", "no-shift control returns zero", xd.shift_none(1, 2, 3, 4) == (0.0, 0.0, 0.0))
def refused(env):
    old = dict(os.environ); os.environ.update(env)
    try:
        xd.demand(); xd.supply(); xd.shift(); xd.npish_investment(); return False
    except ValueError: return True
    finally: os.environ.clear(); os.environ.update(old)
del os.environ["SPE_EXPORT_DEMAND"]
ok("S8", "switches default OFF", (xd.demand(), xd.supply(), xd.shift(), xd.npish_investment()) == ("", "", "", ""))
ok("S9", "inconsistent or unknown switch values are refused", all(refused(e) for e in ({"SPE_EXPORT_GROWTH": "0.01"}, {"SPE_EXPORT_DEMAND": "PATH"}, {"SPE_EXPORT_DEMAND": "ON"}, {"SPE_SHIFT": "ALL"})))
pd.DataFrame(out, columns=["id", "check", "status", "value"]).to_csv("Results/Static_Tests.csv", index=False)
print("TOTAL", sum(r[2] == "PASS" for r in out), "/", len(out))
