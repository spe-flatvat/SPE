#!/usr/bin/env python3
"""Apply the M-25e research hooks to a copy of the stage.  usage: apply_m25e.py <stage folder>

Apply after apply_m25a.py / apply_m25b.py / apply_m25c.py / apply_m25d.py when those are used.  Exact-match
patches: each anchor must occur exactly once.  With every SPE_M25E_* switch unset the formulas are unchanged.
"""
import shutil
import subprocess
import sys
from pathlib import Path

stage = Path(sys.argv[1])
subprocess.run([sys.executable, "-I", "-B", str(Path(__file__).with_name("apply_m25e_solver.py")), str(stage)],
               check=True)
path = stage / "AgentYear.py"
src = path.read_text()


def patch(old, new):
    global src
    if src.count(old) != 1:
        raise ValueError(("anchor", src.count(old), old))
    src = src.replace(old, new)


# 1. production class
patch("    prod=Growth.production_model(float(demo.loc[2026,\"L_used\"]))\n",
      "    import M25E\n"
      "    M25E.install(Growth, p)\n"
      "    prod=Growth.production_model(float(demo.loc[2026,\"L_used\"]))\n")
# 2. imputed-rent share fixed at the start of each year
patch("            opening=deepcopy(prod)\n",
      "            M25E.year_start(Growth, prod, [p, state.P] if state.P is not p else [p], annual)\n"
      "            opening=deepcopy(prod)\n")
# 3. market demand: a change of dwelling services does not shift market spending
patch("'hh_c_des = max(0.0, hh_c_des-owner_service);'",
      "'hh_c_des = max(0.0, hh_c_des-owner_service-(1.0-self.apc0)*(gdp*P.get(\"m25e_ratio0\",P[\"owner_service_ratio\"])-owner_service));'")
patch("(cons0-p[\"owner_service_ratio\"]*600.)", "(cons0-p.get(\"m25e_ratio0\",p[\"owner_service_ratio\"])*600.)")
# 4. firm rule on productive capital
patch("        v0 = Growth.INITIAL_CAPITAL / 580.0\n",
      "        import M25E\n"
      "        K, cap, yexp, dep = M25E.firm_inputs(K, cap, yexp, dep, share)\n"
      "        v0 = M25E.v0(Growth.INITIAL_CAPITAL / 580.0)\n")
# 5. accepted investment by asset class
patch("            caprow[\"agent_realized\"]=invest\n",
      "            caprow[\"agent_realized\"]=invest\n"
      "            M25E.asset_flows(caprow, row if CAPITAL_SCOPE else None, invest, recon_delivered, recon_extra if CAPITAL_SCOPE else None)\n")
# 6. dividend covenant (research definition, default OFF)
patch('float(credit_rows[-1].get("scheduled_nfc", 0.))', '__import__("M25E").covenant_scheduled(credit_rows[-1])')
# 7. diagnostic only (default OFF): household borrower limit, to exercise rejection and partial approval
patch("credit_session = NativeCredit.setup(state, native_credit)\n",
      "credit_session = NativeCredit.setup(state, native_credit)\n"
      + src.split("credit_session = NativeCredit.setup(state, native_credit)\n")[0].rsplit("\n", 1)[1]
      + "if os.getenv(\"SPE_M25E_DIAG_LEV_HH\"): credit_session.p[\"lev_hh\"] = float(os.environ[\"SPE_M25E_DIAG_LEV_HH\"])\n")
path.write_text(src)
shutil.copy(Path(__file__).with_name("M25E.py"), stage / "M25E.py")
print("applied")
