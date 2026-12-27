"""M24ar: the lower-side N3 co-payment reading (N50CAP).  Post-processing of the fixed illustrative claim model, no macro run.

usage: python -I -B Code/copay_effective.py <dir of handoff/f-common-endoflife-finalization-20261121 in the runtime tree>
Keeps today's high-cost ceilings (POST2027AUG), sets the window rate to 50% for everyone, and adds the model's increase over
its own current-law value to the observed effective patient share 14.6% used by the macro model.  The claim model has three
claim profiles and four income groups; it is not a statutory claim engine, and N3's raised ceilings are not defined."""
import json, math, sys
from pathlib import Path

d = Path(sys.argv[1])
c = json.load(open(d / "Inputs.json", encoding="utf-8"))
src = (d / "FMedical.py").read_text(encoding="utf-8")
body = src[src.index("def patient_claim"):src.index("class Medical")]
old_sig = "def patient_claim(age,group,profile,regime,uniform=False,cap_multiplier=1.):"
assert body.count(old_sig) == 1 and body.count("if uniform:coins=.3") == 1
body = body.replace(old_sig, old_sig[:-2] + ",u=.3):").replace("if uniform:coins=.3", "if uniform:coins=u")
ns = {"math": math}
exec(body, ns)


def share(uniform, u=0.3, mult=1.0):
    num = den = 0.0
    for age, w in c["age_cost_weights"].items():
        for group, iw in c["income_weights"].items():
            persons = w * iw / sum(p["probability"] * p["bill_yen"] * p["months"] for p in c["claim_profiles"])
            for p in c["claim_profiles"]:
                num += persons * p["probability"] * ns["patient_claim"](age, group, p, "POST2027AUG", uniform=uniform, cap_multiplier=mult, u=u)
                den += persons * p["probability"] * p["bill_yen"] * p["months"]
    return num / den


now = share(False)
for label, value in (("model_current_law", now), ("window_30_all", share(True, 0.3)), ("window_50_today_caps", share(True, 0.5)),
                     ("window_50_caps_plus10pct", share(True, 0.5, 1.1))):
    print(f"{label},{value:.6f}")
print(f"N50CAP_additive,{0.146 + share(True, 0.5) - now:.6f}")
print(f"N50CAP_ratio_reading_not_used,{0.146 * share(True, 0.5) / now:.6f}")
