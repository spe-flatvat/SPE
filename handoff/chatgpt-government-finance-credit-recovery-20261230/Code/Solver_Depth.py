"""Research only.  SPE_RESEARCH_ANDERSON=<m>: memory of the Anderson acceleration (fixed engine: 5).  Search order only:
equations, tolerances, iteration limits and acceptance checks are unchanged."""
from pathlib import Path
import sys

p = Path(sys.argv[1]) / "Finance.py"
s = p.read_text()
for old, new in (
    ("        self.x = (self.x + [x])[-5:]\n        self.residual = (self.residual + [r])[-5:]\n",
     "        import os\n        depth = int(os.getenv(\"SPE_RESEARCH_ANDERSON\", \"5\") or 5)\n        if not 5 <= depth <= 60:\n            raise ValueError(\"SPE_RESEARCH_ANDERSON must be 5..60\")\n        self.x = (self.x + [x])[-depth:]\n        self.residual = (self.residual + [r])[-depth:]\n"),):
    assert s.count(old) == 1
    s = s.replace(old, new)
p.write_text(s)
print("patched")
