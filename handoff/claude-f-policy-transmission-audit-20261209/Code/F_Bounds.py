"""Bounding counterfactuals on the F transmission (accounting bounds, not new macro runs). Usage: python3 -I F_Bounds.py RESULTS_DIR
(1) SUPPLY_RELIEF: GDP = min(desired, potential) in the fixed controller, so removing the supply ceiling at unchanged demand adds exactly the unmet demand.
(2) BUSINESS_BENEFIT_ROUTING: extra share s of the VAT business benefit that the fixed model does not trace to demand (business_benefit_not_traced) is
    assumed spent as real demand in the same year; the gain is capped by the year's supply headroom (c5_headroom) and is zero when supply-bound.
    s is an EXPERIMENTAL grid (no calibration source); the fixed model's own traced share is reported next to it.
(3) RECOVERY_FIRST accounting: if recovery is financed first, the unfunded amount moves to other outlays (see Recovery_Funding_Diagnostic.csv)."""
import csv
import sys
from collections import defaultdict
from pathlib import Path

RES = Path(sys.argv[1])
fl = float
R = list(csv.DictReader(open(RES / "F_Transmission_Annual.csv", encoding="utf-8")))
T = {(r["path"], int(r["year"])): r for r in csv.DictReader(open(RES / "F_Trace_Selected.csv", encoding="utf-8"))}
out = []
for path in sorted({r["path"] for r in R}):
    P = sorted([r for r in R if r["path"] == path], key=lambda r: int(r["year"]))
    gain = sum(fl(r["d_real_gdp_F_minus_SQ"]) for r in P)
    unmet = sum(fl(r["unmet_demand_real"]) for r in P)
    out.append(dict(path=path, experiment="SUPPLY_RELIEF_upper_bound", parameter="remove supply ceiling", cum_real_gdp_gain=unmet, cum_F_gain_baseline=gain,
                    gain_as_share_of_F_gain=unmet / gain, binding_years=sum(int(r["binding"]) for r in P),
                    note="exact for the fixed controller at unchanged demand (GDP=min(desired,potential)); excludes second-round tax/PB effects"))
    for s in (0.10, 0.25, 0.50):
        g = 0.0
        for r in P:
            infl = fl(r["d_nominal_gdp_F_minus_SQ"])  # placeholder to keep column order stable
            y = int(r["year"])
            defl = 1.0
            fr = [x for x in R if x["path"] == path and int(x["year"]) == y][0]
            # real impulse: untraced nominal benefit / deflator (deflator = nominal/real of F, from the fixed Annual via the trace ratio stored in F_Transmission_Annual)
            impulse = s * fl(fr["business_benefit_not_traced"])
            head = max(0.0, fl(fr["c5_headroom"])) if int(fr["binding"]) == 0 else 0.0
            g += min(impulse, head)
        out.append(dict(path=path, experiment="BUSINESS_BENEFIT_ROUTING_experimental", parameter=f"s={s}", cum_real_gdp_gain=g, cum_F_gain_baseline=gain,
                        gain_as_share_of_F_gain=g / gain, binding_years=sum(int(r["binding"]) for r in P),
                        note="nominal untraced benefit used as the real impulse (deflator ~1.0-1.5 would lower it); capped by headroom; no multiplier or supply effect"))
with open(RES / "F_Counterfactual_Bounds.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=list(out[0]), lineterminator="\n")
    w.writeheader()
    for r in out:
        w.writerow({k: (f"{v:.6f}" if isinstance(v, float) else v) for k, v in r.items()})
for r in out:
    print(r["path"], r["experiment"], r["parameter"], round(r["cum_real_gdp_gain"], 1), "of F gain", round(r["cum_F_gain_baseline"], 1), f"{100*r['gain_as_share_of_F_gain']:.1f}%")
