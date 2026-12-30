"""Diagnostic only (never part of the candidate).  SPE_REVIEW_CAPACITY_SCALE=<0.5..2> multiplies production capacity
from 2027 so that responses can be observed with spare capacity.  Apply after Structural_Patch.py, on a separate copy."""
from pathlib import Path
import sys
p = Path(sys.argv[1]) / "AgentYear.py"
s = p.read_text()
old = '            caprow=opening.open(year,labor,math.nan)\n'
if s.count(old) != 1:
    raise ValueError(("unexpected source", s.count(old)))
p.write_text(s.replace(old, old + '''            review_scale=float(os.getenv("SPE_REVIEW_CAPACITY_SCALE","1"))
            if not 0.5 <= review_scale <= 2.0:
                raise ValueError("SPE_REVIEW_CAPACITY_SCALE outside [0.5,2]")
            caprow["capacity"] *= review_scale
'''))
