#!/usr/bin/env python3
"""Write the M-25e job lines.  usage: jobs.py <M-25d jobs.txt> <output folder>
Every line is the formal representative environment of the OFF_<case> line plus the listed research switches."""
import sys
from pathlib import Path

CASES = ["ZERO_SQ", "ZERO_F", "ZERO_N3", "M05_SQ", "M05_F", "M05_N3"]
RISK = ("SPE_RISK_CASE=", "SPE_RISK_INVEST_PRICE=", "SPE_RISK_RECON=")
SOLVE = "SPE_M25E_DIVSOLVE=1"
CAP = "SPE_M25E_CAPITAL=1"
FIRM = "SPE_M25E_FIRM=1"
NORM = "SPE_M25C_NORMAL=1 SPE_M25C_DAMAGE=1"
MORT = "SPE_M25A_HH_MORTGAGE=0.65 SPE_M25A_HH_TERM=35"
COV = "SPE_M25E_COVENANT_B=1"
CAND = " ".join([SOLVE, CAP, FIRM, NORM, MORT, COV])
VARIANTS = {"V1": SOLVE, "V2": SOLVE + " " + CAP, "V3": " ".join([SOLVE, CAP, FIRM]),
            "V4": SOLVE + " " + NORM, "V5": SOLVE + " " + MORT}
base = {}
for line in Path(sys.argv[1]).read_text().splitlines():
    name, *rest = line.split()
    if name.startswith("OFF_"):
        base[name[4:]] = rest


def job(name, case, switches, calm=False):
    env = [t for t in base[case] if not (calm and t.startswith(RISK))]
    return " ".join([name] + env + switches.split())


def sens():
    out = []
    for tag, case, extra in [
            ("SRAW", "ZERO_SQ", "SPE_M25E_SPLIT=852.2,431.0,793.1 SPE_M25E_DELTA=0.1191,0.0587,0.0326"),
            ("SH047", "ZERO_SQ", "SPE_M25E_DELTA=0.1030,0.047,0.0326"),
            ("SH066", "ZERO_SQ", "SPE_M25E_DELTA=0.1030,0.066,0.0326"),
            ("STFP0", "M05_SQ", "SPE_M25E_TFP=0"),
            ("SSIG", "ZERO_SQ", "SPE_M25C_SIGMA=0.199"),
            ("STH05", "ZERO_N3", "SPE_M25A_HH_MORTGAGE=0.5"),
            ("STH08", "ZERO_N3", "SPE_M25A_HH_MORTGAGE=0.8"),
            ("ST25", "ZERO_N3", "SPE_M25A_HH_TERM=25"),
            ("SMAT", "ZERO_SQ", "SPE_M25B_MATURITY=7"),
            ("SLEV", "ZERO_N3", "SPE_M25E_DIAG_LEV_HH=1.5")]:
        replaced = {t.split("=")[0] for t in extra.split()}
        switches = " ".join(t for t in CAND.split() if t.split("=")[0] not in replaced)
        out.append(job(tag + "_" + case, case, switches + " " + extra))
    return out


out = Path(sys.argv[2])
a = [job("O_" + c, c, "") for c in CASES] + [job("V6_" + c, c, CAND) for c in CASES]
a += [job("OC_" + c, c, "", True) for c in CASES] + [job("V6C_" + c, c, CAND, True) for c in CASES]
b = [job(v + "_" + c, c, s) for v, s in VARIANTS.items() for c in CASES]
(out / "jobs_A.txt").write_text("\n".join(a) + "\n")
(out / "jobs_B.txt").write_text("\n".join(b) + "\n")
(out / "jobs_S.txt").write_text("\n".join(sens()) + "\n")
print(len(a), len(b), len(sens()))
