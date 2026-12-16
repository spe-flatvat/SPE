"""Compare my own re-execution of the fixed runners against the delivered CSV. Usage: Compare_Rerun.py TARGET WORK OUT"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from Common import *
T, W, OUT = sys.argv[1:4]
KEY = ["condition", "path", "risk_case", "policy", "year"]
def cmp(nat, ref, tag, id_):
    mg = nat.merge(ref, on=KEY, suffixes=("", "_ref"))
    cols = [c for c in nat.columns if c + "_ref" in mg and pd.api.types.is_numeric_dtype(mg[c]) and pd.api.types.is_numeric_dtype(mg[c + "_ref"]) and c not in KEY]
    mx = 0; cells = 0; bad = []
    for c in cols:
        ok, m1, n = close(mg[c], mg[c + "_ref"], atol=1e-9, rtol=1e-12); mx = max(mx, m1); cells += n
        if not ok: bad.append((c, m1))
    rec(id_, f"{tag}: rerun vs delivered", "PASS" if (not bad and len(mg) == len(nat)) else "FAIL", mx, f"rows={len(mg)}/{len(nat)} numeric cells={cells} bad={bad[:4]}")
    return cells
tot = 0
for mode in ("OFF", "ON"):
    nat = pd.read_csv(f"{W}/representative/{mode}/Annual_BASE.csv")
    ref = pd.read_csv(f"{T}/Annual_C_NEGATIVE_M05_{mode}.csv"); ref2 = pd.read_csv(f"{T}/Annual_C_BASE_1PCT_{mode}.csv")
    ref = pd.concat([ref, ref2])
    tot += cmp(nat, ref, f"B10-4 representative native {mode} (9 series)", f"RR-rep-{mode}")
for route in PATHS:
    for mode in ("OFF", "ON"):
        d = f"{W}/runs/{route}_{mode}"
        if not os.path.exists(f"{d}/Annual_BASE.csv"): rec(f"RR-{route}-{mode}", "native run output", "未検証", None, "not available"); continue
        nat = pd.read_csv(f"{d}/Annual_BASE.csv")
        ref = pd.read_csv(f"{T}/Annual_{route}_{mode}.csv")
        tot += cmp(nat, ref, f"B10-5 native {route} {mode} ({len(nat)} rows)", f"RR-{route}-{mode}")
    d = f"{W}/runs/{route}_VAT"
    if os.path.exists(f"{d}/Annual_BASE.csv"):
        nat = pd.read_csv(f"{d}/Annual_BASE.csv"); ref = pd.read_csv(f"{T}/F_VAT_OFF.csv")
        nat = nat[(nat.policy == "F") & (nat.risk_case == "BACKGROUND")]
        tot += cmp(nat, ref, f"F VAT_OFF native {route}", f"RR-{route}-VAT")
rec("RR-total", "numeric cells compared between my re-execution and delivered CSV", "INFO", None, str(tot))
save(OUT, "Checks_rerun")
