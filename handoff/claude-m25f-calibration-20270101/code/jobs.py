#!/usr/bin/env python3
"""Write the M-25f job files.  usage: jobs.py <M-25e settings/jobs_A.txt> <M-25e settings/jobs_H.txt> <out dir>
CAL is the M-25e candidate plus the national-accounts calibration of the asset split and depreciation rates."""
import sys
from pathlib import Path

base = {}
for f in sys.argv[1:3]:
    for line in Path(f).read_text().splitlines():
        name, *env = line.split()
        base[name] = env
out = Path(sys.argv[3])
CASES = ["ZERO_SQ", "ZERO_F", "ZERO_N3", "M05_SQ", "M05_F", "M05_N3"]
REP = ["ZERO_SQ", "ZERO_N3", "M05_SQ", "M05_N3"]
SPLIT = "SPE_M25E_SPLIT=1139.6,527.6,730.1"        # end-2024 fixed assets: other, dwellings, general government


def delta(h):
    """Depreciation B,H,G with the opening aggregate rate held at 7.348 percent."""
    wb, wh, wg, total, g = 1139.59 / 2397.3, 527.6 / 2397.3, 730.11 / 2397.3, 0.07348, 0.03074
    return "SPE_M25E_DELTA=%.5f,%.5f,%.5f" % ((total - wh * h - wg * g) / wb, h, g)


def job(name, src, add=(), drop=()):
    env = [t for t in base[src] if t.split("=")[0] not in drop]
    return " ".join([name] + env + list(add))


def write(name, rows):
    (out / name).write_text("\n".join(rows) + "\n")
    print(name, len(rows))


CAL = (SPLIT, delta(0.059))
write("jobs_C.txt", [job("CAL%s_%s" % (t, c), "%s_%s" % (v, c), CAL) for t, v in (("", "V6"), ("C", "V6C")) for c in CASES])
reg = [job("O_" + c, "O_" + c) for c in CASES]
reg += [job("V6_ZERO_SQ", "V6_ZERO_SQ"), job("V6C_ZERO_N3", "V6C_ZERO_N3"), job("HBS_M05_N3", "HBS_M05_N3")]
write("jobs_R.txt", reg)
# NORMAL, DAMAGE, FIRM factorial on the fixed M-25e candidate (111 = the existing V6 / V6C runs)
KEYS = ["SPE_M25C_NORMAL", "SPE_M25C_DAMAGE", "SPE_M25E_FIRM"]
rows = []
for bits in ["000", "100", "010", "001", "110", "101", "011"]:
    drop = tuple(k for k, b in zip(KEYS, bits) if b == "0")
    for tag, v in (("", "V6"), ("C", "V6C")):
        rows += [job("F%s%s_%s" % (bits, tag, c), "%s_%s" % (v, c), drop=drop) for c in REP]
write("jobs_F.txt", rows)
# i033 diagnostics on CAPITAL alone (M-25e V2 = solver + CAPITAL) and calibration single differences
v2 = {c: ("V6_" + c) for c in REP}
NOT_V2 = ("SPE_M25E_FIRM", "SPE_M25C_NORMAL", "SPE_M25C_DAMAGE", "SPE_M25A_HH_MORTGAGE", "SPE_M25A_HH_TERM",
          "SPE_M25E_COVENANT_B")
rows = []
for c in REP:
    rows.append(job("V2U_" + c, v2[c], ("SPE_M25E_DELTA=0.07348,0.07348,0.07348",), NOT_V2))
    rows.append(job("V2R_" + c, v2[c], ("SPE_M25F_RENT=FIXED",), NOT_V2))
write("jobs_D.txt", rows)
rows = []
for c in REP:
    rows.append(job("CSPLIT_" + c, "V6_" + c, (SPLIT, "SPE_M25E_DELTA=0.1030,0.0587,0.0326")))
    rows.append(job("CDELTA_" + c, "V6_" + c, (delta(0.059),)))
for c in ["ZERO_SQ", "ZERO_N3"]:
    rows.append(job("CH047_" + c, "V6_" + c, (SPLIT, delta(0.047))))
    rows.append(job("CH066_" + c, "V6_" + c, (SPLIT, delta(0.066))))
write("jobs_S.txt", rows)
