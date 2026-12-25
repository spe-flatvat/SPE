"""M24j static tests on SYNTHETIC data (not model results).  static_tests.py STAGE ENGINE_BEHAVIOUR_SOURCE  (from the delivery root).
Sector by sector: overseas price, exchange rate and quantities fixed, only the domestic consumption-tax rate moves."""
import os, sys
from pathlib import Path
import pandas as pd
sys.path.insert(0, sys.argv[1])
os.environ["SPE_IMPORT_TAX"] = "SEPARATE"
import ImportTax as it
out = []
def ok(i, d, b, v=""): out.append([i, d, "PASS" if b else "FAIL", v]); print(out[-1][2], i, d, v)
src = Path(sys.argv[2]).read_text(encoding="utf-8")
# the engine statements the sector formulas below transcribe
for i, line in enumerate(('npish_c = hh_c_ok * self.npish_c_ratio', 'X = self.x_ratio * gdp', 'i_np = self.npish_i_ratio * gdp', 'buy("HH", "capex_purchase", i_hh_r)',
                          'buy("GOV", "capex_purchase", i_gg)', 'pay("NFC", "ROW", "import_content_of_exports", X * m)'), 1):
    ok(f"T{i}", "fixed engine statement present: " + line, line in src)
m, fs = 0.1928, 0.25
base = dict(C=300.0, ratio=0.022, cfc=2.5, x=0.19, i_np=0.008, G=600.0, HH_CAPEX=20.0, NFC_CAPEX=110.0, FIN_CAPEX=6.0, GOV_CAPEX=28.0, GOV_SUPPLIES=25.0, SS_INKIND_MARKET=38.0, SS_INKIND_NONMARKET=18.0)
rows = []
for f in (1.0, 0.958904, 1.09589):
    C = base["C"] * f; npish_c = base["ratio"] * C; G = base["G"] + (C - base["C"]) + (npish_c - base["ratio"] * base["C"])      # first-round nominal GDP: the price wedge only
    cur = dict(HH_CONSUMPTION=m * C, NPISH_CONSUMPTION=m * (npish_c - base["cfc"]), EXPORT_CONTENT=m * base["x"] * G, NPISH_CAPEX=m * base["i_np"] * G)
    sep = dict(cur, HH_CONSUMPTION=m * C / f, NPISH_CONSUMPTION=m * (npish_c / f - base["cfc"]))
    for k in ("HH_CAPEX", "NFC_CAPEX", "FIN_CAPEX", "GOV_CAPEX", "GOV_SUPPLIES", "SS_INKIND_MARKET", "SS_INKIND_NONMARKET"): cur[k] = sep[k] = m * base[k]
    for k in cur: rows.append(dict(route=k, factor=f, foreign_payment_current=cur[k], foreign_payment_m24i=(m * C / f if k == "HH_CONSUMPTION" else cur[k]), foreign_payment_m24j=sep[k]))
S = pd.DataFrame(rows); S.to_csv("Data/Import_Static_By_Sector_M24j.csv", index=False, float_format="%.12g")
sp = S.groupby("route")[["foreign_payment_current", "foreign_payment_m24i", "foreign_payment_m24j"]].agg(lambda x: x.max() - x.min())
ok("S1", "current booking: HH and NPISH consumption foreign payments move with the domestic rate", sp.loc["HH_CONSUMPTION"].iloc[0] > 1 and sp.loc["NPISH_CONSUMPTION"].iloc[0] > 0.05, f"HH {sp.iloc[:,0]['HH_CONSUMPTION']:.3f}, NPISH {sp.iloc[:,0]['NPISH_CONSUMPTION']:.3f}")
ok("S2", "M24i fixes HH only; NPISH consumption still moves", sp.loc["HH_CONSUMPTION"].iloc[1] < 1e-9 and sp.loc["NPISH_CONSUMPTION"].iloc[1] > 0.05)
ok("S3", "M24j candidate: HH and NPISH consumption do not move", max(sp.loc["HH_CONSUMPTION"].iloc[2], sp.loc["NPISH_CONSUMPTION"].iloc[2]) < 1e-9)
direct = [k for k in sp.index if k in ("HH_CAPEX", "NFC_CAPEX", "FIN_CAPEX", "GOV_CAPEX", "GOV_SUPPLIES", "SS_INKIND_MARKET", "SS_INKIND_NONMARKET")]
ok("S4", "investment, government supplies and in-kind benefit routes carry no domestic-rate wedge", float(sp.loc[direct].abs().to_numpy().max()) == 0.0, f"{len(direct)} routes")
ok("S5", "nominal-GDP-scaled routes (export content, NPISH investment) do move indirectly; NOT changed by the candidate", sp.loc["EXPORT_CONTENT"].iloc[2] > 0.1 and sp.loc["NPISH_CAPEX"].iloc[2] > 0.001, f"export {sp.iloc[:,2]['EXPORT_CONTENT']:.3f}, NPISH capex {sp.iloc[:,2]['NPISH_CAPEX']:.4f}")
# registry and posting rules
vals = {k: m * base.get(k, 0.0) for k in it.ROUTES}; vals["EXPORT_CONTENT"] = m * base["x"] * base["G"]; vals["NPISH_CAPEX"] = m * base["i_np"] * base["G"]
os.environ["SPE_IMPORT_ROUTE_CSV"] = "Config/Import_Routes.csv"
ok("S6", "shipped route table has no shares: nothing is posted", it.route_shares() == {} and it.route_tax(0.1, {}, vals) == 0)
os.environ["SPE_IMPORT_ROUTE_CSV"] = "Config/Import_Routes_TEST_UPPER_BOUND.csv"
try: it.route_shares(); b = False
except ValueError: b = True
ok("S7", "test shares are refused without the explicit test switch", b)
os.environ["SPE_IMPORT_ROUTE_ALLOW_TEST"] = "ON"; sh = it.route_shares()
ok("S8", "unidentified routes (in-kind benefits) are never posted", set(sh) == {k for k, v in it.ROUTES.items() if v == "SUPPLIER_CREDITABLE"} and len(sh) == 7)
extra = it.route_tax(0.1, sh, vals); vat = 30.0; a = it.split(vat, 50.0, 0.095); c = it.split(vat, 50.0, 0.095, extra)
ok("S9", "gross route tax raises import tax and lowers the domestic line by the same amount; total unchanged", abs((c[0] - a[0]) - extra) < 1e-12 and abs((c[0] + c[2] - c[3]) - vat) < 1e-12 and abs((a[2] - c[2]) - extra) < 1e-12, f"extra {extra:.3f}")
t = it.split(5.0, 50.0, 0.095, 10.0); ok("S10", "if route tax exceeds total tax the excess is refunded once", abs(t[0] - 14.75) < 1e-12 and t[2] == 0.0 and abs(t[3] - 9.75) < 1e-12)
ok("S11", "extra = 0 gives the M24i result bit for bit", it.split(vat, 41.7, 0.0775) == it.split(vat, 41.7, 0.0775, 0.0))
w12 = 0.0; w13 = 0.0
for f_ in (0.958904, 1.0, 1.046):
    m_, cut = 0.19, 24.6; k_ = (1 - m_ / f_) / (1 - m_); gain = cut * k_
    w12 = max(w12, abs((1 - m_) * gain - (1 - m_ / f_) * cut), abs((gain - cut) - m_ * (gain - cut / f_)))
    if f_ == 1.0: w13 = abs(gain - cut)
ok("S12", "shift from consumption to investment: domestic orders and GDP expenditure unchanged (correction formula)", w12 < 1e-12, f"max {w12:.1e}")
ok("S13", "factor 1 gives the current engine shift", w13 < 1e-12)
pd.DataFrame(out, columns=["id", "check", "status", "value"]).to_csv("Results/Static_Tests.csv", index=False)
print("TOTAL", sum(r[2] == "PASS" for r in out), "/", len(out))
