"""Research only.  SPE_RESEARCH_STALL=<n> (unset = fixed engine).  Convergence search only: when the largest residual is
already below 1e-4 but has not halved within n accelerated steps, take one undamped step (guess = target) and restart the
acceleration memory.  Equations, tolerances, iteration limits and acceptance checks are unchanged."""
from pathlib import Path
import sys

p = Path(sys.argv[1]) / "Finance.py"
s = p.read_text()
old = "        standard = x + .35*r\n"
new = """        standard = x + .35*r
        import os
        window = int(os.getenv("SPE_RESEARCH_STALL", "0") or 0)
        if window:
            size = float(np.max(np.abs(r)))
            best = getattr(self, "best", None)
            if size >= 1e-4 or best is None or size <= .5*best:
                self.best, self.since = size, 0
            else:
                self.since += 1
                if self.since >= window:
                    self.x, self.residual, self.best, self.since = [], [], None, 0
                    return (x + r).tolist()
"""
assert s.count(old) == 1
p.write_text(s.replace(old, new))
print("patched")
