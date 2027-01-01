"""M-25d job list.  usage: jobs.py <M-25c jobs_off.txt> <out>   (the six formal representative settings)"""
import sys

rep = {}
for line in open(sys.argv[1]).read().splitlines():
    name, policy, env = line.split(" ", 2)
    rep[name[4:]] = (policy, env.split())
D = ["SPE_M25D_DEMAND=1"]
RISK = ("SPE_RISK_CASE=", "SPE_RISK_INVEST_PRICE=", "SPE_RISK_RECON=")


def loan(theta=0.8, term=25):
    return ["SPE_M25A_HH_MORTGAGE=%s" % theta, "SPE_M25A_HH_TERM=%d" % term]


def job(name, case, extra=(), calm=False):
    policy, env = rep[case]
    if calm:
        env = [e for e in env if not e.startswith(RISK)]
    return " ".join(["%s_%s" % (name, case), policy, *env, *extra])


jobs = [job("HB", "ZERO_SQ", D + loan())]
for c in rep:
    jobs += [job("OFF", c), job("HD", c, D), job("HL", c, loan())]
    if c != "ZERO_SQ":
        jobs.append(job("HB", c, D + loan()))
for name, extra in (("EY0", "ETA_Y=0"), ("EY1", "ETA_Y=1"), ("EP0", "ETA_P=0"), ("EP1", "ETA_P=1"),
                    ("K100", "KAPPA=1.0"), ("LM05", "LAMBDA=0.05"), ("LM20", "LAMBDA=0.2"),
                    ("DL047", "DELTA=0.047"), ("DL066", "DELTA=0.066"), ("U0", "USABLE=0"),
                    ("NUP", "HH_SHIFT=0.05"), ("NDN", "HH_SHIFT=-0.05"), ("UCUP", "SHOCK_UC=0.01"), ("UCDN", "SHOCK_UC=-0.01")):
    jobs.append(job(name, "ZERO_SQ", D + loan() + ["SPE_M25D_" + extra]))
for name, theta, term in (("T40", 0.4, 25), ("T64", 0.64, 25), ("T86", 0.86, 25), ("Y15", 0.8, 15), ("Y35", 0.8, 35)):
    jobs.append(job(name, "ZERO_SQ", D + loan(theta, term)))
for name, extra in (("U0", "USABLE=0"), ("K100", "KAPPA=1.0")):
    jobs.append(job(name, "M05_N3", D + loan() + ["SPE_M25D_" + extra]))
jobs.append(job("T40", "M05_N3", D + loan(0.4)))
jobs += [job("CALM", "ZERO_SQ", calm=True), job("CHD", "ZERO_SQ", D, calm=True), job("CHB", "ZERO_SQ", D + loan(), calm=True)]
R = ["SPE_M25C_NORMAL=1", "SPE_M25C_DAMAGE=1", "SPE_M25C_SIGMA=0.199"]
jobs_r = [job("RHB", c, D + loan() + R) for c in ("ZERO_SQ", "M05_N3")]
out = sys.argv[2]
open(out, "w").write("\n".join(jobs[1:]) + "\n")
open(out.replace(".txt", "_first.txt"), "w").write(jobs[0] + "\n")
open(out.replace(".txt", "_r.txt"), "w").write("\n".join(jobs_r) + "\n")
print(len(jobs), len(jobs_r))
