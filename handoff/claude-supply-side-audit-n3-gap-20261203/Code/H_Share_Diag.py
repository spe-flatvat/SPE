"""Diagnostic (NON-CANONICAL): route a share of F net additional education spend into the existing H stock.
usage: python3 H_Share_Diag.py ROOT OUT   (driver)  |  ... --one COND PATH SHARE"""
import json, os, subprocess, sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
if "--one" in sys.argv:
    i = sys.argv.index("--one"); cond, name, share = sys.argv[i+1:i+4]
    os.environ["SPE_H_SHARE"] = share
    import Runtime_Sens as R, Sens_Run as S
    root, out = Path(sys.argv[1]).resolve(), Path(sys.argv[2])
    pr = S.prices_P2() if cond == "C" else None
    data = R.run_f(root, out/f"{cond}_{name}_{share}", S.risk_factors(), pr, False, S.growth_path(name), cond)
    tr = json.load(open(out/f"{cond}_{name}_{share}"/"F_Runtime_Trace.json"))["years"] if (out/f"{cond}_{name}_{share}"/"F_Runtime_Trace.json").exists() else json.load(open(out/f"{cond}_{name}_{share}"/"f"/"F_Runtime_Trace.json"))["years"]
    json.dump(dict(real=[r["real_gdp_trn"] for r in data[0]], supply=[t["supply"] for t in tr], H=[t.get("H") for t in tr],
                   capacity=[t["capacity"] for t in tr], desired=[t["desired"] for t in tr], unmet=[t["unmet"] for t in tr]), open(out/f"{cond}_{name}_{share}.json", "w"))
    sys.exit()
root, out = sys.argv[1], Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
for c in "AC":
    for n in ("BASE_1PCT", "NEGATIVE_M05"):
        for sh in ("0", "0.5", "1.0"):
            subprocess.run([sys.executable, __file__, root, str(out), "--one", c, n, sh], check=True, capture_output=True)
print("done")
