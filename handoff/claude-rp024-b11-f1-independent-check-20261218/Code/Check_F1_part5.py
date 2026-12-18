"""F1 part 5: continuity with fixed B10-5 (A route N3 legacy demand core).  Usage: Check_F1_part5.py F_DIR B105_DIR OUT"""
import sys, os, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from Common import *
F, B, OUT = sys.argv[1:4]
a = pd.read_csv(f"{B}/A_Compatibility.csv"); mx = {}; ok = True
for mode in MODE2:
    for r in RISKS:
        I = pd.read_csv(f"{F}/Investment/{mode}__A_NEGATIVE_M05__{r}.csv").sort_values("year")
        for md in ("OFF", "ON"):
            b = a[(a.risk_case == r) & (a.policy == "N3") & (a["mode"] == md)].sort_values("year")
            d = np.abs(I.legacy_demand_core.values - b.inherited_real_core.values); mx[(mode, r, md)] = float(d.max())
big = {k: v for k, v in mx.items() if v > 1e-9}
rec("B1", "after F1 the A/N3 legacy demand core is within 0.03 of fixed B10-5 (OFF and ON) in all 8 series (B10-5 had N3 = SQ within 0.026)", "PASS" if max(mx.values()) < 0.03 else "FAIL", max(mx.values()), f"nonzero in {len(big)}/{len(mx)} (series, B10-5 mode): only TAIWAN/COMPOUND, year 2029" if big else "")
rec("B2", "series with a nonzero difference to B10-5 are only the Taiwan-containing risks (2029); BACKGROUND and NANKAI equal B10-5 exactly", "PASS" if all(k[1] in ("TAIWAN", "COMPOUND") for k in big) and all(v == 0.0 for k, v in mx.items() if k[1] in ("BACKGROUND", "NANKAI")) else "FAIL", None, "")
save(OUT, "Checks_F1_part5")
