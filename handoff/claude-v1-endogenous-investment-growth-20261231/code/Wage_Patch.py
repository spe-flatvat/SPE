"""Research only.  Apply after Growth_Patch.py.

SPE_WAGE_PRODUCTIVITY_ELAST=<alpha 0.5..1>   real wage index = labour productivity^alpha.
    Engine value (switch unset) is 0.5.  With a permanent decline of productivity, 0.5 lets the labour share rise and the
    corporate operating surplus turn negative without limit.  1.0 keeps the wage share of the wage rule constant in the
    long run.  Policy independent.
"""
import sys
from pathlib import Path

path = Path(sys.argv[1]) / "AgentYear.py"
source = path.read_text()
old = 'income_state=formation(dict(alpha=.5,wage_reset_factor=ps["wage_reset_factor"]),'
new = ('income_state=formation(dict(alpha=float(os.getenv("SPE_WAGE_PRODUCTIVITY_ELAST") or .5),'
       'wage_reset_factor=ps["wage_reset_factor"]),')
if source.count(old) != 1:
    raise ValueError(("unexpected source", source.count(old)))
source = source.replace(old, new)
compile(source, str(path), "exec")
path.write_text(source)
print("patched", path)
