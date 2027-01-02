"""Write batch job files.  usage: python3 -I jobs.py <jobs_p_m26j.txt> <out file> <variant>[,<variant>...] <case regex> <R|P|RP>"""
import re
import sys

VARIANTS = dict(
    OFF=[], SEP=["SPE_M26M_SCOPE=PRIVATE"], CAL=["SPE_M26M_UCSIGMA=0.2"],
    BOTH=["SPE_M26M_SCOPE=PRIVATE", "SPE_M26M_UCSIGMA=0.2"],
    S007=["SPE_M26M_SCOPE=PRIVATE", "SPE_M26M_UCSIGMA=0.07"],
    S05=["SPE_M26M_SCOPE=PRIVATE", "SPE_M26M_UCSIGMA=0.5"],
    S10=["SPE_M26M_SCOPE=PRIVATE", "SPE_M26M_UCSIGMA=1.0"],
    PHI2=["SPE_M26M_SCOPE=PRIVATE", "SPE_M26M_UCSIGMA=0.2", "SPE_M25C_PHI=0.2"])
SHOCKS = dict(ORDER="SPE_M26A_ORDER=5", GOV="SPE_M26A_GOV=5", WAGE="SPE_M26G_WAGEPROBE=0.01",
              UC="SPE_M26M_SHOCK_UC=0.01", TFP="SPE_M26A_TFP=0.01")
R_DROP = ("SPE_M26G_TAXREAL=", "SPE_M26G_DEFLHIST=", "SPE_M26I_WEDGE_SUPPLY=", "SPE_STRUCT_PRICE=")

src, out, variants, cases, bases = sys.argv[1:6]
lines = []
for raw in open(src):
    parts = raw.split()
    if not parts:
        continue
    case = parts[0][2:]
    if not re.fullmatch(cases, case):
        continue
    for variant in variants.split(","):
        name, _, shock = variant.partition("+")
        for base in bases:
            env = parts[2:]
            if base == "R":
                env = [e for e in env if not e.startswith(R_DROP)] + ["SPE_STRUCT_PRICE=0.08"]
            env = env + VARIANTS[name] + ([SHOCKS[shock]] if shock else [])
            tag = "_".join([base, case, name] + ([shock] if shock else []))
            lines.append(" ".join([tag, parts[1]] + env))
open(out, "a").write("".join(l + "\n" for l in lines))
print(len(lines), "jobs")
