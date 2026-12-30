"""Research only.  Three switches for the 2026-12-31 review.  Unset switches leave every number unchanged; neither reads the policy name.

SPE_REVIEW_DEMAND_SIGNAL=<0..1>
    Investment responds to unfilled demand.  The firms' expected output is multiplied by (1 + share x previous year's
    unfilled demand ratio).  The existing accelerator coefficient, financing limits and rationing are unchanged.
SPE_REVIEW_PROFIT_GATE=OFF
    Sensitivity: removes the profitability multiplier from expansion investment (a pure flexible accelerator).  With the
    multiplier, negative accounting profit sets expansion to zero however large the excess demand is.
SPE_REVIEW_CAPACITY_SCALE=<0.5..2>
    Diagnostic only.  Multiplies production capacity from 2027 to see how the model behaves with spare capacity.
    It is not an economic improvement and its results are not forecasts.
"""
from pathlib import Path
import sys

path = Path(sys.argv[1]) / "AgentYear.py"
source = path.read_text()


def replace(old, new):
    global source
    if source.count(old) != 1:
        raise ValueError(("unexpected source", old, source.count(old)))
    source = source.replace(old, new)


replace('    ns=dict(vars(behavior_run),CREDIT_LIMITED=',
        '''    src=exact_patch(src, "Yexp = Yr_prev * (1 + g_e)", 'Yexp = Yr_prev * (1 + g_e) * (1.0 + REVIEW_SIGNAL * st.get("xg", 0.0))')
    src=exact_patch(src, 'psi = float(np.clip(r_e / r_ref, 0.0, bp["profit_cap"]))',
                    'psi = float(np.clip(r_e / r_ref, 0.0, bp["profit_cap"])) if REVIEW_GATE else 1.0')
    gate=os.getenv("SPE_REVIEW_PROFIT_GATE","")
    if gate not in ("","OFF"):
        raise ValueError("SPE_REVIEW_PROFIT_GATE must be OFF or unset")
    signal=float(os.getenv("SPE_REVIEW_DEMAND_SIGNAL","0"))
    if not 0.0 <= signal <= 1.0:
        raise ValueError("SPE_REVIEW_DEMAND_SIGNAL outside [0,1]")
    ns=dict(vars(behavior_run),REVIEW_SIGNAL=signal,REVIEW_GATE=gate!="OFF",CREDIT_LIMITED=''')
replace('            caprow=opening.open(year,labor,math.nan)\n',
        '''            caprow=opening.open(year,labor,math.nan)
            review_scale=float(os.getenv("SPE_REVIEW_CAPACITY_SCALE","1"))
            if not 0.5 <= review_scale <= 2.0:
                raise ValueError("SPE_REVIEW_CAPACITY_SCALE outside [0.5,2]")
            caprow["capacity"] *= review_scale
''')
replace('                trial.st["Yr"] = real\n',
        '''                trial.st["Yr"] = real
                trial.st["xg"] = max(0.0, latent/d/real - 1.0)
''')
path.write_text(source)
