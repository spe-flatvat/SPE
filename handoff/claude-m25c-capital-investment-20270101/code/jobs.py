"""M-25c job list.  usage: jobs.py <Representative.txt> <out>"""
import sys

rep = {}
for line in open(sys.argv[1]).read().splitlines():
    tag, policy, env = line.split(" ", 2)
    rep[tag] = (policy, env.split())
R = ["SPE_M25C_NORMAL=1", "SPE_M25C_DAMAGE=1", "SPE_M25C_SIGMA=0.199"]
RISK = ("SPE_RISK_CASE=", "SPE_RISK_INVEST_PRICE=", "SPE_RISK_RECON=")


def job(name, case, extra=(), growth=None, calm=False):
    policy, env = rep[case]
    if growth is not None:
        env = [("SPE_AC_GROWTH=" + growth) if e.startswith("SPE_AC_GROWTH=") else e for e in env]
    if calm:
        env = [e for e in env if not e.startswith(RISK)]
    return " ".join(["%s_%s" % (name, case), policy, *env, *extra])


jobs = [job("OFF", "ZERO_SQ"), job("OFF", "M05_N3")]
jobs += [job("R", c, R) for c in rep]
for c in ("ZERO_SQ", "M05_SQ"):
    jobs += [job("CN", c, [R[0]]), job("CD", c, [R[1]]), job("CS", c, [R[2]])]
jobs += [job("RE", c, R + ["SPE_M25C_EXPECT=DESIRED"]) for c in ("ZERO_SQ", "ZERO_N3", "M05_SQ", "M05_N3")]
for name, extra in (("SG142", "SPE_M25C_SIGMA=0.142"), ("SG251", "SPE_M25C_SIGMA=0.251")):
    jobs.append(job(name, "ZERO_SQ", R[:2] + [extra]))
for name, extra in (("PHI05", "SPE_M25C_PHI=0.05"), ("PHI20", "SPE_M25C_PHI=0.2"),
                    ("U90", "SPE_M25C_USTAR=0.9"), ("U100", "SPE_M25C_USTAR=1.0"),
                    ("XUP", "SPE_M25C_SHOCK_EXPECT=0.02"), ("XDN", "SPE_M25C_SHOCK_EXPECT=-0.02"),
                    ("UCUP", "SPE_M25C_SHOCK_UC=0.01"), ("UCDN", "SPE_M25C_SHOCK_UC=-0.01"),
                    ("RET0", "SPE_M25C_SHOCK_RETURN=0")):
    jobs.append(job(name, "ZERO_SQ", R + [extra]))
jobs += [job("G05", "ZERO_SQ", growth="0.005"), job("G10", "ZERO_SQ", growth="0.01")]
jobs += [job("RG05", c, R, growth="0.005") for c in ("ZERO_SQ", "ZERO_F", "ZERO_N3")]
jobs.append(job("RG10", "ZERO_SQ", R, growth="0.01"))
jobs += [job("CALM", "ZERO_SQ", calm=True), job("RCALM", "ZERO_SQ", R, calm=True)]
open(sys.argv[2], "w").write("\n".join(jobs) + "\n")
print(len(jobs))
