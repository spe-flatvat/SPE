"""C4 limited independent rebuild (DRAFT, non-canonical).
Rebuilds N3 OFF / INCOME / WAGE / BOTH for one (condition, path) from the fixed M20 tree using the
Claude 0311d99 harness (Runtime_Sens.run_common / run_n3) and OVERLAYS WRITTEN HERE FROM THE README SPEC.
It does not import any C4 Work code. Extra variants:
  INCOME_OLD  : prior Claude diagnostic (income_scale x idx; premium also scaled)  -> difference to INCOME
  INCOME_PREM : income x idx only, premium cancelled (my own re-implementation of the C4 INCOME spec)
usage: python3 -I Independent_Rebuild.py ROOT SENS_CODE_DIR DRAFT_DIR OUT COND PATH
"""
import copy, json, subprocess, sys, types
from pathlib import Path
sys.dont_write_bytecode = True
ROOT, CODE, DRAFT, OUT = (Path(a).resolve() for a in sys.argv[1:5]); COND, PATH = sys.argv[5:7]
sys.path.insert(0, str(CODE))
import Runtime_Sens as R, Sens_Run as S

YEARS = list(range(2026, 2056))
src = Path(R.__file__).read_text()
anchor = "    annual, fiscal, bridge = runner.simulate(settings)"
assert src.count(anchor) == 1
src = src.replace(anchor, "    if _pre: _pre(runner)\n" + anchor)
env = dict(R.__dict__, _pre=None)
exec(compile(src, "rs_patched", "exec"), env)
run_n3 = env["run_n3"]

g = S.growth_path(PATH); fac = S.risk_factors(); pr = S.prices_P2() if COND == "C" else None
capture, sq, native = R.run_common(ROOT, OUT / "cap", DRAFT, fac, pr, g, COND)
sqrows = [r for r in capture["records"] if r["case"] == sq]
# reference index denominator: BASE_1PCT SQ coreY of the same condition (Claude 5092714f output, own earlier run)
base_core=[b['coreY'] for b in json.load(open(f'/tmp/sens/out/{COND}_BASE_1PCT/common_n3.json'))[0]]
IDX = [a["coreY"] / b for a, b in zip(sqrows, base_core)]
import os
if os.environ.get("IDX_ANCHOR") == "PROD":   # diagnostic: anchor index = SQ core output per worker relative to 2026 (path-specific)
    _b=json.load(open(f"/tmp/sens/out/{COND}_BASE_1PCT/common_n3.json"))[0]
    IDX = [(r["coreY"] / r["labor"]) / (bb["coreY"] / bb["labor"]) for r, bb in zip(sqrows, _b)]
p3 = pr if COND == "C" else [r["coreD"] for r in sqrows]

def pre_for(mode):
    wage_idx = IDX if mode in ("WAGE", "BOTH") else [1.0] * 30
    inc = IDX if mode in ("INCOME", "BOTH", "INCOME_PREM", "INCOME_OLD", "INCOME_CONS") else [1.0] * 30
    def pre(runner):
        base_scale = runner.ci["config"].get("income_scale", 1.04)
        oc = runner.component
        def component():
            co, md = oc()
            ostep = co.step
            def step(y, md_, prior):
                i = y - 2026
                if mode == "BOTH":      # replace the previous-year explicit wage index inside the lagged factor
                    f = inc[i] / (wage_idx[i - 1] if i > 0 else 1.0)
                else:
                    f = inc[i]
                co.cfg["income_scale"] = base_scale * f
                stats = co.hh["stats"]; keep = stats["observed_premium_total_yen"]
                if mode != "INCOME_OLD" and mode != "OFF":
                    stats["observed_premium_total_yen"] = [v / f for v in keep]   # premium keeps the pre-C4 scale
                keep2 = {k: stats[k] for k in ("income_tax_mean_paid_yen", "local_tax_mean_paid_yen")}
                if mode == "INCOME_CONS":   # diagnostic: scale the SQ comparator tax by the same index as the income
                    for k in keep2: stats[k] = [v * f for v in keep2[k]]
                try:
                    return ostep(y, md_, prior)
                finally:
                    stats["observed_premium_total_yen"] = keep
                    stats.update(keep2)
                    co.cfg["income_scale"] = base_scale
            co.step = step
            return co, md
        if mode != "OFF" and mode != "WAGE":
            runner.component = component
        if mode in ("WAGE", "BOTH"):
            s = runner.resolved_runtime
            a = "wage=wage0*(d/self.base[2026]['coreD'])*shock"
            assert s.count(a) == 1
            s = s.replace(a, a.replace("shock", "shock*_WG[y-2026]"))
            b = "  annual.append(row)"
            s = s.replace(b, "  row['ind_wage_proxy_man']=wage\n" + b, 1)
            e = dict(runner.simulate.__func__.__globals__, _WG=wage_idx)
            exec(compile(s, "ind_wage_overlay", "exec"), e)
            runner.simulate = types.MethodType(e["simulate"], runner)
    return pre

res = {}
for mode in (sys.argv[7].split(",") if len(sys.argv) > 7 else ("OFF", "INCOME", "WAGE", "BOTH", "INCOME_PREM", "INCOME_OLD")):
    env["_pre"] = pre_for(mode)
    rows = run_n3(ROOT, OUT / mode, capture, sq, native, p3, COND)[0]
    res[mode] = [{k: v for k, v in r.items() if isinstance(v, (int, float)) and not isinstance(v, bool)} for r in rows]
    print(COND, PATH, mode, res[mode][-1]["real_GDP_trn"], flush=True)
json.dump(dict(index=IDX, res=res), open(OUT / f"ind_{COND}_{PATH}.json", "w"))
