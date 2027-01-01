"""M-25b follow-up job list.  usage: jobs2.py <Representative.txt> <group csv dir> <out>"""
import sys
rep = open(sys.argv[1]).read().splitlines()
FULL = "SPE_M25B_SPLIT=1 SPE_M25B_MATURITY=7"
NEW = FULL + " SPE_M25B_MAXIT=6000"
B, GF, RS, WC = ("SPE_M25B_STRICT_B=1", "SPE_M25B_GROUPFLOW=1", "SPE_M25B_RESCHEDULE=1", "SPE_M25B_WC=1")
ALL = " ".join((NEW, B, GF, RS, WC))
V = {"V0": "", "FULL": FULL, "TAG": NEW + " SPE_M25B_TAG=1", "B": NEW + " " + B, "GF": NEW + " " + GF, "RS": NEW + " " + RS, "WC": NEW + " " + WC,
     "INTEG": ALL, "NETINTMX": FULL + " SPE_M25B_COVENANT_NET=1 SPE_M25B_INTEREST=1 SPE_M25B_MAXIT=6000",
     "EXT3": ALL + " SPE_M25B_EXT=3", "EXT10": ALL + " SPE_M25B_EXT=10",
     "DY5": ALL + " SPE_M25B_DEBT_YEARS=5", "DY20": ALL + " SPE_M25B_DEBT_YEARS=20",
     "DYOFF": ALL + " SPE_M25B_DEBT_YEARS=1000",
     "LEV4": ALL + " SPE_M25B_LEV=4", "LEV8": ALL + " SPE_M25B_LEV=8",
     "CAP3": ALL + " SPE_M25B_CAPYEARS=3", "CAP7": ALL + " SPE_M25B_CAPYEARS=7",
     "MILD": ALL + " SPE_M25B_CAL=0.70,0.45,0.50,0.68", "STRONG": ALL + " SPE_M25B_CAL=0.95,0.25,0.30,0.47"}
N3 = ["ZERO_N3", "M05_N3"]
ORDER = [("INTEG", None), ("V0", None), ("FULL", None), ("TAG", None), ("B", None), ("GF", None), ("RS", None), ("WC", None),
         ("NETINTMX", ["M05_N3", "ZERO_N3"])] + [(v, N3) for v in
         ("EXT3", "EXT10", "DY5", "DY20", "DYOFF", "LEV4", "LEV8", "CAP3", "CAP7", "MILD", "STRONG")]
jobs = []
for v, cases in ORDER:
    for line in rep:
        tag, policy, env = line.split(" ", 2)
        if cases is not None and tag not in cases:
            continue
        extra = V[v] + (" SPE_M25B_OUT=%s/%s_%s.csv" % (sys.argv[2], v, tag) if V[v] else "")
        jobs.append(" ".join(x for x in ("%s_%s" % (v, tag), policy, env, extra) if x))
open(sys.argv[3], "w").write("\n".join(jobs) + "\n")
print(len(jobs))
