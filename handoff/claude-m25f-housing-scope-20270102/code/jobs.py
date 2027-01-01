#!/usr/bin/env python3
"""Write the M-25f follow-up job files.  usage: jobs.py <M-25f jobs_C.txt> <M-25f jobs_R.txt> <out dir>"""
import sys
from pathlib import Path

read = lambda p: {l.split()[0]: l.split()[1:] for l in Path(p).read_text().splitlines() if l.strip()}
base, old_reg, w = read(sys.argv[1]), read(sys.argv[2]), Path(sys.argv[3])
TOTAL, G, DEP = 1139.6 + 527.6 + 730.1, 0.03074, 0.07348 * (1139.6 + 527.6 + 730.1)
CFC, AVG = 25.9548, (513.6 + 527.6) / 2


def setting(theta, h=None):
    H = round(theta * 527.6, 1)
    B = round(TOTAL - H - 730.1, 1)
    h = CFC / (theta * AVG) if h is None else h
    return ["SPE_M25E_SPLIT=%.1f,%.1f,730.1" % (B, H), "SPE_M25E_DELTA=%.5f,%.5f,%.5f" % ((DEP - H * h - 730.1 * G) / B, h, G)]


def job(name, src, add):
    env = [base[src][0]] + [t for t in base[src][1:] if t.split("=")[0] not in ("SPE_M25E_SPLIT", "SPE_M25E_DELTA")]
    return " ".join([name] + env + add)


def write(name, rows):
    (w / name).write_text("\n".join(rows) + "\n")


main, ro, lo, hi = setting(.815), setting(.815, 0.059), setting(.75), setting(.90)
REC = ["SPE_M25F_HH_RECON=1"]
CASES = ["ZERO_SQ", "ZERO_F", "ZERO_N3", "M05_SQ", "M05_F", "M05_N3"]
REP = ["M05_SQ", "M05_F", "M05_N3"]
write("jobs_C.txt", [job("HS%s_%s" % (t, c), "CAL%s_%s" % (t, c), main + REC) for t in ("", "C") for c in CASES])
write("jobs_N.txt", [job("HSN_" + c, "CAL_" + c, main) for c in CASES])
write("jobs_O.txt", [job("RO%s_%s" % (t, c), "CAL%s_%s" % (t, c), ro) for t in ("", "C") for c in CASES])
write("jobs_S.txt", [job("T75_" + c, "CAL_" + c, lo + REC) for c in REP] + [job("T90_" + c, "CAL_" + c, hi + REC) for c in REP]
      + [job("ALL_" + c, "CAL_" + c, main + ["SPE_M25F_HH_RECON=ALL"]) for c in REP])
reg = [" ".join([n] + base[n]) for n in ["CAL_M05_SQ", "CAL_M05_F", "CAL_M05_N3", "CALC_ZERO_SQ"]]
reg += [" ".join([n] + old_reg[n]) for n in ["V6_ZERO_SQ", "HBS_M05_N3", "O_M05_F"]]
write("jobs_R.txt", reg)
