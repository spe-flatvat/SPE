"""Diagnostic (NON-CANONICAL): when does the supply cap bind? Sweep engine `slack` for F (adapt patch) and N3 (macro_override). usage: ROOT OUT DRAFT   | ... --one COND POLICY SLACK"""
import json, os, subprocess, sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
SL = ["0.02", "0.01", "0.005", "0.0"]
if "--one" in sys.argv:
    i = sys.argv.index("--one"); cond, pol, sl = sys.argv[i+1:i+4]
    if pol == "F": os.environ["SPE_SLACK"] = sl
    import Runtime_Sens as R, Sens_Run as S
    root, out, draft = Path(sys.argv[1]).resolve(), Path(sys.argv[2]), Path(sys.argv[3])
    pr = S.prices_P2() if cond == "C" else None; g = S.growth_path("BASE_1PCT"); tag = f"{cond}_{pol}_{sl}"
    if pol == "F":
        data = R.run_f(root, out/tag, S.risk_factors(), pr, False, g, cond)
        pth = out/tag/"F_Runtime_Trace.json"; pth = pth if pth.exists() else out/tag/"f"/"F_Runtime_Trace.json"; tr = json.load(open(pth))["years"]
        res = dict(real=[r["real_gdp_trn"] for r in data[0]], unmet=[t["unmet"] for t in tr], desired=[t["desired"] for t in tr], capacity=[t["capacity"] for t in tr])
    else:
        capture, sq, native = R.run_common(root, out/tag/"cap", draft, S.risk_factors(), pr, g, cond)
        sqr = [r for r in capture["records"] if r["case"] == sq]
        p3 = pr if cond == "C" else [r["coreD"] for r in sqr]
        rows = R.run_n3(root, out/tag/"n3", capture, sq, native, p3, cond, None, {"slack": float(sl)})[0]
        res = dict(real=[r["real_GDP_trn"] for r in rows], unmet=[r["unmet_demand_real_trn"] for r in rows], desired=[r["desired_real_GDP_trn"] for r in rows], capacity=[r["supply_ceiling_real_trn"] for r in rows])
    json.dump(res, open(out/f"{tag}.json", "w")); sys.exit()
out = Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
for c in "AC":
    for pol in ("F", "N3"):
        for sl in SL:
            subprocess.run([sys.executable, __file__, *sys.argv[1:4], "--one", c, pol, sl], check=True, capture_output=True)
print("done")
