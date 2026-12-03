"""Verification of sensitivity runs: baseline reproduction + independent recomputation of the nonlabour factor (NON-CANONICAL)."""
import json, sys
from pathlib import Path
OUT = Path(sys.argv[1]); DEST = Path(sys.argv[2])
sys.path.insert(0, str(Path(__file__).resolve().parent))
FIXED = {("A", "SQ"): 528.962, ("A", "F"): 540.275, ("A", "N3"): 483.991, ("C", "SQ"): 672.548, ("C", "F"): 686.428, ("C", "N3"): 627.804}
PATHS = ["BASE_1PCT", "DECLINE_1_06_03", "STAGNATION_0", "NEGATIVE_M05"]
res = {"baseline_reproduction": [], "nonlabor_factor_recompute": [], "identities": [], "spec": []}
def load(c, p):
    d = OUT/f"{c}_{p}"
    return json.load(open(d/"f.json")), json.load(open(d/"f"/"F_Runtime_Trace.json"))["years"], json.load(open(d/"common_n3.json")), json.load(open(d/"Inputs.json"))
allok = True
for c in "AC":
    f, tr, cm, inp = load(c, "BASE_1PCT")
    got = {"SQ": cm[0][-1]["Y"], "F": f[0][-1]["real_gdp_trn"], "N3": cm[2][-1]["real_GDP_trn"]}
    for pol, v in got.items():
        ok = abs(v-FIXED[(c, pol)]) < 5e-4; allok &= ok
        res["baseline_reproduction"].append(dict(cond=c, policy=pol, fixed_value=FIXED[(c, pol)], reproduced=v, abs_diff=abs(v-FIXED[(c, pol)]), ok=ok))
for c in "AC":
    for p in PATHS:
        f, tr, cm, inp = load(c, p)
        g = inp["growth"]; risk = [t["risk"] for t in tr]; fac = inp["factors"]
        nf = [1.0]
        for i in range(1, 30):
            nf.append(nf[-1]*(1+g[i]-risk[i]) if c == "A" else None)
        if c == "C":
            cum = [1.0]
            for i in range(1, 30): cum.append(cum[-1]*(1+g[i]))
            nf = [cum[i]*fac[i] for i in range(30)]
        sq = cm[0]; dmax = max(abs(sq[i]["nonlabor_factor"]-nf[i]) for i in range(30))
        ok = dmax < 1e-9; allok &= ok
        res["nonlabor_factor_recompute"].append(dict(cond=c, path=p, max_abs_diff_SQ_engine_vs_independent=dmax, ok=ok))
        # identities
        mx = 0.; unm_neg = False
        for rows in (sq, tr):
            for r in rows:
                mx = max(mx, abs(r["Y"]-min(r["desired"], r["capacity"]))); unm_neg |= r["unmet"] < -1e-12
        n3 = cm[2]; mx = max(mx, max(abs(r["real_GDP_trn"]-(r["desired_real_GDP_trn"]-r["unmet_demand_real_trn"])) for r in n3))
        ok2 = mx < 1e-6 and not unm_neg; allok &= ok2
        res["identities"].append(dict(cond=c, path=p, max_abs_Y_identity_gap=mx, unmet_nonneg=not unm_neg, ok=ok2))
    # spec
    exp = {"BASE_1PCT": lambda y: .01, "DECLINE_1_06_03": lambda y: .01 if y <= 2034 else .006 if y <= 2044 else .003, "STAGNATION_0": lambda y: 0., "NEGATIVE_M05": lambda y: -.005}
    for p in PATHS:
        g = load(c, p)[3]["growth"]; ok = all(abs(g[i]-exp[p](2026+i)) < 1e-15 for i in range(30)); allok &= ok
        res["spec"].append(dict(cond=c, path=p, growth_matches_spec=ok))
res["overall"] = "PASS" if allok else "FAIL"
json.dump(res, open(DEST/"Verification.json", "w"), indent=1)
print(res["overall"]); [print(r) for r in res["baseline_reproduction"]]; print(max(r["max_abs_diff_SQ_engine_vs_independent"] for r in res["nonlabor_factor_recompute"]), max(r["max_abs_Y_identity_gap"] for r in res["identities"]))
