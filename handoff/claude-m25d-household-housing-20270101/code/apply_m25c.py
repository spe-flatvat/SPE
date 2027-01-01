"""Apply the M-25c research hooks to a copy of the stage AgentYear.py.  usage: apply_m25c.py <stage dir>
Exact-match patches: each anchor must occur exactly once.  M25C.py is copied next to it."""
import shutil
import sys
from pathlib import Path

stage = Path(sys.argv[1])
path = stage / "AgentYear.py"
src = path.read_text()


def patch(old, new):
    global src
    if src.count(old) != 1:
        raise ValueError(("anchor", src.count(old), old))
    src = src.replace(old, new)


patch("        v = v0 * st_ratio * rel0 / rel\n"
      "        ks = K * (v * cap / K) ** (1.0 / (1.0 - .35))\n"
      "        kd = v * yexp / bp[\"u_star\"]\n",
      "        import M25C\n"
      "        v, cap, yexp, k_gap, u_star, phi, signal = M25C.adjust(v0, st_ratio, rel0, rel, K, cap, yexp, signal, bp)\n"
      "        ks = K * (v * cap / K) ** (1.0 / (1.0 - .35))\n"
      "        kd = v * yexp / u_star\n")
patch("            signal, demand_weight, legacy_target, K, cap, yexp, v, bp[\"u_star\"], ks\n",
      "            signal, demand_weight, legacy_target, K, cap, yexp, v, u_star, ks\n")
patch("        gross = max(0.0, (dep + bp[\"phi_e\"] * (capital_target - K)) * share)\n",
      "        gross = max(0.0, (dep + phi * (capital_target - k_gap)) * share)\n"
      "        trace = M25C.trace(dict(trace), cap, yexp, k_gap, dep, share, phi, capital_target)\n")
patch("            cap=caprow[\"capacity\"]; dep=Growth.DEPRECIATION*opening.capital\n",
      "            cap=caprow[\"capacity\"]; dep=Growth.DEPRECIATION*opening.capital\n"
      "            import M25C\n"
      "            M25C.open_year(year, caprow, recovery.backlog() if recovery else 0., annual)\n")
path.write_text(src)
shutil.copy(Path(__file__).with_name("M25C.py"), stage / "M25C.py")
print("applied")
