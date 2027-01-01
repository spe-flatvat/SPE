"""Apply the M-25d demand hook to a copy of the stage AgentYear.py.  usage: apply_m25d.py <stage dir>
Exact-match anchors, each exactly once.  Order with M-25a: run apply_m25a.py first or after; anchors do not overlap."""
import shutil
import sys
from pathlib import Path

stage = Path(sys.argv[1])
path = stage / "AgentYear.py"
src = path.read_text()
ns_at = '    DIAG_EXPORT=bool(os.getenv("SPE_DIAG_EXPORT_SCALE"))\n'
plain = '    exec(compile(src,str(claude/"Code/behavior_run.py"),"exec"),ns)'
block = '''    # --- M-25d research switch (default OFF; src is unchanged when unset) ---
    if os.getenv("SPE_M25D_DEMAND"):
        src=exact_patch(src, "i_hh_des = self.hous_ratio * Yp", "i_hh_des = M25D_DEMAND(self, t, Yp, defl, iv, d, self.hous_ratio * Yp)")
'''
for anchor in (ns_at, plain):
    assert src.count(anchor) == 1, anchor
src = src.replace(ns_at, block + ns_at)
src = src.replace(plain, '    if os.getenv("SPE_M25D_DEMAND"):\n        import M25D\n        ns.update(M25D_DEMAND=M25D.demand)\n' + plain)
path.write_text(src)
shutil.copy(Path(__file__).with_name("M25D.py"), stage / "M25D.py")
print("applied")
