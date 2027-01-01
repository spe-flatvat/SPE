"""Write the M-25b job list from the formal representative cases.  usage: jobs.py <Representative.txt> <group csv dir> <out>"""
import sys
rep = open(sys.argv[1]).read().splitlines()
S, M = "SPE_M25B_SPLIT=1", "SPE_M25B_MATURITY={}"
FULL = S + " " + M.format(7)
V = {"V0": "", "SPLIT": S, "MAT": M.format(7), "FULL": FULL, "PA": FULL + " SPE_M25B_ROLL_WAIVER=1",
     "SWEEP": FULL + " SPE_M25B_SWEEP=1", "MILD": FULL + " SPE_M25B_CAL=0.70,0.45,0.50,0.68",
     "STRONG": FULL + " SPE_M25B_CAL=0.95,0.25,0.30,0.47", "LIFE5": S + " " + M.format(5),
     "LIFE10": S + " " + M.format(10), "HARD": FULL + " SPE_M25B_HARD_FLOOR=1",
     "NEUTRAL": FULL + " SPE_M25B_CAL=0.85,0.35,0.40,0.40",
     "NET": FULL + " SPE_M25B_COVENANT_NET=1",
     "INT": FULL + " SPE_M25B_INTEREST=1", "NETINT": FULL + " SPE_M25B_COVENANT_NET=1 SPE_M25B_INTEREST=1"}
ZERO = ["ZERO_SQ", "ZERO_F", "ZERO_N3"]
ORDER = [("V0", ["ZERO_F", "M05_SQ"]), ("FULL", None), ("SPLIT", None), ("MAT", None), ("PA", None),
         ("SWEEP", ZERO), ("MILD", ZERO), ("STRONG", ZERO), ("LIFE5", ZERO), ("LIFE10", ZERO), ("HARD", ZERO), ("NEUTRAL", ZERO), ("NET", None), ("INT", None), ("NETINT", None)]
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
