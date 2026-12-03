"""Diagnostic (NON-CANONICAL, limited calculation): does the N3 policy tax wedge scale with the real income level?
Per (condition, path, tag) one subprocess: common model, then N3 either AS_IS or with income_scale multiplied by
IDX[i] = SQ coreY(path)[i] / SQ coreY(BASE_1PCT)[i] (taken from the sensitivity outputs in SENS_OUT).
usage: python3 N3_Income_Index_Diag.py ROOT OUT DRAFT SENS_OUT   (driver)   |  ... --one COND NAME TAG"""
import json, subprocess, sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
PATHS = ["BASE_1PCT", "DECLINE_1_06_03", "STAGNATION_0", "NEGATIVE_M05"]

def one(root, out, draft, sens, cond, name, tag):
    import Runtime_Sens as R, Sens_Run as S
    g = S.growth_path(name); f = S.risk_factors(); pr = S.prices_P2() if cond == "C" else None
    capture, sq, native = R.run_common(root, out/f"{cond}_{name}_{tag}"/"cap", draft, f, pr, g, cond)
    sq_rows = [r for r in capture["records"] if r["case"] == sq]
    base = json.load(open(sens/f"{cond}_BASE_1PCT"/"common_n3.json"))[0]
    idx = [r["coreY"]/b["coreY"] for r, b in zip(sq_rows, base)] if tag == "INCOME_INDEXED" else None
    p3 = pr if cond == "C" else [r["coreD"] for r in sq_rows]
    rows = R.run_n3(root, out/f"{cond}_{name}_{tag}"/"n3", capture, sq, native, p3, cond, idx)[0]
    json.dump(dict(gap=[r["GDP_minus_SQ_trn"] for r in rows], C=[r["GDP_C_difference_trn"] for r in rows],
                   tax=[r["policy_tax_delta_trn"] for r in rows], real=[r["real_GDP_trn"] for r in rows],
                   sq=[r["SQ_real_GDP_trn"] for r in rows], idx=idx), open(out/f"{cond}_{name}_{tag}.json", "w"))

if __name__ == "__main__":
    a = sys.argv
    root, out, draft, sens = Path(a[1]).resolve(), Path(a[2]), Path(a[3]), Path(a[4])
    if "--one" in a:
        i = a.index("--one"); one(root, out, draft, sens, a[i+1], a[i+2], a[i+3]); sys.exit()
    out.mkdir(parents=True, exist_ok=True)
    for c in "AC":
        for n in PATHS:
            for t in ("AS_IS", "INCOME_INDEXED"):
                subprocess.run([sys.executable, __file__, *a[1:5], "--one", c, n, t], check=True, capture_output=True)
    print("done")
